"""Console accounts and sessions (B4; docs/backend_architecture.md §7, §13).

- Two accounts, seeded from env on start; existing accounts are never overwritten.
- Passwords hashed with argon2.
- Server-side sessions: the cookie carries a random token, the database stores
  only its SHA-256, so a copy of the database holds no usable session.
- Failed logins are limited per username and per IP (in memory: one worker).
"""

import hashlib
import logging
import secrets
from collections import defaultdict, deque
from dataclasses import dataclass
from datetime import datetime, timedelta

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from sqlalchemy.engine import Engine
from sqlmodel import Session, delete, select

from app.config import Settings
from app.models import User, UserSession
from app.timeutil import Clock, as_utc, utcnow

log = logging.getLogger(__name__)

ROLES = ("operator", "coordinator")
DISPLAY_NAMES = {"operator": "Operator", "coordinator": "Koordinator"}

FAIL_WINDOW = timedelta(minutes=15)
MAX_FAILS_PER_USERNAME = 5
MAX_FAILS_PER_IP = 20


class AuthError(Exception):
    """Wrong username or password."""


class LoginRateLimited(Exception):
    def __init__(self, retry_after_s: int):
        super().__init__(f"Too many failed logins; retry in {retry_after_s} s")
        self.retry_after_s = retry_after_s


@dataclass(frozen=True)
class CurrentUser:
    id: int
    username: str
    display_name: str
    role: str

    def out(self) -> dict:
        return {"username": self.username, "display_name": self.display_name, "role": self.role}


def token_hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


class LoginLimiter:
    """Failed-login counter over a sliding window, per username and per IP."""

    def __init__(self, clock: Clock):
        self._clock = clock
        self._fails: dict[str, deque[datetime]] = defaultdict(deque)

    def _recent(self, key: str) -> deque[datetime]:
        q = self._fails[key]
        cutoff = self._clock() - FAIL_WINDOW
        while q and q[0] <= cutoff:
            q.popleft()
        return q

    def check(self, username: str, ip: str) -> None:
        """Raise ``LoginRateLimited`` if either key is over its limit."""
        waits = []
        for key, limit in ((f"u:{username}", MAX_FAILS_PER_USERNAME), (f"ip:{ip}", MAX_FAILS_PER_IP)):
            q = self._recent(key)
            if len(q) >= limit:
                waits.append(q[0] + FAIL_WINDOW - self._clock())
        if waits:
            raise LoginRateLimited(max(1, int(max(waits).total_seconds()) + 1))

    def fail(self, username: str, ip: str) -> None:
        now = self._clock()
        self._fails[f"u:{username}"].append(now)
        self._fails[f"ip:{ip}"].append(now)

    def succeed(self, username: str) -> None:
        self._fails.pop(f"u:{username}", None)


