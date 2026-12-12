"""Simulation mode (F7): replay a past MAGMA record through the pipeline.

Replayed events are always ``simulated=True`` and get a unique ``sim:`` dedupe
key, so the same record can be replayed many times. From Phase 4 every output
of a simulated event is labelled "SIMULASI".

Landslide and earthquake candidates (Phase 9) are listed without the watcher's
filters, so a demo works anywhere: landslides from the area's regency, or all
of Indonesia with ``scope=all``; earthquakes with their distance to the nearest
active village.
"""

from typing import Literal

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.drafting.service import DraftService
from app.hazards.earthquake import nearest
from app.hazards.ground_movement import place_of
from app.hazards.registry import Adapters
from app.hazards.volcano import VolcanoAdapter
from app.localise.area import get_area
from app.magma.cache import TTL_REFERENCE, TTL_VAR
from app.models import Event, Village
from app.timeutil import Clock, utcnow
from app.watcher.detect import DetectionStore

Kind = Literal["level_change", "eruption", "landslide", "earthquake"]
VEN_CANDIDATE_DAYS = 30
FOLLOW_UP_CANDIDATE_DAYS = 60


class SimulationService:
    def __init__(self, adapter: VolcanoAdapter | Adapters, engine: Engine, clock: Clock = utcnow,
                 drafts: DraftService | None = None):
        self.adapters = adapter if isinstance(adapter, Adapters) else Adapters(adapter.magma, clock, adapter)
        self.adapter = self.adapters.volcano
        self.engine = engine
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

    async def ground_movement_candidates(self, scope: Literal["area", "all"] = "area") -> list[dict]:
        """Landslide reports of the last 60 days (one page), newest first."""
        with Session(self.engine) as db:
            area = get_area(db)
        params = {}
        if scope == "area" and area is not None and area.city_id:
            params = {"province_id": area.province_id, "city_id": area.city_id}
        items = await self.adapters.ground_movement.recent(days=FOLLOW_UP_CANDIDATE_DAYS, max_pages=1,
                                                           ttl=TTL_VAR, priority=True, **params)
        return [{"kind": "landslide", "source_id": i["id"], "label": " ".join((i.get("judul") or "").split()),
                 "place": place_of(i), "occurred": i.get("local_datetime"), "time_zone": i.get("time_zone"),
                 "in_area": bool(params)} for i in items if i.get("id")]

    async def earthquake_candidates(self) -> list[dict]:
        """Earthquake studies of the last 60 days (one page), with the nearest active village."""
        with Session(self.engine) as db:
            area = get_area(db)
            villages = [{"name": v.name, "lat": v.lat, "lng": v.lng}
                        for v in db.exec(select(Village).where(Village.active == True)).all()]  # noqa: E712
        radius = area.eq_radius_km if area else None
        items = await self.adapters.earthquake.recent(days=FOLLOW_UP_CANDIDATE_DAYS, max_pages=1,
                                                      ttl=TTL_VAR, priority=True)
        out = []
        for i in items:
            if not i.get("id"):
                continue
            v, km = nearest(i, villages)
            out.append({"kind": "earthquake", "source_id": i["id"], "label": (i.get("judul") or "").strip(),
                        "magnitude": i.get("magnitude"), "depth_km": i.get("kedalaman"),
                        "place": i.get("kota_terdekat"), "occurred": i.get("local_datetime"),
                        "time_zone": i.get("time_zone"), "tsunami_potential": bool(i.get("berpotensi_tsunami")),
                        "nearest_village": v["name"] if v else None,
                        "distance_km": round(km, 1) if km is not None else None,
                        "in_radius": km is not None and radius is not None and km <= radius})
        return out

    async def run(self, kind: Kind, code: str | None = None, source_id: str | None = None) -> Event:
        ev = await self.adapters.replay(kind, code, source_id)
        ev.simulated = True
        ev.title = f"SIMULASI: {ev.title}"
        stamp = self._clock().strftime("%Y%m%dT%H%M%S%f")
        row = self.store.store_event(ev, dedupe_key=f"sim:{ev.dedupe_key}:{stamp}")
        assert row is not None  # the timestamped key is unique
        if self.drafts is not None:
            self.drafts.on_event(row)  # same pipeline as a detected event
        return row

