"""Watcher jobs (docs/backend_architecture.md §5).

- Volcano levels and eruption notices: every 2 minutes.
- ``poll_highlights`` (5 min): ``home/esdm``'s latest landslide and earthquake;
  a change runs the matching sweep at once.
- ``sweep_ground_movement`` and ``sweep_earthquakes`` (30 min): new landslide
  reports in the area's regency; new earthquake studies whose epicentre is
  within ``eq_radius_km`` of an active village.
- ``recheck_pending`` (15 min): reports still waiting for PVMBG's
  recommendation; volcano drafts whose VAR was older than the level change.

The first run of every detector seeds a baseline and creates no events. Jobs
run in the app process (one worker only). A job never
raises: MAGMA errors are recorded in ``watch_state`` (``job:<name>``) and shown
on /api/health. Once the daily soft cap is reached, each job skips every
other run, doubling its interval (C2).
"""

import logging
from datetime import datetime, timedelta

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from sqlalchemy.engine import Engine

from app.config import Settings
from app.drafting.service import DraftService
from sqlmodel import Session, select

from app.hazards.earthquake import nearest
from app.hazards.registry import Adapters
from app.hazards.volcano import VolcanoAdapter
from app.localise.area import get_area, watched_codes
from app.magma.client import MagmaClient
from app.magma.errors import MagmaError
from app.models import AreaConfig, Draft, Event, Village
from app.timeutil import Clock, as_utc, utcnow
from app.watcher.detect import DetectionStore, job_key
from app.workflow.log import add_log

log = logging.getLogger("app.watcher")

POLL_INTERVAL = timedelta(minutes=2)
VEN_WINDOW_DAYS = 1  # UTC yesterday..today
VEN_MAX_PAGES = 3

JOB_LEVELS = "poll_volcano_levels"
JOB_ERUPTIONS = "poll_eruptions"
JOB_HIGHLIGHTS = "poll_highlights"
JOB_GROUND_MOVEMENT = "sweep_ground_movement"
JOB_EARTHQUAKES = "sweep_earthquakes"
JOB_RECHECK = "recheck_pending"

HIGHLIGHTS_INTERVAL = timedelta(minutes=5)
SWEEP_INTERVAL = timedelta(minutes=30)
RECHECK_INTERVAL = timedelta(minutes=15)
GM_WINDOW_DAYS = 7  # landslide reports are published days after the event
EQ_WINDOW_DAYS = 3
SWEEP_MAX_PAGES = 2
PENDING_MAX_AGE = timedelta(days=14)
BASELINE_MAX = 1000  # ids kept per baseline

HIGHLIGHTS_KEY = "highlights"
GM_BASELINE = "gm-baseline"
EQ_BASELINE = "eq-baseline"
GM_PENDING = "gm-pending"
EQ_PENDING = "eq-pending"
VAR_NEW_NOTE = "Laporan VAR baru tersedia ({noticenumber}): pilih Bangun ulang untuk memakai rekomendasinya."


