"""Server-side cache of MAGMA responses (docs/backend_architecture.md §4).

Entries are kept after they expire so they can be served, flagged stale,
when MAGMA is unavailable.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import urlencode

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.models import MagmaCache
from app.timeutil import Clock, as_utc, utcnow

# TTLs in seconds, by use (backend_architecture.md §4 "Cache TTLs").
TTL_REFERENCE = 24 * 3600  # area/*, volcano/list as reference data
TTL_LOCATION = 30 * 24 * 3600  # public/geohazard/my-location
TTL_VAR = 10 * 60  # volcano/var/:code
TTL_IMAGES = 5 * 60  # volcano/visual, volcano/helicorder
TTL_PRESS = 30 * 60  # press-release
TTL_DETAIL = 3600  # ven/:id, ground-movement/:id, earthquake-tsunami/:id


def cache_key(path: str, params: dict | None) -> str:
    clean = {k: v for k, v in (params or {}).items() if v is not None}
    query = urlencode(sorted((k, str(v)) for k, v in clean.items()))
    return f"{path}?{query}" if query else path


@dataclass
class CacheEntry:
    body: str
    is_json: bool
    fetched_at: datetime
    ttl_s: int

    def is_fresh(self, now: datetime) -> bool:
        return now - self.fetched_at < timedelta(seconds=self.ttl_s)


class Cache:
    def __init__(self, engine: Engine, clock: Clock = utcnow):
        self._engine = engine
        self._clock = clock

    def get(self, key: str) -> CacheEntry | None:
        with Session(self._engine) as s:
            row = s.get(MagmaCache, key)
            if row is None:
                return None
            return CacheEntry(row.body, row.is_json, as_utc(row.fetched_at), row.ttl_s)

    def put(self, key: str, body: str, is_json: bool, ttl_s: int) -> CacheEntry:
        now = self._clock()
        with Session(self._engine) as s:
            row = s.get(MagmaCache, key) or MagmaCache(key=key, body="", fetched_at=now, ttl_s=ttl_s)
            row.body, row.is_json, row.fetched_at, row.ttl_s = body, is_json, now, ttl_s
            s.add(row)
            s.commit()
        return CacheEntry(body, is_json, now, ttl_s)

    def count(self) -> tuple[int, int]:
        """(entries, expired entries)."""
        now = self._clock()
        with Session(self._engine) as s:
            rows = s.exec(select(MagmaCache.fetched_at, MagmaCache.ttl_s)).all()
        expired = sum(1 for f, t in rows if now - as_utc(f) >= timedelta(seconds=t))
        return len(rows), expired
