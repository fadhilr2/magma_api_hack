"""Ground-movement (landslide) adapter: PVMBG response reports → NormalizedEvent.

- List: ``ground-movement/filter?province_id&city_id&start_date`` (items carry
  300-character excerpts, and ``rekomendasi`` is null there even when the report
  has one).
- Full text: ``ground-movement/:id``; its ``rekomendasi`` is a list of HTML
  paragraphs. Empty or null means PVMBG is still evaluating: no event yet
  (docs/backend_architecture.md §2.5).

The recommendation is MAGMA's own text with the markup removed (C3).
"""

import re
from datetime import date, datetime, timedelta

from app.hazards.base import NoRecommendation, NormalizedEvent, Point
from app.hazards.text import to_plain_text
from app.magma.cache import TTL_DETAIL
from app.magma.client import MagmaClient
from app.magma.errors import MagmaNotFound
from app.timeutil import Clock, format_date_id, utcnow

_SPACES = re.compile(r"\s+")


def gm_dedupe_key(report_id: str) -> str:
    return f"gm:{report_id}"


def recommendation_of(detail: dict) -> str | None:
    """Plain-text recommendation of a ``ground-movement/:id`` body; None while PVMBG evaluates."""
    rec = detail.get("rekomendasi")
    if isinstance(rec, list):
        rec = "\n".join(p for p in rec if isinstance(p, str))
    text = to_plain_text(rec) if isinstance(rec, str) else None
    return text or None


def _clean_title(value: str | None) -> str:
    return _SPACES.sub(" ", value or "").strip() or "Laporan gerakan tanah"


def _local_label(report: dict) -> str:
    """"25 Nov 2026 12:21 WIB" from local_date and local_time ("12-21-00")."""
    tz = report.get("time_zone") or ""
    try:
        d = date.fromisoformat(report["local_date"])
        hh, mm = (report.get("local_time") or "").split("-")[:2]
        return f"{format_date_id(d)} {hh}:{mm} {tz}".strip()
    except (KeyError, TypeError, ValueError):
        pass
    try:
        dt = datetime.fromisoformat(report["iso_datetime"])
        return f"{format_date_id(dt.date())} {dt:%H:%M} {tz}".strip()
    except (KeyError, TypeError, ValueError):
        return report.get("local_datetime") or ""


def _point(lat, lng) -> Point | None:
    try:
        return Point(lat=float(lat), lng=float(lng))
    except (TypeError, ValueError):
        return None


def place_of(summary: dict | None) -> str | None:
    """"Kel. Margamukti, Kec. Talaga, Kabupaten Majalengka, Jawa Barat" from a list item."""
    s = summary or {}
    parts = [
        f"Desa/Kel. {s['kelurahan'].title()}" if s.get("kelurahan") else None,
        f"Kec. {s['kecamatan'].title()}" if s.get("kecamatan") else None,
        s["kabupaten_kota"].title() if s.get("kabupaten_kota") else None,
        s["provinsi"].title() if s.get("provinsi") else None,
    ]
    return ", ".join(p for p in parts if p) or None


class GroundMovementAdapter:
    hazard = "ground_movement"

    def __init__(self, magma: MagmaClient, clock: Clock = utcnow):
        self.magma = magma
        self._clock = clock

    async def recent(self, *, days: int, province_id: str | None = None, city_id: str | None = None,
                     max_pages: int = 2, ttl: int | None = None, fresh: bool = False,
                     priority: bool = False) -> list[dict]:
        """Reports from ``days`` UTC days ago up to now, newest first (no ``end_date``: MAGMA
        rejects dates that are not before today)."""
        start = self._clock().date() - timedelta(days=max(days, 1))
        params = {"start_date": start.isoformat(), "province_id": province_id, "city_id": city_id}
        items: list[dict] = []
        for page in range(1, max_pages + 1):
            resp = await self.magma.get("ground-movement/filter", {**params, "page": page},
                                        ttl=ttl, fresh=fresh, priority=priority)
            items.extend(resp.data.get("data") or [])
            if page >= ((resp.data.get("meta") or {}).get("last_page") or 1):
                break
        return items

    async def detail(self, report_id: str, *, fresh: bool = False, priority: bool = False) -> dict:
        resp = await self.magma.get(f"ground-movement/{report_id}", ttl=TTL_DETAIL, fresh=fresh,
                                    priority=priority)
        data = resp.data.get("data") if isinstance(resp.data, dict) else None
        if not data or not isinstance(data.get("laporan"), dict):
            raise MagmaNotFound(f"ground-movement {report_id}")
        return data

    def event(self, detail: dict, summary: dict | None = None) -> NormalizedEvent | None:
        """Event for a report, or None while it has no recommendation.

        ``summary`` is the report's list item, which has the place names and
        coordinates the detail lacks.
        """
        recommendation = recommendation_of(detail)
        if recommendation is None:
            return None
        report = detail["laporan"]
        report_id = report["id"]
        s = summary or {}
        try:
            occurred = datetime.fromisoformat(report["iso_datetime"])
        except (KeyError, TypeError, ValueError):
            occurred = self._clock()
        kerentanan = [to_plain_text(k) if isinstance(k, str) else k
                      for k in report.get("tingkat_kerentanan") or []]
        return NormalizedEvent(
            dedupe_key=gm_dedupe_key(report_id),
            hazard="ground_movement",
            kind="follow_up",
            subtype="landslide",
            source_id=report_id,
            subject_name=place_of(s),
            title=_clean_title(report.get("judul")),
            occurred_at_utc=occurred,
            local_time_label=_local_label(report),
            recommendation=recommendation,
            description=to_plain_text(report.get("deskripsi")),
            location=_point(s.get("latitude"), s.get("longitude")),
            source_url=(detail.get("share") or {}).get("url"),
            flags={"reporter": report.get("pelapor"), "place": place_of(s), "susceptibility": kerentanan,
                   "report_updated": report.get("updated_at"), "time_zone": report.get("time_zone")},
            raw={"ground_movement": detail, "summary": summary},
        )

    async def replay(self, kind: str, code: str | None = None, source_id: str | None = None) -> NormalizedEvent:
        if kind != "landslide" or not source_id:
            raise ValueError("landslide replay needs a report id")
        detail = await self.detail(source_id, priority=True)
        ev = self.event(detail, summary=None)
        if ev is None:
            raise NoRecommendation("PVMBG has not published a recommendation for this report yet")
        return ev
