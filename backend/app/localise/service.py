"""Village posts and their hazard zones (F4; docs/backend_architecture.md §6, §9).

Zones come from MAGMA's public ``my-location`` lookup (no token, not counted
against the budget) when a village is saved, and are stored on the row. The
modelled ``volcano_advisory`` is kept apart from the KRB level: it is never a
KRB zone and is never shown as one.
"""

import logging
import re
from datetime import datetime

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.localise.area import get_area
from app.magma.cache import TTL_LOCATION
from app.magma.client import MagmaClient
from app.magma.errors import MagmaError
from app.models import Village
from app.timeutil import Clock, as_utc, utcnow

log = logging.getLogger("app.localise")

MY_LOCATION = "public/geohazard/my-location"
# my-location's accepted range (docs/api/magma-api.md); MAGMA answers 400 outside it.
LAT_RANGE = (-11.5, 6.5)
LNG_RANGE = (94.5, 141.5)
KRB_LEVELS = (1, 2, 3)


class VillageNotFound(Exception):
    pass


def _text(v) -> str | None:
    s = str(v).strip() if v is not None else ""
    return s or None


def parse_zones(data: dict) -> dict:
    """my-location ``data`` → the zones a draft shows. Unknown keys (map-layer IDs) are dropped."""
    volcano = data.get("volcano") or None
    krb = None
    if volcano:
        try:
            level = int(volcano.get("indga"))
        except (TypeError, ValueError):
            level = None
        if level in KRB_LEVELS:
            krb = {"volcano_name": _text(volcano.get("namobj")), "level": level,
                   "remark": _text(volcano.get("remark"))}
    advisory = data.get("volcano_advisory") or None
    gm = data.get("ground_movement") or None
    eq = data.get("earthquake") or None
    ts = data.get("tsunami") or None
    return {
        "provinsi": _text(data.get("provinsi")),
        "kab_kota": _text(data.get("kab_kota")),
        "krb": krb,
        # Modelled overlay, not a KRB zone: only a name and its remark, never a level.
        "volcano_advisory": {"name": _text(advisory.get("namobj")), "remark": _text(advisory.get("remark"))}
        if advisory else None,
        "ground_movement": {"level": _text(gm.get("unsur")), "keterangan": _text(gm.get("keterangan"))}
        if gm else None,
        "earthquake": {"kelas": _text(eq.get("kelas")), "keterangan": _text(eq.get("namobj"))} if eq else None,
        "tsunami": {"level": _text(ts.get("unsur")), "wilayah": _text(ts.get("wilayah")),
                    "tahun": _text(ts.get("tahun"))} if ts else None,
    }


_REGENCY_PREFIX = re.compile(r"^(KABUPATEN|KAB\.?)\s+")


def _region(name: str | None) -> str:
    """Compare MAGMA's two spellings: area/* says "KABUPATEN MAGELANG" / "KOTA MAGELANG",
    my-location says "MAGELANG" / "KOTA MAGELANG". Only the regency prefix is dropped,
    so a city never matches the regency of the same name."""
    return " ".join(_REGENCY_PREFIX.sub("", (name or "").strip().upper()).split())


def village_dict(v: Village) -> dict:
    return {
        "id": v.id,
        "name": v.name,
        "kecamatan": v.kecamatan,
        "lat": v.lat,
        "lng": v.lng,
        "contact_label": v.contact_label,
        "zones": v.zones_json,
        "zones_fetched_at": as_utc(v.zones_fetched_at),
        "zones_error": v.zones_error,
        "active": v.active,
        "created_at": as_utc(v.created_at),
        "updated_at": as_utc(v.updated_at),
    }


def snapshot(db: Session) -> list[dict]:
    """Active villages as a draft stores them (zones as saved; no MAGMA call)."""
    rows = db.exec(select(Village).where(Village.active == True).order_by(Village.name, Village.id)).all()  # noqa: E712
    return [{"id": v.id, "name": v.name, "kecamatan": v.kecamatan, "contact_label": v.contact_label,
             "lat": v.lat, "lng": v.lng, "zones": v.zones_json} for v in rows]


