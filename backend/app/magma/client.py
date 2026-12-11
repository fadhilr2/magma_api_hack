"""The only code that talks to MAGMA (docs/backend_architecture.md §4).

Usage::

    resp = await magma.get("volcano/list", ttl=TTL_REFERENCE)
    resp.data        # parsed JSON (or text for XML endpoints)
    resp.stale       # True when MAGMA failed and an expired cache entry was served
    resp.fetched_at  # when that data came from MAGMA

Paths are relative: ``volcano/list`` → ``/api/v2/volcano/list`` (token, counted
against the budget); ``public/...`` → ``/api/public/...`` (no token, not counted).
"""

import asyncio
import json
import logging
import time
from collections import deque
from collections.abc import Awaitable, Callable
from dataclasses import asdict, dataclass
from datetime import datetime
from typing import Any

import httpx
from sqlalchemy.engine import Engine

from app.config import Settings
from app.magma.cache import Cache, CacheEntry, cache_key
from app.magma.errors import (
    MagmaError,
    MagmaNotFound,
    MagmaRateLimited,
    MagmaUnavailable,
)
from app.magma.ratelimit import Budget
from app.magma.token_store import TokenStore, _retry_after
from app.timeutil import Clock, utcnow

log = logging.getLogger("app.magma.client")
# httpx logs full request URLs at INFO, and the login URL carries secret_key.
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)

TIMEOUT_S = 10.0
RETRY_DELAY_S = 5.0
USER_AGENT = "relay-assistant-backend/0.1"

Sleep = Callable[[float], Awaitable[None]]


@dataclass
class MagmaResponse:
    data: Any
    fetched_at: datetime
    from_cache: bool
    stale: bool


@dataclass
class CallRecord:
    """One line of the outbound call log. Never contains the token or credentials."""

    at: datetime
    path: str
    status: int | str  # HTTP status, or "cache", "stale", "error:<kind>"
    duration_ms: int
    cached: bool