class AuthService:
    def __init__(self, engine: Engine, settings: Settings, clock: Clock = utcnow):
        self.engine = engine
        self.settings = settings
        self._clock = clock
        self.hasher = PasswordHasher()
        self.limiter = LoginLimiter(clock)
        # Checked when the username is unknown, so timing doesn't reveal which usernames exist.
        self._dummy_hash = self.hasher.hash(secrets.token_urlsafe(16))

    @property
    def ttl(self) -> timedelta:
        return timedelta(hours=self.settings.session_ttl_hours)

    # --- accounts ----------------------------------------------------------

    def seed_accounts(self) -> list[tuple[str, str, str | None]]:
        """(role, username, password or None) for each role, from settings."""
        s = self.settings
        return [
            ("operator", s.seed_operator_username,
             s.seed_operator_password.get_secret_value() if s.seed_operator_password else None),
            ("coordinator", s.seed_coordinator_username,
             s.seed_coordinator_password.get_secret_value() if s.seed_coordinator_password else None),
        ]

    def seed_users(self) -> list[str]:
        """Create each seeded account that doesn't exist yet. Returns the usernames created."""
        created = []
        with Session(self.engine) as db:
            for role, username, password in self.seed_accounts():
                if db.exec(select(User).where(User.username == username)).first():
                    continue
                if not password:
                    log.warning("No password set for the %s account (%s); it was not created", role, username)
                    continue
                db.add(User(username=username, display_name=DISPLAY_NAMES[role], role=role,
                            password_hash=self.hasher.hash(password), created_at=self._clock()))
                created.append(username)
            db.commit()
        if created:
            log.info("Seeded console accounts: %s", ", ".join(created))
        return created

    def reseed(self) -> list[str]:
        """Reset seeded accounts to the env passwords (creating missing ones) and end their sessions."""
        changed = []
        with Session(self.engine) as db:
            for role, username, password in self.seed_accounts():
                if not password:
                    continue
                user = db.exec(select(User).where(User.username == username)).first()
                if user is None:
                    user = User(username=username, display_name=DISPLAY_NAMES[role], role=role,
                                password_hash="", created_at=self._clock())
                user.role = role
                user.password_hash = self.hasher.hash(password)
                db.add(user)
                db.flush()
                db.exec(delete(UserSession).where(UserSession.user_id == user.id))
                changed.append(username)
            db.commit()
        return changed

    # --- login and sessions ---------------------------------------------------

    def login(self, username: str, password: str, ip: str) -> tuple[CurrentUser, str]:
        """Check the password and open a session. Returns the user and the raw cookie token."""
        username = username.strip()
        self.limiter.check(username, ip)
        with Session(self.engine) as db:
            user = db.exec(select(User).where(User.username == username)).first()
            if not self._verify(user.password_hash if user else None, password):
                self.limiter.fail(username, ip)
                raise AuthError("Wrong username or password")
            self.limiter.succeed(username)
            if self.hasher.check_needs_rehash(user.password_hash):
                user.password_hash = self.hasher.hash(password)
                db.add(user)

            return _current(user), self._open_session(db, user)

    def demo_login(self, role: str) -> tuple[CurrentUser, str]:
        """Open a session for a seeded account without its password (DEMO_LOGIN only)."""
        if not self.settings.demo_login:
            raise AuthError("Demo login is off")
        username = dict((r, u) for r, u, _ in self.seed_accounts()).get(role)
        with Session(self.engine) as db:
            user = db.exec(select(User).where(User.username == username, User.role == role)).first()
            if user is None:
                raise AuthError(f"No {role} account; set its seed password and restart")
            return _current(user), self._open_session(db, user)

    def _open_session(self, db: Session, user: User) -> str:
        """Add a session row (and drop expired ones); returns the raw cookie token."""
        now = self._clock()
        db.exec(delete(UserSession).where(UserSession.expires_at <= now))
        raw = secrets.token_urlsafe(32)
        db.add(UserSession(id=token_hash(raw), user_id=user.id, created_at=now, expires_at=now + self.ttl))
        db.commit()
        return raw

    def _verify(self, stored_hash: str | None, password: str) -> bool:
        try:
            ok = self.hasher.verify(stored_hash or self._dummy_hash, password)
        except (VerificationError, InvalidHashError):
            return False
        return ok and stored_hash is not None

    def user_for_token(self, raw: str | None) -> CurrentUser | None:
        if not raw:
            return None
        with Session(self.engine) as db:
            row = db.get(UserSession, token_hash(raw))
            if row is None:
                return None
            if as_utc(row.expires_at) <= self._clock():
                db.delete(row)
                db.commit()
                return None
            user = db.get(User, row.user_id)
            return _current(user) if user else None

    def logout(self, raw: str | None) -> None:
        if not raw:
            return
        with Session(self.engine) as db:
            row = db.get(UserSession, token_hash(raw))
            if row is not None:
                db.delete(row)
                db.commit()


def _current(user: User) -> CurrentUser:
    return CurrentUser(id=user.id, username=user.username, display_name=user.display_name, role=user.role)