class VillageService:
    def __init__(self, engine: Engine, magma: MagmaClient, clock: Clock = utcnow):
        self.engine = engine
        self.magma = magma
        self._clock = clock

    # --- zones ------------------------------------------------------------------

    async def _lookup(self, lat: float, lng: float, *, fresh: bool = False) -> tuple[dict | None, str | None]:
        """(parsed zones, None) or (None, error). Never raises for MAGMA failures."""
        try:
            resp = await self.magma.get(MY_LOCATION, {"lat": lat, "lng": lng}, ttl=TTL_LOCATION,
                                        fresh=fresh, priority=True)
        except MagmaError as exc:
            reason = getattr(exc, "reason", None) or str(exc)
            log.warning("my-location failed for %s,%s: %s", lat, lng, reason)
            return None, f"{type(exc).__name__}: {reason}"
        body = resp.data if isinstance(resp.data, dict) else {}
        if not body.get("success", True) or not isinstance(body.get("data"), dict):
            return None, f"Unexpected my-location response: {body.get('message') or 'no data'}"
        return parse_zones(body["data"]), None

    def _apply_zones(self, v: Village, zones: dict | None, error: str | None, now: datetime) -> None:
        if zones is not None:
            v.zones_json, v.zones_fetched_at, v.zones_error = zones, now, None
        else:
            v.zones_error = error  # keep the last good zones, if any

    def _warnings(self, db: Session, v: Village) -> list[str]:
        out = []
        if v.zones_error:
            out.append(f"Zona belum dapat diambil dari MAGMA ({v.zones_error}); coba refresh-zones nanti.")
        area = get_area(db)
        zones = v.zones_json or {}
        if area and area.city_name and zones.get("kab_kota") and _region(zones["kab_kota"]) != _region(area.city_name):
            out.append(f"Koordinat berada di {zones['kab_kota']}, bukan {area.city_name}.")
        return out

    # --- CRUD ---------------------------------------------------------------------

    def list(self, include_inactive: bool = False) -> list[dict]:
        with Session(self.engine) as db:
            q = select(Village).order_by(Village.name, Village.id)
            if not include_inactive:
                q = q.where(Village.active == True)  # noqa: E712
            return [village_dict(v) for v in db.exec(q).all()]

    def _load(self, db: Session, village_id: int) -> Village:
        v = db.get(Village, village_id)
        if v is None:
            raise VillageNotFound(village_id)
        return v

    def _out(self, db: Session, v: Village) -> dict:
        return {**village_dict(v), "warnings": self._warnings(db, v)}

    async def create(self, fields: dict) -> dict:
        zones, error = await self._lookup(fields["lat"], fields["lng"])
        now = self._clock()
        with Session(self.engine) as db:
            v = Village(**fields, created_at=now, updated_at=now)
            self._apply_zones(v, zones, error, now)
            db.add(v)
            db.commit()
            db.refresh(v)
            return self._out(db, v)

    async def update(self, village_id: int, fields: dict) -> dict:
        with Session(self.engine) as db:
            v = self._load(db, village_id)
            moved = any(k in fields and fields[k] != getattr(v, k) for k in ("lat", "lng"))
            lat, lng = fields.get("lat", v.lat), fields.get("lng", v.lng)
        lookup = await self._lookup(lat, lng) if moved else None  # MAGMA call outside the session
        now = self._clock()
        with Session(self.engine) as db:
            v = self._load(db, village_id)
            for k, val in fields.items():
                setattr(v, k, val)
            if lookup is not None:
                v.zones_json = None  # zones of the old point no longer apply
                self._apply_zones(v, *lookup, now)
            v.updated_at = now
            db.add(v)
            db.commit()
            db.refresh(v)
            return self._out(db, v)

    def deactivate(self, village_id: int) -> dict:
        with Session(self.engine) as db:
            v = self._load(db, village_id)
            v.active = False
            v.updated_at = self._clock()
            db.add(v)
            db.commit()
            db.refresh(v)
            return village_dict(v)

    async def refresh_zones(self, village_id: int) -> dict:
        with Session(self.engine) as db:
            v = self._load(db, village_id)
            lat, lng = v.lat, v.lng
        zones, error = await self._lookup(lat, lng, fresh=True)
        now = self._clock()
        with Session(self.engine) as db:
            v = self._load(db, village_id)
            self._apply_zones(v, zones, error, now)
            v.updated_at = now
            db.add(v)
            db.commit()
            db.refresh(v)
            return self._out(db, v)
