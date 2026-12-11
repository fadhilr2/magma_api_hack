"""Request budget for the app_id (docs/backend_architecture.md §4).

MAGMA: 60 requests/min and 5,000/day per app_id (day = UTC). We keep margins:

- token bucket at 50/min, process-wide;
- daily soft cap 4,000 (watcher slows down; see ``soft_cap_reached``);
- daily hard cap 4,800 for normal calls; ``priority`` (operator-initiated)
  calls may continue up to 4,950;
- after a 429, every call is refused until its Retry-After has passed.
"""

import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy.engine import Engine
from sqlmodel import Session

from app.magma.errors import MagmaBudgetExceeded, MagmaRateLimited
from app.models import MagmaUsage
from app.timeutil import Clock, utcnow

PER_MINUTE = 50
SOFT_CAP = 4000
HARD_CAP = 4800
PRIORITY_CAP = 4950

Sleep = Callable[[float], Awaitable[None]]


@dataclass
class BudgetState:
    utc_day: str
    used_today: int
    soft_cap: int
    hard_cap: int
    priority_cap: int
    paused_until: datetime | None


class Budget:
    def __init__(self, engine: Engine, clock: Clock = utcnow, sleep: Sleep = asyncio.sleep):
        self._engine = engine
        self._clock = clock
        self._sleep = sleep
        self._tokens = float(PER_MINUTE)
        self._last_refill = clock()
        self._lock = asyncio.Lock()
        self._paused_until: datetime | None = None

    def _day(self) -> str:
        return self._clock().strftime("%Y-%m-%d")

    def used_today(self) -> int:
        with Session(self._engine) as s:
            row = s.get(MagmaUsage, self._day())
            return row.count if row else 0

    @property
    def soft_cap_reached(self) -> bool:
        return self.used_today() >= SOFT_CAP

    def check(self, priority: bool) -> None:
        """Raise if a call may not be made now. Does not consume anything."""
        now = self._clock()
        if self._paused_until and now < self._paused_until:
            raise MagmaRateLimited("Paused after MAGMA 429", retry_at=self._paused_until)
        used = self.used_today()
        cap = PRIORITY_CAP if priority else HARD_CAP
        if used >= cap:
            tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=0, second=0, microsecond=0)
            raise MagmaBudgetExceeded(f"Daily budget cap reached ({used}/{cap})", retry_at=tomorrow)

    async def acquire(self) -> None:
        """Take one token from the per-minute bucket, waiting if it is empty."""
        async with self._lock:
            while True:
                now = self._clock()
                elapsed = (now - self._last_refill).total_seconds()
                self._tokens = min(PER_MINUTE, self._tokens + elapsed * PER_MINUTE / 60)
                self._last_refill = now
                if self._tokens >= 1:
                    self._tokens -= 1
                    return
                await self._sleep((1 - self._tokens) * 60 / PER_MINUTE)

    def record(self) -> None:
        """Count one request MAGMA served (anything but a 429)."""
        day = self._day()
        with Session(self._engine) as s:
            row = s.get(MagmaUsage, day) or MagmaUsage(utc_day=day, count=0)
            row.count += 1
            s.add(row)
            s.commit()

    def pause(self, seconds: int) -> datetime:
        until = self._clock() + timedelta(seconds=seconds)
        if self._paused_until is None or until > self._paused_until:
            self._paused_until = until
        return self._paused_until

    def state(self) -> BudgetState:
        now = self._clock()
        paused = self._paused_until if self._paused_until and now < self._paused_until else None
        return BudgetState(
            utc_day=self._day(),
            used_today=self.used_today(),
            soft_cap=SOFT_CAP,
            hard_cap=HARD_CAP,
            priority_cap=PRIORITY_CAP,
            paused_until=paused,
        )
