"""Earthquake adapter: PVMBG earthquake studies (kajian gempa) → NormalizedEvent.

- List: ``earthquake-tsunami/filter?start_date``. It has no area parameter
  (docs/backend_architecture.md §2.6), so studies are kept by distance from the
  epicentre to the area's villages. List items carry the full text.
- ``deskripsi`` and ``rekomendasi`` are HTML: markup removed, wording kept (C3).
- Tsunami warnings are BMKG's remit: a study with ``berpotensi_tsunami`` gets a
  note saying so.
"""

import math
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from app.hazards.base import NoRecommendation, NormalizedEvent, Point
from app.hazards.text import to_plain_text
from app.magma.cache import TTL_DETAIL
from app.magma.client import MagmaClient
from app.magma.errors import MagmaNotFound
from app.timeutil import LABEL_TZ, Clock, format_date_id, utcnow

EARTH_RADIUS_KM = 6371.0


def eq_dedupe_key(study_id: str) -> str:
    return f"eq:{study_id}"


def distance_km(a_lat: float, a_lng: float, b_lat: float, b_lng: float) -> float:
    """Great-circle (haversine) distance."""
    p1, p2 = math.radians(a_lat), math.radians(b_lat)
    dp, dl = p2 - p1, math.radians(b_lng - a_lng)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


def epicentre(item: dict) -> Point | None:
    try:
        return Point(lat=float(item["latitude"]), lng=float(item["longitude"]))
    except (KeyError, TypeError, ValueError):
        return None


def nearest(item: dict, villages: list[dict]) -> tuple[dict | None, float | None]:
    """The village closest to the epicentre and its distance (km); (None, None) if unknown."""
    p = epicentre(item)
    best, best_km = None, None
    if p is None:
        return None, None
    for v in villages:
        if v.get("lat") is None or v.get("lng") is None:
            continue
        km = distance_km(p.lat, p.lng, v["lat"], v["lng"])
        if best_km is None or km < best_km:
            best, best_km = v, km
    return best, best_km


def _number_id(x) -> str:
    """5.3 → "5,3" (Indonesian decimal comma, as MAGMA's own text writes it)."""
    return f"{x:g}".replace(".", ",") if isinstance(x, (int, float)) else str(x)


def _occurred(item: dict) -> tuple[datetime, str]:
    """(UTC time, "30 Okt 2026 03:32 WIB") from local_datetime and the zone label."""
    tz_label = item.get("time_zone") or item.get("zone") or "WIB"
    tz = ZoneInfo(LABEL_TZ.get(tz_label, "Asia/Jakarta"))
    raw = item.get("local_datetime") or item.get("date") or ""
    local = datetime.fromisoformat(raw).replace(tzinfo=tz)
    return local.astimezone(ZoneInfo("UTC")), f"{format_date_id(date(local.year, local.month, local.day))} " \
                                               f"{local:%H:%M} {tz_label}"


class EarthquakeAdapter:
    hazard = "earthquake"

    def __init__(self, magma: MagmaClient, clock: Clock = utcnow):
        self.magma = magma
        self._clock = clock

    async def recent(self, *, days: int, max_pages: int = 2, ttl: int | None = None, fresh: bool = False,
                     priority: bool = False) -> list[dict]:
        """Studies from ``days`` UTC days ago up to now (no ``end_date``, as for the other filters)."""
        start = self._clock().date() - timedelta(days=max(days, 1))
        items: list[dict] = []
        for page in range(1, max_pages + 1):
            resp = await self.magma.get("earthquake-tsunami/filter",
                                        {"start_date": start.isoformat(), "page": page},
                                        ttl=ttl, fresh=fresh, priority=priority)
            items.extend(resp.data.get("data") or [])
            if page >= ((resp.data.get("meta") or {}).get("last_page") or 1):
                break
        return items

    async def detail(self, study_id: str, *, fresh: bool = False, priority: bool = False) -> dict:
        resp = await self.magma.get(f"earthquake-tsunami/{study_id}", ttl=TTL_DETAIL, fresh=fresh,
                                    priority=priority)
        data = resp.data.get("data") if isinstance(resp.data, dict) else None
        if not data or not data.get("id"):
            raise MagmaNotFound(f"earthquake-tsunami {study_id}")
        return data

    def event(self, item: dict) -> NormalizedEvent | None:
        """Event for a study (list item or detail, same shape); None without a recommendation."""
        recommendation = to_plain_text(item.get("rekomendasi"))
        if not recommendation:
            return None
        try:
            occurred, label = _occurred(item)
        except (TypeError, ValueError):
            occurred, label = self._clock(), item.get("local_datetime") or ""
        flags = {
            "magnitude": item.get("magnitude"),
            "magnitude_label": f"M {_number_id(item['magnitude'])}" if item.get("magnitude") is not None else None,
            "depth_km": item.get("kedalaman"),
            "nearest_city": item.get("kota_terdekat"),
            "intensity": item.get("intensitas"),
            "tsunami_potential": bool(item.get("berpotensi_tsunami")),
            "time_zone": item.get("time_zone") or item.get("zone"),
        }
        return NormalizedEvent(
            dedupe_key=eq_dedupe_key(item["id"]),
            hazard="earthquake",
            kind="follow_up",
            subtype="earthquake",
            source_id=item["id"],
            subject_name=item.get("kota_terdekat") or item.get("lokasi"),
            title=(item.get("judul") or "Kajian gempa bumi").strip(),
            occurred_at_utc=occurred,
            local_time_label=label,
            recommendation=recommendation,
            description=to_plain_text(item.get("deskripsi")),
            location=epicentre(item),
            source_url=(item.get("share") or {}).get("url"),
            flags=flags,
            raw={"earthquake": item},
        )

    async def replay(self, kind: str, code: str | None = None, source_id: str | None = None) -> NormalizedEvent:
        if kind != "earthquake" or not source_id:
            raise ValueError("earthquake replay needs a study id")
        ev = self.event(await self.detail(source_id, priority=True))
        if ev is None:
            raise NoRecommendation("PVMBG has not published a recommendation for this study yet")
        return ev
