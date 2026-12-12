"""Area setup (B5): the deployment's regency and watched volcano(es), one row.

Province, regency and volcano codes are checked against MAGMA's reference
lists (``area/*``, ``volcano/list``, cached 24 h) before they are saved.
"""

from sqlalchemy.engine import Engine
from sqlmodel import Session

from app.config import Settings
from app.magma.cache import TTL_REFERENCE
from app.magma.client import MagmaClient
from app.models import AreaConfig
from app.timeutil import Clock, as_utc, utcnow


class AreaInvalid(Exception):
    """A province, regency or volcano code MAGMA doesn't know."""


def get_area(db: Session) -> AreaConfig | None:
    return db.get(AreaConfig, 1)


def issuer_name(area: AreaConfig | None) -> str:
    """Who the messages come from: "BPBD Kabupaten Magelang"; "BPBD" until the area is saved."""
    if area is None or not area.city_name:
        return "BPBD"
    return f"BPBD {area.city_name.title()}"


def watched_codes(engine: Engine, settings: Settings) -> list[str]:
    """The saved volcano codes; WATCH_VOLCANO_CODES until the area is first saved."""
    with Session(engine) as db:
        area = get_area(db)
    return list(area.volcano_codes) if area is not None else list(settings.watch_volcano_codes)


def area_dict(area: AreaConfig | None, settings: Settings) -> dict:
    if area is None:
        return {"configured": False, "province_id": None, "province_name": None, "city_id": None,
                "city_name": None, "volcano_codes": list(settings.watch_volcano_codes),
                "eq_radius_km": AreaConfig.model_fields["eq_radius_km"].default,
                "pusdalops_contact": "", "updated_at": None}
    return {"configured": True, **area.model_dump(exclude={"id", "updated_by", "updated_at"}),
            "updated_at": as_utc(area.updated_at)}


class AreaService:
    def __init__(self, engine: Engine, magma: MagmaClient, settings: Settings, clock: Clock = utcnow):
        self.engine = engine
        self.magma = magma
        self.settings = settings
        self._clock = clock

    # --- MAGMA reference lists (cached 24 h) ---------------------------------------

    async def provinces(self) -> list[dict]:
        resp = await self.magma.get("area/provinces", ttl=TTL_REFERENCE, priority=True)
        return list(resp.data.get("data") or [])

    async def cities(self, province_id: str) -> list[dict]:
        resp = await self.magma.get(f"area/provinces/{province_id}/cities", ttl=TTL_REFERENCE, priority=True)
        return list(resp.data.get("data") or [])

    async def volcanoes(self) -> list[dict]:
        resp = await self.magma.get("volcano/list", ttl=TTL_REFERENCE, priority=True)
        return [{"code": v.get("ga_code"), "name": v.get("ga_nama_gapi"), "level": v.get("ga_status")}
                for v in resp.data if v.get("ga_code")]

    # --- config ---------------------------------------------------------------------

    def get(self) -> dict:
        with Session(self.engine) as db:
            return area_dict(get_area(db), self.settings)

    async def save(self, fields: dict, user_id: int) -> dict:
        provinces = {p["id"]: p["name"] for p in await self.provinces()}
        if fields["province_id"] not in provinces:
            raise AreaInvalid(f"Unknown province_id {fields['province_id']}")
        cities = {c["id"]: c["name"] for c in await self.cities(fields["province_id"])}
        if fields["city_id"] not in cities:
            raise AreaInvalid(f"city_id {fields['city_id']} is not in province {fields['province_id']}")
        known = {v["code"] for v in await self.volcanoes()}
        codes = list(dict.fromkeys(fields["volcano_codes"]))  # de-duplicated, order kept
        unknown = [c for c in codes if c not in known]
        if unknown:
            raise AreaInvalid(f"Unknown volcano codes: {', '.join(unknown)}")

        with Session(self.engine) as db:
            area = get_area(db) or AreaConfig(id=1, updated_at=self._clock())
            area.province_id = fields["province_id"]
            area.province_name = provinces[fields["province_id"]]
            area.city_id = fields["city_id"]
            area.city_name = cities[fields["city_id"]]
            area.volcano_codes = codes
            if fields.get("eq_radius_km") is not None:
                area.eq_radius_km = fields["eq_radius_km"]
            if fields.get("pusdalops_contact") is not None:
                area.pusdalops_contact = fields["pusdalops_contact"]
            area.updated_at = self._clock()
            area.updated_by = user_id
            db.add(area)
            db.commit()
            db.refresh(area)
            return area_dict(area, self.settings)