class Watcher:
    def __init__(self, settings: Settings, magma: MagmaClient, engine: Engine, clock: Clock = utcnow,
                 drafts: DraftService | None = None):
        self.settings = settings
        self.drafts = drafts
        self.engine = engine
        self.magma = magma
        self.adapter = VolcanoAdapter(magma, clock)
        self.adapters = Adapters(magma, clock, volcano=self.adapter)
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

    # --- follow-ups: landslides and earthquakes (Phase 9) -----------------

    def _area(self) -> AreaConfig | None:
        with Session(self.engine) as db:
            return get_area(db)

    def _villages(self) -> list[dict]:
        with Session(self.engine) as db:
            rows = db.exec(select(Village).where(Village.active == True)).all()  # noqa: E712
            return [{"id": v.id, "name": v.name, "lat": v.lat, "lng": v.lng} for v in rows]

    def _baseline(self, key: str, ids: list[str]) -> set[str] | None:
        """Known ids, or None after seeding the baseline with ``ids`` (first run)."""
        known = self.store.get(key)
        if known is None:
            self.store.set(key, ids[-BASELINE_MAX:])
            return None
        return set(known)

    def _remember(self, key: str, ids: list[str]) -> None:
        if not ids:
            return
        known = list(self.store.get(key) or [])
        known += [i for i in ids if i not in known]
        self.store.set(key, known[-BASELINE_MAX:])

    def _pending_add(self, key: str, item_id: str, summary: dict | None = None) -> None:
        pending = dict(self.store.get(key) or {})
        pending.setdefault(item_id, {"since": self._clock().isoformat(), "summary": summary})
        self.store.set(key, pending)

    def _store_and_draft(self, ev, errors: list[str]) -> bool:
        if stored := self.store.store_event(ev):
            log.info("%s detected: %s", ev.subtype, ev.title)
            self._draft(stored, errors)
            return True
        return False

    async def poll_highlights(self) -> int:
        """Watch home/esdm's latest landslide and earthquake; a change runs that sweep now."""
        name = JOB_HIGHLIGHTS
        if self._skip_for_soft_cap(name):
            self._record(name, ok=True, skipped=True, note="soft cap reached: every other run skipped")
            return 0
        created = 0
        try:
            resp = await self.magma.get("home/esdm", fresh=True)
            if resp.stale:
                self._record(name, ok=False, error="MAGMA unavailable; stale data is not used for detection")
                return 0
            data = resp.data if isinstance(resp.data, dict) else {}
            current = {k: {f: (data.get(k) or {}).get(f) for f in ("lokasi", "date")}
                       for k in ("gerakan_tanah", "gempa_bumi")}
            previous = self.store.get(HIGHLIGHTS_KEY)
            self.store.set(HIGHLIGHTS_KEY, current)
            if previous is None:
                self._record(name, ok=True, note="baseline seeded")
                return 0
            triggered = []
            if previous.get("gerakan_tanah") != current["gerakan_tanah"]:
                triggered.append(JOB_GROUND_MOVEMENT)
                created += await self.sweep_ground_movement()
            if previous.get("gempa_bumi") != current["gempa_bumi"]:
                triggered.append(JOB_EARTHQUAKES)
                created += await self.sweep_earthquakes()
            self._record(name, ok=True, events=created,
                         note=f"changed: ran {', '.join(triggered)}" if triggered else None)
        except MagmaError as exc:
            self._record(name, ok=False, events=created, error=_describe(exc))
        except Exception as exc:
            log.exception("%s failed", name)
            self._record(name, ok=False, events=created, error=f"internal error: {type(exc).__name__}")
        return created

    async def sweep_ground_movement(self) -> int:
        """New landslide reports in the area's regency. Without a recommendation they wait (pending)."""
        name = JOB_GROUND_MOVEMENT
        if self._skip_for_soft_cap(name):
            self._record(name, ok=True, skipped=True, note="soft cap reached: every other run skipped")
            return 0
        area = self._area()
        if area is None or not area.province_id or not area.city_id:
            self._record(name, ok=True, note="area not configured (PUT /api/config/area)")
            return 0
        gm = self.adapters.ground_movement
        created, pending, errors = 0, 0, []
        try:
            items = await gm.recent(days=GM_WINDOW_DAYS, province_id=area.province_id, city_id=area.city_id,
                                    max_pages=SWEEP_MAX_PAGES, fresh=True)
            ids = [i["id"] for i in items if i.get("id")]
            known = self._baseline(GM_BASELINE, ids)
            if known is None:
                self._record(name, ok=True, note=f"baseline seeded ({len(ids)} reports)")
                return 0
            done = []
            for item in sorted((i for i in items if i.get("id") and i["id"] not in known),
                               key=lambda i: i.get("iso_datetime") or ""):
                try:
                    detail = await gm.detail(item["id"], fresh=True)
                except MagmaError as exc:
                    errors.append(f"{item['id']}: {_describe(exc)}")
                    continue  # not remembered: retried next sweep
                ev = gm.event(detail, summary=item)
                if ev is None:
                    self._pending_add(GM_PENDING, item["id"], _gm_summary(item))
                    pending += 1
                elif self._store_and_draft(ev, errors):
                    created += 1
                done.append(item["id"])
            self._remember(GM_BASELINE, done)
            self._record(name, ok=not errors, events=created, error="; ".join(errors) or None,
                         note=f"{pending} waiting for PVMBG's recommendation" if pending else None)
        except MagmaError as exc:
            self._record(name, ok=False, events=created, error=_describe(exc))
        except Exception as exc:
            log.exception("%s failed", name)
            self._record(name, ok=False, events=created, error=f"internal error: {type(exc).__name__}")
        return created

    async def sweep_earthquakes(self) -> int:
        """New earthquake studies whose epicentre is within the area's radius of an active village."""
        name = JOB_EARTHQUAKES
        if self._skip_for_soft_cap(name):
            self._record(name, ok=True, skipped=True, note="soft cap reached: every other run skipped")
            return 0
        eq = self.adapters.earthquake
        created, ignored, pending, errors = 0, 0, 0, []
        try:
            items = await eq.recent(days=EQ_WINDOW_DAYS, max_pages=SWEEP_MAX_PAGES, fresh=True)
            ids = [i["id"] for i in items if i.get("id")]
            known = self._baseline(EQ_BASELINE, ids)
            if known is None:
                self._record(name, ok=True, note=f"baseline seeded ({len(ids)} studies)")
                return 0
            area = self._area()
            radius = area.eq_radius_km if area else AreaConfig.model_fields["eq_radius_km"].default
            villages = self._villages()
            done = []
            for item in sorted((i for i in items if i.get("id") and i["id"] not in known),
                               key=lambda i: i.get("local_datetime") or ""):
                done.append(item["id"])
                _, km = nearest(item, villages)
                if km is None or km > radius:
                    ignored += 1
                    continue
                ev = eq.event(item)
                if ev is None:
                    self._pending_add(EQ_PENDING, item["id"])
                    pending += 1
                elif self._store_and_draft(ev, errors):
                    created += 1
            self._remember(EQ_BASELINE, done)
            note = "; ".join(filter(None, [
                "no active villages: every study ignored" if not villages else None,
                f"{ignored} outside {radius:g} km" if ignored and villages else None,
                f"{pending} waiting for PVMBG's recommendation" if pending else None,
            ])) or None
            self._record(name, ok=not errors, events=created, error="; ".join(errors) or None, note=note)
        except MagmaError as exc:
            self._record(name, ok=False, events=created, error=_describe(exc))
        except Exception as exc:
            log.exception("%s failed", name)
            self._record(name, ok=False, events=created, error=f"internal error: {type(exc).__name__}")
        return created

    async def recheck_pending(self) -> int:
        """Reports waiting for a recommendation, and volcano drafts waiting for a newer VAR."""
        name = JOB_RECHECK
        if self._skip_for_soft_cap(name):
            self._record(name, ok=True, skipped=True, note="soft cap reached: every other run skipped")
            return 0
        created, dropped, flagged, errors = 0, 0, 0, []
        try:
            for key, adapter in ((GM_PENDING, self.adapters.ground_movement), (EQ_PENDING, self.adapters.earthquake)):
                pending = dict(self.store.get(key) or {})
                for item_id, meta in list(pending.items()):
                    since = _parse(meta.get("since"))
                    if since is None or self._clock() - since > PENDING_MAX_AGE:
                        pending.pop(item_id)
                        dropped += 1
                        continue
                    try:
                        detail = await adapter.detail(item_id, fresh=True)
                    except MagmaError as exc:
                        errors.append(f"{item_id}: {_describe(exc)}")
                        continue
                    ev = (adapter.event(detail, summary=meta.get("summary")) if key == GM_PENDING
                          else adapter.event(detail))
                    if ev is None:
                        continue
                    if self._store_and_draft(ev, errors):
                        created += 1
                    pending.pop(item_id)
                self.store.set(key, pending)
            flagged = await self._recheck_var(errors)
            waiting = len(self.store.get(GM_PENDING) or {}) + len(self.store.get(EQ_PENDING) or {})
            note = "; ".join(filter(None, [
                f"{waiting} still waiting" if waiting else None,
                f"{dropped} dropped after {PENDING_MAX_AGE.days} days" if dropped else None,
                f"{flagged} volcano draft(s) told a new VAR exists" if flagged else None,
            ])) or None
            self._record(name, ok=not errors, events=created, error="; ".join(errors) or None, note=note)
        except MagmaError as exc:
            self._record(name, ok=False, events=created, error=_describe(exc))
        except Exception as exc:
            log.exception("%s failed", name)
            self._record(name, ok=False, events=created, error=f"internal error: {type(exc).__name__}")
        return created

    async def _recheck_var(self, errors: list[str]) -> int:
        """Unsent real level-change drafts quoting an outdated VAR: note when a newer VAR exists.

        The draft itself is not changed: the operator chooses "Bangun ulang" (rebuild).
        """
        with Session(self.engine) as db:
            drafts = db.exec(select(Draft).where(
                Draft.hazard == "volcano", Draft.subtype == "level_change", Draft.simulated == False,  # noqa: E712
                Draft.status != "sent", Draft.new_data_note == None)).all()  # noqa: E711
            todo = []
            for d in drafts:
                ev = db.get(Event, d.event_id)
                if ev and (ev.payload.get("flags") or {}).get("var_outdated"):
                    src = d.locked_json.get("recommendation_source") or {}
                    todo.append((d.id, d.subject_code, src.get("noticenumber")))
        flagged = 0
        for draft_id, code, noticenumber in todo:
            try:
                var = await self.adapter.latest_var(code)
            except MagmaError as exc:
                errors.append(f"VAR {code}: {_describe(exc)}")
                continue
            newest = ((var or {}).get("laporan_terakhir") or {}).get("noticenumber")
            if not newest or newest == noticenumber:
                continue
            with Session(self.engine) as db:
                d = db.get(Draft, draft_id)
                if d is None or d.status == "sent" or d.new_data_note:
                    continue
                d.new_data_note = VAR_NEW_NOTE.format(noticenumber=newest)
                d.updated_at = self._clock()
                db.add(d)
                add_log(db, d, "new_data", self._clock(), from_status=d.status, note=d.new_data_note)
                db.commit()
            flagged += 1
        return flagged

    def job_states(self) -> dict:
        return {k.removeprefix("job:"): v for k, v in self.store.with_prefix("job:").items()}


