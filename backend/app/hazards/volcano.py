"""Volcano adapter: level changes and eruption notices (VEN) → NormalizedEvent.

Rules (C3): the level label and the recommendation are MAGMA's own text. The
label comes from ``volcano/list/status-date`` (``latest[].status``), never
from the integer; the recommendation only has markup removed.
"""

import logging
from datetime import date, datetime, timedelta
from typing import Any

from app.hazards.base import NormalizedEvent, Point
from app.hazards.text import to_plain_text
from app.magma.cache import TTL_DETAIL, TTL_REFERENCE, TTL_VAR
from app.magma.client import MagmaClient, MagmaResponse
from app.magma.errors import MagmaError, MagmaNotFound
from app.timeutil import (
    LABEL_TZ,
    Clock,
    format_date_id,
    format_local,
    local_midnight_utc,
    utcnow,
)

log = logging.getLogger("app.hazards.volcano")

MAGMA_LEVELS_PAGE = "https://magma.esdm.go.id/v1/gunung-api/tingkat-aktivitas"


def level_dedupe_key(code: str, level: int, since: str) -> str:
    return f"volcano-level:{code}:{level}:{since}"


def ven_dedupe_key(ven_id: str) -> str:
    return f"ven:{ven_id}"


class VolcanoAdapter:
    hazard = "volcano"

    def __init__(self, magma: MagmaClient, clock: Clock = utcnow):
        self.magma = magma
        self._clock = clock

    # --- MAGMA reads -----------------------------------------------------

    async def volcano_list(self, *, fresh: bool = False, priority: bool = False) -> MagmaResponse:
        """Bare array of every volcano with ``ga_status`` and ``since``."""
        return await self.magma.get("volcano/list", ttl=TTL_REFERENCE, fresh=fresh, priority=priority)

    async def find_volcano(self, code: str, *, priority: bool = False) -> dict:
        resp = await self.volcano_list(priority=priority)
        for row in resp.data:
            if row.get("ga_code") == code:
                return row
        raise MagmaNotFound(f"volcano {code}")

    async def level_labels(self, *, priority: bool = False) -> dict[int, str]:
        """{1: "Level I (Normal)", ...} as MAGMA writes them."""
        resp = await self.magma.get("volcano/list/status-date", ttl=TTL_REFERENCE, priority=priority)
        return {int(e["level"]): e["status"] for e in resp.data.get("latest", []) if e.get("status")}

    async def latest_var(self, code: str, *, fresh: bool = False, priority: bool = False) -> dict | None:
        """Newest volcano activity report (VAR) for a volcano."""
        resp = await self.magma.get(f"volcano/var/{code}", ttl=TTL_VAR, fresh=fresh, priority=priority)
        items = resp.data.get("data") or []
        return items[0] if items else None

    async def var_on(self, code: str, day: str, *, priority: bool = False) -> dict | None:
        """Newest VAR published on a given day (``var/filter`` uses flat pagination).

        MAGMA rejects filter dates that are not strictly before today (HTTP 422,
        "Date must be before today"), so for today or later this returns None and
        the caller falls back to the newest VAR.
        """
        if day >= self._clock().date().isoformat():
            return None
        resp = await self.magma.get(
            "volcano/var/filter",
            {"code": code, "start_date": day, "end_date": day},
            ttl=TTL_DETAIL,
            priority=priority,
        )
        items = resp.data.get("data") or []
        return items[0] if items else None

    async def ven(self, ven_id: str, *, priority: bool = False) -> dict:
        resp = await self.magma.get(f"volcano/ven/{ven_id}", ttl=TTL_DETAIL, priority=priority)
        data = resp.data.get("data") if isinstance(resp.data, dict) else None
        if not data:
            raise MagmaNotFound(f"ven {ven_id}")
        return data

    async def recent_vens(self, code: str, *, days: int, max_pages: int = 3, ttl: int | None = None,
                          priority: bool = False) -> list[dict]:
        """VENs for a volcano from ``days`` UTC days ago up to now.

        MAGMA rejects ``start_date``/``end_date`` that are not strictly before
        today (HTTP 422, "Date must be before today"), so ``end_date`` is left
        out: without it the results run up to the latest VEN, today's included.
        """
        days = max(days, 1)
        start = self._clock().date() - timedelta(days=days)
        params = {"code": code, "start_date": start.isoformat()}
        items: list[dict] = []
        for page in range(1, max_pages + 1):
            resp = await self.magma.get("volcano/ven/filter", {**params, "page": page},
                                        ttl=ttl, priority=priority)
            items.extend(resp.data.get("data") or [])
            last_page = (resp.data.get("meta") or {}).get("last_page") or 1
            if page >= last_page:
                break
        return items

    # --- events ----------------------------------------------------------

    async def level_change_event(
        self,
        row: dict,
        *,
        previous: dict | None = None,
        var: dict | None = None,
        fetch_var: bool = True,
        priority: bool = False,
    ) -> NormalizedEvent:
        """Event for a volcano whose level (or level date) changed.

        ``row`` is the volcano's ``volcano/list`` item; ``previous`` the baseline
        it changed from. The newest VAR supplies the recommendation; if MAGMA
        can't be reached for it, the event is still created and flagged.
        """
        code, name = row["ga_code"], row["ga_nama_gapi"]
        level = int(row["ga_status"])
        since = (row.get("since") or {}).get("date") or ""
        tz_name = (row.get("since") or {}).get("timezone") or "Asia/Jakarta"
        flags: dict[str, Any] = {"level": level}

        if previous:
            prev_level = previous.get("level")
            flags["previous_level"] = prev_level
            if isinstance(prev_level, int):
                flags["direction"] = "up" if level > prev_level else "down" if level < prev_level else "same"

        try:
            labels = await self.level_labels(priority=priority)
        except MagmaError:
            labels = {}
        label = labels.get(level)
        if label is None:
            flags["level_label_missing"] = True

        if var is None and fetch_var:
            try:
                var = await self.latest_var(code, fresh=True, priority=priority)
            except MagmaError as exc:
                log.warning("VAR for %s unavailable (%s); event flagged var_missing", code, exc)
        report = (var or {}).get("laporan_terakhir") or {}
        if not var:
            flags["var_missing"] = True
        else:
            flags["var_noticenumber"] = report.get("noticenumber")
            flags["var_date"] = report.get("tanggal")
            if since and report.get("tanggal") and report["tanggal"] < since:
                flags["var_outdated"] = True

        since_date = date.fromisoformat(since) if since else self._clock().date()
        return NormalizedEvent(
            dedupe_key=level_dedupe_key(code, level, since),
            hazard="volcano",
            kind="early_warning",
            subtype="level_change",
            subject_code=code,
            subject_name=name,
            source_id=f"{code}:{level}:{since}",
            title=f"G. {name}: {label}" if label else f"G. {name}: perubahan tingkat aktivitas",
            occurred_at_utc=local_midnight_utc(since_date, tz_name),
            local_time_label=f"Berlaku sejak {format_date_id(since_date)}",
            level_label=label,
            recommendation=to_plain_text(report.get("rekomendasi")),
            description=to_plain_text(((var or {}).get("share") or {}).get("description")),
            location=_point(row.get("ga_lat_gapi"), row.get("ga_lon_gapi")),
            source_url=((var or {}).get("share") or {}).get("url") or MAGMA_LEVELS_PAGE,
            flags=flags,
            raw={"volcano": row, "var": var},
        )

    def eruption_event(self, item: dict) -> NormalizedEvent:
        """Event for one VEN item (same shape from ``ven/filter`` and ``ven/:id``)."""
        ven_id = item["id"]
        name = item.get("nama_gunung_api") or item.get("code_ga")
        occurred = datetime.fromisoformat(item["iso_datetime"].replace("Z", "+00:00"))
        local_label = _ven_local_label(item)
        desc = item.get("deskripsi") or {}
        description = "\n".join(
            t for t in (to_plain_text(desc.get("visual")), to_plain_text(desc.get("instrumental"))) if t
        ) or None
        return NormalizedEvent(
            dedupe_key=ven_dedupe_key(ven_id),
            hazard="volcano",
            kind="early_warning",
            subtype="eruption",
            subject_code=item.get("code_ga"),
            subject_name=name,
            source_id=ven_id,
            title=f"Erupsi G. {name}, {local_label}",
            occurred_at_utc=occurred,
            local_time_label=local_label,
            level_label=item.get("tingkat_aktivitas"),
            recommendation=to_plain_text(item.get("rekomendasi")),
            description=description,
            location=_point(item.get("latitude"), item.get("longitude")),
            source_url=(item.get("share") or {}).get("url"),
            flags={"photo": item.get("foto"), "reporter": item.get("pelapor")},
            raw={"ven": item},
        )

    # --- simulation ------------------------------------------------------

    async def replay(self, kind: str, code: str, source_id: str | None = None) -> NormalizedEvent:
        """Rebuild a past event. Operator-initiated, so calls are ``priority``."""
        if kind == "level_change":
            row = await self.find_volcano(code, priority=True)
            since = (row.get("since") or {}).get("date")
            var = await self.var_on(code, since, priority=True) if since else None
            if var is None:
                var = await self.latest_var(code, priority=True)
            return await self.level_change_event(row, var=var, fetch_var=False, priority=True)
        if kind == "eruption":
            if not source_id:
                raise ValueError("eruption replay needs a VEN id")
            item = await self.ven(source_id, priority=True)
            if item.get("code_ga") and item["code_ga"] != code:
                raise MagmaNotFound(f"ven {source_id} is not for {code}")
            return self.eruption_event(item)
        raise ValueError(f"unknown kind {kind!r}")


def _point(lat, lng) -> Point | None:
    try:
        return Point(lat=float(lat), lng=float(lng))
    except (TypeError, ValueError):
        return None


def _ven_local_label(item: dict) -> str:
    """"14 Jul 2026 20:15 WIB" from MAGMA's own local_date/local_time/time_zone."""
    tz_label = item.get("time_zone") or ""
    try:
        d = date.fromisoformat(item["local_date"])
        return f"{format_date_id(d)} {item.get('local_time', '')} {tz_label}".strip()
    except (KeyError, TypeError, ValueError):
        occurred = datetime.fromisoformat(item["iso_datetime"].replace("Z", "+00:00"))
        return format_local(occurred, LABEL_TZ.get(tz_label, "Asia/Jakarta"))
