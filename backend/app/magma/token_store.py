"""MAGMA token store and login guard (docs/backend_architecture.md §4).

MAGMA allows 1 successful login per hour and locks the app_id after 10 failed
attempts in an hour. So:

- the token is stored (encrypted) in the database and reused across restarts;
- we log in only when no token is stored or a data call returned 401;
- never within an hour of the last successful login;
- never after 3 failed attempts in an hour (well below MAGMA's 10);
- never before a login 429's Retry-After has passed.
"""

import asyncio
import base64
import hashlib
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta

import httpx
from cryptography.fernet import Fernet, InvalidToken
from sqlalchemy.engine import Engine
from sqlmodel import Session

from app.config import Settings
from app.magma.errors import MagmaAuthError, MagmaRateLimited, MagmaUnavailable
from app.models import MagmaToken
from app.timeutil import Clock, as_utc, utcnow

log = logging.getLogger("app.magma.token")

LOGIN_PATH = "/api/login/stakeholder"
LOGIN_INTERVAL = timedelta(hours=1)
MAX_FAILED_LOGINS = 3
FAILED_WINDOW = timedelta(hours=1)


def _fernet(app_secret: str) -> Fernet:
    digest = hashlib.sha256(b"magma-token-v1:" + app_secret.encode()).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


@dataclass
class TokenState:
    """What /api/health may show. Never the token itself."""

    configured: bool
    token_present: bool
    expired_at: str | None
    last_login_at: datetime | None
    next_login_allowed_at: datetime | None
    failed_logins: int
    login_blocked_until: datetime | None
    last_error: str | None