class MagmaClient:
    def __init__(
        self,
        settings: Settings,
        engine: Engine,
        http: httpx.AsyncClient | None = None,
        clock: Clock = utcnow,
        sleep: Sleep = asyncio.sleep,
    ):
        self._http = http or httpx.AsyncClient(
            base_url=settings.magma_base_url,
            timeout=TIMEOUT_S,
            headers={"Accept": "application/json", "User-Agent": USER_AGENT},
        )
        self._clock = clock
        self._sleep = sleep
        self.tokens = TokenStore(settings, engine, clock)
        self.budget = Budget(engine, clock, sleep)
        self.cache = Cache(engine, clock)
        self._inflight: dict[str, asyncio.Future] = {}
        self.calls: deque[CallRecord] = deque(maxlen=50)
        self.last_success_at: datetime | None = None
        self.last_failure: str | None = None

    async def aclose(self) -> None:
        await self._http.aclose()

    # --- public API ------------------------------------------------------

    async def get(
        self,
        path: str,
        params: dict | None = None,
        *,
        ttl: int | None = None,
        fresh: bool = False,
        priority: bool = False,
    ) -> MagmaResponse:
        """GET a MAGMA endpoint.

        ttl:      cache the response for this many seconds (None: don't cache).
        fresh:    skip the cache read but still store the result (watcher polls).
        priority: operator-initiated; allowed past the normal daily hard cap.
        """
        path = path.strip("/")
        key = cache_key(path, params)
        entry = self.cache.get(key) if ttl else None
        if entry and not fresh and entry.is_fresh(self._clock()):
            self._log(path, "cache", 0, cached=True)
            return _response(entry, from_cache=True, stale=False)

        # Single-flight: concurrent requests for the same key share one call.
        if key in self._inflight:
            return await asyncio.shield(self._inflight[key])
        fut: asyncio.Future = asyncio.get_running_loop().create_future()
        self._inflight[key] = fut
        try:
            try:
                body, is_json = await self._fetch(path, params, priority)
            except MagmaUnavailable as exc:
                stale = self.cache.get(key) if ttl else None
                if stale is None:
                    raise
                log.warning("MAGMA unavailable for %s (%s); serving stale cache", path, exc.reason)
                self._log(path, "stale", 0, cached=True)
                result = _response(stale, from_cache=True, stale=True)
            else:
                if ttl:
                    entry = self.cache.put(key, body, is_json, ttl)
                    result = _response(entry, from_cache=False, stale=False)
                else:
                    result = MagmaResponse(_parse(body, is_json), self._clock(), False, False)
            fut.set_result(result)
            return result
        except BaseException as exc:
            fut.set_exception(exc)
            fut.exception()  # mark retrieved so asyncio doesn't warn when nobody else waits
            raise
        finally:
            self._inflight.pop(key, None)

    # --- internals -------------------------------------------------------

    async def _fetch(self, path: str, params: dict | None, priority: bool) -> tuple[str, bool]:
        public = path.startswith("public/")
        url = f"/api/{path}" if public else f"/api/v2/{path}"
        clean = {k: v for k, v in (params or {}).items() if v is not None}

        token = None if public else await self.tokens.get_token(self._http)
        retried_auth = False
        retried_error = False
        while True:
            if not public:
                self.budget.check(priority)
            await self.budget.acquire()
            headers = {"Authorization": f"Bearer {token}"} if token else {}
            started = time.perf_counter()
            try:
                resp = await self._http.get(url, params=clean, headers=headers)
            except httpx.HTTPError as exc:
                kind = type(exc).__name__
                self._log(path, f"error:{kind}", _ms(started), cached=False)
                if not retried_error:
                    retried_error = True
                    await self._sleep(RETRY_DELAY_S)
                    continue
                self.last_failure = f"{path}: {kind}"
                raise MagmaUnavailable(f"MAGMA network error ({kind})") from None

            status = resp.status_code
            self._log(path, status, _ms(started), cached=False)
            if status != 429 and not public:
                self.budget.record()

            if status == 200:
                self.last_success_at = self._clock()
                ctype = resp.headers.get("content-type", "")
                return resp.text, "json" in ctype or _looks_json(resp.text)
            if status == 401 and not public and not retried_auth:
                retried_auth = True
                token = await self.tokens.refresh_after_401(self._http, token)
                continue
            if status == 429:
                until = self.budget.pause(_retry_after(resp, default=60))
                self.last_failure = f"{path}: 429"
                raise MagmaRateLimited("MAGMA rate limit (429)", retry_at=until)
            if status == 404:
                raise MagmaNotFound(path)
            if status >= 500 and not retried_error:
                retried_error = True
                await self._sleep(RETRY_DELAY_S)
                continue
            self.last_failure = f"{path}: HTTP {status}"
            if status >= 500 or status in (401, 403):
                raise MagmaUnavailable(f"MAGMA answered HTTP {status}")
            raise MagmaError(f"MAGMA answered HTTP {status} for {path}")

    def _log(self, path: str, status: int | str, duration_ms: int, cached: bool) -> None:
        rec = CallRecord(self._clock(), path, status, duration_ms, cached)
        self.calls.append(rec)
        log.info("MAGMA %s -> %s (%d ms%s)", path, status, duration_ms, ", cached" if cached else "")

    def recent_calls(self, n: int = 20) -> list[dict]:
        return [asdict(c) for c in list(self.calls)[-n:]][::-1]


def _ms(started: float) -> int:
    return int((time.perf_counter() - started) * 1000)


def _looks_json(text: str) -> bool:
    return text.lstrip()[:1] in ("{", "[")


def _parse(body: str, is_json: bool) -> Any:
    return json.loads(body) if is_json else body


def _response(entry: CacheEntry, from_cache: bool, stale: bool) -> MagmaResponse:
    return MagmaResponse(_parse(entry.body, entry.is_json), entry.fetched_at, from_cache, stale)