def register_jobs(scheduler: AsyncIOScheduler, watcher: Watcher) -> None:
    now = utcnow()
    scheduler.add_job(watcher.poll_volcano_levels, "interval", seconds=POLL_INTERVAL.total_seconds(),
                      id=JOB_LEVELS, next_run_time=now, replace_existing=True)
    # Offset so the two jobs don't fire in the same second.
    scheduler.add_job(watcher.poll_eruptions, "interval", seconds=POLL_INTERVAL.total_seconds(),
                      id=JOB_ERUPTIONS, next_run_time=now + timedelta(seconds=20), replace_existing=True)
    scheduler.add_job(watcher.poll_highlights, "interval", seconds=HIGHLIGHTS_INTERVAL.total_seconds(),
                      id=JOB_HIGHLIGHTS, next_run_time=now + timedelta(seconds=40), replace_existing=True)
    scheduler.add_job(watcher.sweep_ground_movement, "interval", seconds=SWEEP_INTERVAL.total_seconds(),
                      id=JOB_GROUND_MOVEMENT, next_run_time=now + timedelta(seconds=60), replace_existing=True)
    scheduler.add_job(watcher.sweep_earthquakes, "interval", seconds=SWEEP_INTERVAL.total_seconds(),
                      id=JOB_EARTHQUAKES, next_run_time=now + timedelta(seconds=80), replace_existing=True)
    scheduler.add_job(watcher.recheck_pending, "interval", seconds=RECHECK_INTERVAL.total_seconds(),
                      id=JOB_RECHECK, next_run_time=now + timedelta(seconds=100), replace_existing=True)


def _gm_summary(item: dict) -> dict:
    """The list-item fields a landslide event needs later (place names and coordinates)."""
    return {k: item.get(k) for k in ("provinsi", "kabupaten_kota", "kecamatan", "kelurahan", "latitude", "longitude")}


def _parse(value: str | None) -> datetime | None:
    try:
        return as_utc(datetime.fromisoformat(value or ""))
    except ValueError:
        return None


def _describe(exc: MagmaError) -> str:
    reason = getattr(exc, "reason", None) or str(exc)
    retry_at = getattr(exc, "retry_at", None)
    return f"{type(exc).__name__}: {reason}" + (f" (retry at {retry_at.isoformat()})" if retry_at else "")
