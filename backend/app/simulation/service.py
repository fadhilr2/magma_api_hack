"""Simulation mode (F7): replay a past MAGMA record through the pipeline.

Replayed events are always ``simulated=True`` and get a unique ``sim:`` dedupe
key, so the same record can be replayed many times. From Phase 4 every output
of a simulated event is labelled "SIMULASI".
"""

from typing import Literal

from sqlalchemy.engine import Engine

from app.drafting.service import DraftService
from app.hazards.volcano import VolcanoAdapter
from app.magma.cache import TTL_REFERENCE, TTL_VAR
from app.models import Event
from app.timeutil import Clock, utcnow
from app.watcher.detect import DetectionStore

Kind = Literal["level_change", "eruption"]
VEN_CANDIDATE_DAYS = 30


class SimulationService:
    def __init__(self, adapter: VolcanoAdapter, engine: Engine, clock: Clock = utcnow,
                 drafts: DraftService | None = None):
        self.adapter = adapter
        self.drafts = drafts
        self.store = DetectionStore(engine, clock)
        self._clock = clock

    async def candidates(self, code: str | None = None) -> list[dict]:
        """Past records that can be replayed.

        Level changes: every volcano's current level and the date it took effect
        (status-date). Eruptions: VENs of the last 30 days, only when a code is
        given (one extra MAGMA call per request).
        """
        magma = self.adapter.magma
        status = await magma.get("volcano/list/status-date", ttl=TTL_REFERENCE, priority=True)
        volcanoes = await self.adapter.volcano_list(priority=True)
        by_name = {v.get("ga_nama_gapi"): v for v in volcanoes.data}

        out: list[dict] = []
        for entry in status.data.get("latest", []):
            for v in entry.get("daftar_gunungapi", []):
                row = by_name.get(v.get("name"))
                if row is None or (code and row.get("ga_code") != code):
                    continue
                out.append({
                    "kind": "level_change",
                    "code": row["ga_code"],
                    "name": row["ga_nama_gapi"],
                    "level": entry.get("level"),
                    "level_label": entry.get("status"),
                    "since": v.get("date"),
                    "label": f"G. {row['ga_nama_gapi']}: {entry.get('status')} sejak {v.get('date')}",
                })
        # Highest level first; within a level, most recent change first.
        out.sort(key=lambda c: c["since"] or "", reverse=True)
        out.sort(key=lambda c: -(c["level"] or 0))

        if code:
            vens = await self.adapter.recent_vens(code, days=VEN_CANDIDATE_DAYS, max_pages=1,
                                                  ttl=TTL_VAR, priority=True)
            for item in vens:
                ev = self.adapter.eruption_event(item)
                out.append({
                    "kind": "eruption",
                    "code": code,
                    "name": ev.subject_name,
                    "ven_id": item["id"],
                    "level_label": ev.level_label,
                    "occurred": ev.local_time_label,
                    "label": ev.title,
                })
        return out

    async def run(self, kind: Kind, code: str, ven_id: str | None = None) -> Event:
        ev = await self.adapter.replay(kind, code, ven_id)
        ev.simulated = True
        ev.title = f"SIMULASI: {ev.title}"
        stamp = self._clock().strftime("%Y%m%dT%H%M%S%f")
        row = self.store.store_event(ev, dedupe_key=f"sim:{ev.dedupe_key}:{stamp}")
        assert row is not None  # the timestamped key is unique
        if self.drafts is not None:
            self.drafts.on_event(row)  # same pipeline as a detected event
        return row

