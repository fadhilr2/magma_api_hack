"""Watcher jobs (docs/backend_architecture.md §5): volcano levels and eruption notices.

Both run every 2 minutes in the app process (one worker only). A job never
raises: MAGMA errors are recorded in ``watch_state`` (``job:<name>``) and shown
on /api/health. Once the daily soft cap is reached, each job skips every
other run, doubling its interval (C2).
"""

import logging
from datetime import timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.engine import Engine

from app.config import Settings
from app.drafting.service import DraftService
from app.hazards.volcano import VolcanoAdapter
from app.localise.area import watched_codes
from app.magma.client import MagmaClient
from app.magma.errors import MagmaError
from app.models import Event
from app.timeutil import Clock, utcnow
from app.watcher.detect import DetectionStore, job_key

log = logging.getLogger("app.watcher")

POLL_INTERVAL = timedelta(minutes=2)
VEN_WINDOW_DAYS = 1  # UTC yesterday..today
VEN_MAX_PAGES = 3

JOB_LEVELS = "poll_volcano_levels"
JOB_ERUPTIONS = "poll_eruptions"


class Watcher:
    def __init__(self, settings: Settings, magma: MagmaClient, engine: Engine, clock: Clock = utcnow,
                 drafts: DraftService | None = None):
        self.settings = settings
        self.drafts = drafts
        self.engine = engine
        self.magma = magma
        self.adapter = VolcanoAdapter(magma, clock)
        self.store = DetectionStore(engine, clock)
        self._clock = clock
        self._soft_cap_runs: dict[str, int] = {}

    @property
    def codes(self) -> list[str]:
        """Watched volcanoes from the area setup (WATCH_VOLCANO_CODES until it is first saved)."""
        return watched_codes(self.engine, self.settings)

    # --- helpers ---------------------------------------------------------

    def _skip_for_soft_cap(self, name: str) -> bool:
        if not self.magma.budget.soft_cap_reached:
            self._soft_cap_runs.pop(name, None)
            return False
        n = self._soft_cap_runs.get(name, 0) + 1
        self._soft_cap_runs[name] = n
        return n % 2 == 0  # run, skip, run, skip ...

    def _record(self, name: str, *, ok: bool, events: int = 0, error: str | None = None,
                skipped: bool = False, note: str | None = None) -> None:
        self.store.set(job_key(name), {
            "last_run_at": self._clock().isoformat(),
            "ok": ok,
            "events_created": events,
            "error": error,
            "skipped": skipped,
            "note": note,
        })

    def _draft(self, row: Event, errors: list[str]) -> None:
        """Open or update the draft for a stored event. A failure keeps the event and is recorded."""
        if self.drafts is None:
            return
        try:
            self.drafts.on_event(row)
        except Exception as exc:
            log.exception("Drafting failed for event %s", row.id)
            errors.append(f"draft for event {row.id} failed: {type(exc).__name__}")

    # --- jobs ------------------------------------------------------------

    async def poll_volcano_levels(self) -> int:
        """Detect level (or level-date) changes of watched volcanoes. Returns events created."""
        name = JOB_LEVELS
        if self._skip_for_soft_cap(name):
            self._record(name, ok=True, skipped=True, note="soft cap reached: every other run skipped")
            return 0
        codes = self.codes
        if not codes:
            self._record(name, ok=True, note="no volcano codes configured (PUT /api/config/area)")
            return 0
        created, draft_errors = 0, []
        try:
            resp = await self.adapter.volcano_list(fresh=True)
            if resp.stale:
                self._record(name, ok=False, error="MAGMA unavailable; stale data is not used for detection")
                return 0
            changes, seeded = self.store.level_changes(resp.data, codes)
            for row, previous in changes:
                ev = await self.adapter.level_change_event(row, previous=previous)
                if stored := self.store.store_event(ev):
                    created += 1
                    log.info("Level change detected: %s", ev.title)
                    self._draft(stored, draft_errors)
                self.store.accept_level(row)
            missing = [c for c in codes if c not in {r.get("ga_code") for r in resp.data}]
            note = "; ".join(filter(None, [
                f"baseline seeded for {', '.join(seeded)}" if seeded else None,
                f"unknown codes: {', '.join(missing)}" if missing else None,
            ])) or None
            self._record(name, ok=not draft_errors, events=created, note=note,
                         error="; ".join(draft_errors) or None)
        except MagmaError as exc:
            self._record(name, ok=False, events=created, error=_describe(exc))
        except Exception as exc:  # never kill the scheduler
            log.exception("%s failed", name)
            self._record(name, ok=False, events=created, error=f"internal error: {type(exc).__name__}")
        return created

    async def poll_eruptions(self) -> int:
        """Detect new VENs of watched volcanoes. Returns events created."""
        name = JOB_ERUPTIONS
        if self._skip_for_soft_cap(name):
            self._record(name, ok=True, skipped=True, note="soft cap reached: every other run skipped")
            return 0
        codes = self.codes
        if not codes:
            self._record(name, ok=True, note="no volcano codes configured (PUT /api/config/area)")
            return 0
        created, seeded, errors = 0, [], []
        for code in codes:
            try:
                items = await self.adapter.recent_vens(code, days=VEN_WINDOW_DAYS, max_pages=VEN_MAX_PAGES)
                new, was_seeded = self.store.new_vens(code, items)
                if was_seeded:
                    seeded.append(code)
                for item in sorted(new, key=lambda i: i.get("iso_datetime", "")):
                    ev = self.adapter.eruption_event(item)
                    if stored := self.store.store_event(ev):
                        created += 1
                        log.info("Eruption notice detected: %s", ev.title)
                        self._draft(stored, errors)
            except MagmaError as exc:
                errors.append(f"{code}: {_describe(exc)}")
            except Exception as exc:
                log.exception("%s failed for %s", name, code)
                errors.append(f"{code}: internal error: {type(exc).__name__}")
        note = f"baseline seeded for {', '.join(seeded)}" if seeded else None
        self._record(name, ok=not errors, events=created, error="; ".join(errors) or None, note=note)
        return created

    def job_states(self) -> dict:
        return {k.removeprefix("job:"): v for k, v in self.store.with_prefix("job:").items()}


def register_jobs(scheduler: AsyncIOScheduler, watcher: Watcher) -> None:
    now = utcnow()
    scheduler.add_job(watcher.poll_volcano_levels, "interval", seconds=POLL_INTERVAL.total_seconds(),
                      id=JOB_LEVELS, next_run_time=now, replace_existing=True)
    # Offset so the two jobs don't fire in the same second.
    scheduler.add_job(watcher.poll_eruptions, "interval", seconds=POLL_INTERVAL.total_seconds(),
                      id=JOB_ERUPTIONS, next_run_time=now + timedelta(seconds=20), replace_existing=True)


def _describe(exc: MagmaError) -> str:
    reason = getattr(exc, "reason", None) or str(exc)
    retry_at = getattr(exc, "retry_at", None)
    return f"{type(exc).__name__}: {reason}" + (f" (retry at {retry_at.isoformat()})" if retry_at else "")