class TokenStore:
    def __init__(self, settings: Settings, engine: Engine, clock: Clock = utcnow):
        self._settings = settings
        self._engine = engine
        self._clock = clock
        self._fernet = _fernet(settings.app_secret.get_secret_value())
        self._token: str | None = None
        self._loaded = False
        self._lock = asyncio.Lock()

    # --- persistence -----------------------------------------------------

    def _row(self, session: Session) -> MagmaToken:
        row = session.get(MagmaToken, 1)
        if row is None:
            row = MagmaToken(id=1)
            session.add(row)
        return row

    def _load(self) -> None:
        if self._loaded:
            return
        with Session(self._engine) as s:
            row = s.get(MagmaToken, 1)
            if row and row.token_enc:
                try:
                    self._token = self._fernet.decrypt(row.token_enc.encode()).decode()
                except InvalidToken:
                    # APP_SECRET changed: the stored token cannot be read. Treat as absent.
                    log.warning("Stored MAGMA token cannot be decrypted (APP_SECRET changed?); ignoring it")
                    self._token = None
        self._loaded = True

    # --- public API ------------------------------------------------------

    async def get_token(self, http: httpx.AsyncClient) -> str:
        """Stored token, or a new login if none is stored (subject to the guards)."""
        self._load()
        if self._token:
            return self._token
        async with self._lock:
            if self._token:  # another task logged in while we waited
                return self._token
            return await self._login(http)

    async def refresh_after_401(self, http: httpx.AsyncClient, rejected_token: str) -> str:
        """A data call returned 401: drop that token and log in again (subject to the guards)."""
        async with self._lock:
            if self._token and self._token != rejected_token:
                return self._token  # someone already replaced it
            self._token = None
            with Session(self._engine) as s:
                row = self._row(s)
                row.token_enc = None
                row.last_error = "Token rejected (401)"
                s.commit()
            log.warning("MAGMA rejected the stored token (401); a new login is needed")
            return await self._login(http)

    def state(self) -> TokenState:
        self._load()
        with Session(self._engine) as s:
            row = s.get(MagmaToken, 1) or MagmaToken(id=1)
            last = as_utc(row.last_login_at)
            return TokenState(
                configured=self._settings.magma_credentials_configured,
                token_present=bool(self._token),
                expired_at=row.expired_at,
                last_login_at=last,
                next_login_allowed_at=(last + LOGIN_INTERVAL) if last else None,
                failed_logins=self._recent_failures(row),
                login_blocked_until=as_utc(row.login_blocked_until),
                last_error=row.last_error,
            )

    # --- login -----------------------------------------------------------

    def _recent_failures(self, row: MagmaToken) -> int:
        start = as_utc(row.failed_window_start)
        if start is None or self._clock() - start >= FAILED_WINDOW:
            return 0
        return row.failed_logins

    def _check_guards(self, row: MagmaToken) -> None:
        now = self._clock()
        if not self._settings.magma_credentials_configured:
            raise MagmaAuthError("MAGMA_APP_ID / MAGMA_SECRET_KEY are not set in backend/.env")
        blocked = as_utc(row.login_blocked_until)
        if blocked and now < blocked:
            raise MagmaRateLimited("MAGMA login limit: waiting for Retry-After", retry_at=blocked)
        last = as_utc(row.last_login_at)
        if last and now - last < LOGIN_INTERVAL:
            raise MagmaUnavailable(
                "Last successful login was less than an hour ago; not logging in again",
                retry_at=last + LOGIN_INTERVAL,
            )
        if self._recent_failures(row) >= MAX_FAILED_LOGINS:
            raise MagmaAuthError(
                f"{MAX_FAILED_LOGINS} failed logins within an hour; check the credentials in backend/.env",
                retry_at=as_utc(row.failed_window_start) + FAILED_WINDOW,
            )

    def _record_failure(self, s: Session, row: MagmaToken, message: str) -> None:
        now = self._clock()
        if self._recent_failures(row) == 0:
            row.failed_window_start = now
            row.failed_logins = 0
        row.failed_logins += 1
        row.last_error = message
        s.commit()

    async def _login(self, http: httpx.AsyncClient) -> str:
        with Session(self._engine) as s:
            row = self._row(s)
            s.commit()
            self._check_guards(row)

            params = {
                "app_id": self._settings.magma_app_id,
                "secret_key": self._settings.magma_secret_key.get_secret_value(),
            }
            log.info("Logging in to MAGMA")
            try:
                resp = await http.post(LOGIN_PATH, params=params)
            except httpx.HTTPError as exc:
                # Network failure: not counted by MAGMA as an attempt we know of.
                row.last_error = f"Login network error: {type(exc).__name__}"
                s.commit()
                raise MagmaUnavailable("MAGMA login failed: network error") from None

            now = self._clock()
            if resp.status_code == 200:
                data = resp.json()
                token = data["token"]
                row.token_enc = self._fernet.encrypt(token.encode()).decode()
                row.expired_at = data.get("expired_at")
                row.last_login_at = now
                row.failed_logins = 0
                row.failed_window_start = None
                row.login_blocked_until = None
                row.last_error = None
                s.commit()
                self._token = token
                log.info("MAGMA login OK; token valid until %s", row.expired_at)
                return token

            message = _message(resp)
            if resp.status_code == 429:
                retry_at = now + timedelta(seconds=_retry_after(resp, default=3600))
                row.login_blocked_until = retry_at
                row.last_error = f"Login 429: {message}"
                s.commit()
                raise MagmaRateLimited(f"MAGMA login limit: {message}", retry_at=retry_at)
            if resp.status_code in (401, 403):
                self._record_failure(s, row, f"Login {resp.status_code}: {message}")
                raise MagmaAuthError(f"MAGMA login rejected ({resp.status_code}): {message}")
            row.last_error = f"Login {resp.status_code}"
            s.commit()
            raise MagmaUnavailable(f"MAGMA login failed with HTTP {resp.status_code}")


def _message(resp: httpx.Response) -> str:
    try:
        return str(resp.json().get("message", ""))[:200]
    except Exception:
        return ""


def _retry_after(resp: httpx.Response, default: int) -> int:
    try:
        return max(1, int(float(resp.headers.get("Retry-After", default))))
    except ValueError:
        return default


def next_allowed(state: TokenState) -> datetime | None:
    """Earliest time a login may be attempted, or None if allowed now."""
    candidates = [t for t in (state.next_login_allowed_at, state.login_blocked_until) if t]
    return max(candidates) if candidates else None
