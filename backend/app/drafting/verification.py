"""Verification panel (F2): what the operator checks before submitting a draft.

Live camera frames and seismograph (helicorder) images of the draft's volcano,
PVMBG press releases (often hoax clarifications) and the MAGMA report links.
Three cached MAGMA calls; each section fails on its own, so one MAGMA error
never hides the other two. Image URLs are MAGMA's public URLs.
"""

import asyncio
from datetime import datetime, timedelta

from app.magma.cache import TTL_IMAGES, TTL_PRESS
from app.magma.client import MagmaClient
from app.magma.errors import MagmaError
from app.models import Draft
from app.timeutil import Clock, as_utc, utcnow

PAGE_SIZE = 20
PRESS_LIMIT = 5
STALE_FRAME = timedelta(hours=1)  # MAGMA: an old captured_at means the camera has a problem


def _parse_time(value: str | None) -> datetime | None:
    try:
        return datetime.fromisoformat((value or "").replace("Z", "+00:00"))
    except ValueError:
        return None


def _error(exc: MagmaError) -> str:
    return f"{type(exc).__name__}: {getattr(exc, 'reason', None) or exc}"


class VerificationService:
    def __init__(self, magma: MagmaClient, clock: Clock = utcnow):
        self.magma = magma
        self._clock = clock

    async def _section(self, path: str, params: dict, ttl: int, parse) -> dict:
        try:
            resp = await self.magma.get(path, params, ttl=ttl, priority=True)
        except MagmaError as exc:
            return {"items": [], "error": _error(exc), "stale": False, "fetched_at": None}
        return {"items": parse(resp.data), "error": None, "stale": resp.stale, "fetched_at": as_utc(resp.fetched_at)}

    def _cameras(self, code: str):
        now = self._clock()

        def parse(body: dict) -> list[dict]:
            out = []
            for c in ((body.get("data") or {}).get("data") or []):
                if c.get("volcano_code") != code:
                    continue
                captured = _parse_time(c.get("captured_at"))
                urls = c.get("urls") or []
                out.append({"id": c.get("id"), "station": c.get("station"), "sensor": c.get("sensor"),
                            "captured_at": c.get("captured_at"), "image_url": urls[-1] if urls else None,
                            "stale": captured is None or now - captured > STALE_FRAME})
            return out

        return parse

    @staticmethod
    def _seismographs(code: str):
        def parse(body: dict) -> list[dict]:
            return [{"scnl": h.get("scnl"), "station": h.get("station"), "channel": h.get("channel"),
                     "image_url": (h.get("preview") or {}).get("url")}
                    for h in ((body.get("data") or {}).get("data") or []) if h.get("volcano_code") == code]

        return parse

    @staticmethod
    def _press(body: dict) -> list[dict]:
        return [{"title": p.get("title"), "date": p.get("date"), "letter_number": p.get("letter_number"),
                 "url": p.get("detail_url")} for p in (body.get("data") or [])]

    async def for_draft(self, draft: Draft) -> dict:
        locked = draft.locked_json
        code = draft.subject_code
        reports = [{"label": locked.get("title"), "url": locked.get("source_url")}]
        reports += [{"label": f"Erupsi {a.get('time_label')}", "url": a.get("source_url")}
                    for a in locked.get("attached_eruptions") or []]
        out = {"draft_id": draft.id, "hazard": draft.hazard, "subject_code": code,
               "subject_name": locked.get("subject_name"), "reports": [r for r in reports if r["url"]]}
        if draft.hazard != "volcano":  # cameras, seismographs and press releases are per volcano
            none = {"items": [], "error": None, "stale": False, "fetched_at": None}
            return {**out, "cameras": none, "seismographs": none, "press_releases": none}
        if not code:
            empty = {"items": [], "error": "Draft has no volcano code", "stale": False, "fetched_at": None}
            return {**out, "cameras": empty, "seismographs": empty, "press_releases": empty}
        cameras, seismographs, press = await asyncio.gather(
            self._section("volcano/visual", {"volcano_code": code, "page": 0, "size": PAGE_SIZE},
                          TTL_IMAGES, self._cameras(code)),
            self._section("volcano/helicorder", {"volcano_code": code, "page": 0, "size": PAGE_SIZE},
                          TTL_IMAGES, self._seismographs(code)),
            self._section("press-release", {"volcode": code, "page": 1, "limit": PRESS_LIMIT},
                          TTL_PRESS, self._press),
        )
        return {**out, "cameras": cameras, "seismographs": seismographs, "press_releases": press}
