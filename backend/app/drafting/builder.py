"""Builds a draft's locked and editable parts from an event, and renders its message.

Everything comes from the stored event (no MAGMA call). PVMBG's text, i.e. the
level label, recommendation and description, is copied as the adapter stored it,
never reworded (C3). Attribution, issue time, next update and disclaimer are
always present (C4); SIMULASI is added whenever the event is simulated.
"""

import re
from datetime import timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, StrictUndefined

from app.config import Settings
from app.drafting import reference as ref
from app.models import Event
from app.timeutil import LABEL_TZ, Clock, format_local, utcnow

SOURCE = "MAGMA Indonesia, PVMBG"
DISCLAIMER = (
    "Pesan ini diteruskan oleh BPBD dari data MAGMA Indonesia (PVMBG) "
    "dan bukan kanal peringatan resmi PVMBG."
)
# MAGMA's report cadence (description.md §5): 24 h at Level I-II, 6 h at Level III-IV.
NEXT_UPDATE = {1: timedelta(hours=24), 2: timedelta(hours=24), 3: timedelta(hours=6), 4: timedelta(hours=6)}

TEMPLATES = {
    ("volcano", "level_change"): "volcano_level_change.txt.j2",
    ("volcano", "eruption"): "volcano_eruption.txt.j2",
}

_env = Environment(
    loader=FileSystemLoader(Path(__file__).resolve().parent / "templates"),
    autoescape=False,  # plain text; HTML outputs (Phase 8) use their own autoescaped environment
    trim_blocks=True,
    lstrip_blocks=True,
    keep_trailing_newline=False,
    undefined=StrictUndefined,
)


def default_editable(pusdalops_contact: str = "", village_ids: list[int] | None = None) -> dict:
    """Operator part of a new draft: the area's contact and every village selected."""
    return {"pusdalops_contact": pusdalops_contact, "notes": "", "village_notes": {},
            "selected_village_ids": list(village_ids or [])}


KRB_LABEL = {1: "KRB I", 2: "KRB II", 3: "KRB III"}
_VOLCANO_PREFIX = re.compile(r"^(G\.|GUNUNG)\s*", re.IGNORECASE)


def _volcano_key(name: str | None) -> str:
    return " ".join(_VOLCANO_PREFIX.sub("", (name or "").strip()).upper().split())


def same_volcano(zone_name: str | None, subject_name: str | None) -> bool:
    """my-location's ``namobj`` ("MERAPI") against the draft's volcano ("Merapi")."""
    a, b = _volcano_key(zone_name), _volcano_key(subject_name)
    return bool(a and b) and (a == b or a in b.split() or b in a.split())


def village_section(village: dict, subject_name: str | None, level: int | None) -> dict:
    """One village's part of a draft: the zones that apply and the response for its KRB zone.

    The KRB counts only when it is this draft's volcano. ``volcano_advisory`` is
    modelled, not a KRB zone: it is carried with its own label and never gets a level.
    """
    zones = village.get("zones")
    out = {k: village.get(k) for k in ("id", "name", "kecamatan", "contact_label")}
    out.update(zones_available=zones is not None, krb=None, krb_label=None, other_krb=None,
               response=None, volcano_advisory=None, ground_movement=None, earthquake=None, tsunami=None)
    if zones is None:
        return out
    krb = zones.get("krb")
    if krb and same_volcano(krb.get("volcano_name"), subject_name):
        out.update(krb=krb, krb_label=KRB_LABEL.get(krb["level"]), response=ref.response_for(level, krb["level"]))
    elif krb:
        out["other_krb"] = {**krb, "label": KRB_LABEL.get(krb["level"])}
    for k in ("volcano_advisory", "ground_movement", "earthquake", "tsunami"):
        out[k] = zones.get(k)
    return out


def glossary_for_locked(locked: dict) -> list[dict]:
    texts = [locked.get("recommendation"), locked.get("description"),
             *(a.get("recommendation") for a in locked.get("attached_eruptions") or []),
             *(v.get("krb_label") for v in locked.get("villages") or [])]
    return ref.glossary_for(texts, locked.get("level"))


class DraftBuilder:
    def __init__(self, settings: Settings, clock: Clock = utcnow):
        self.settings = settings
        self._clock = clock

    # --- helpers -----------------------------------------------------------

    def tz_for(self, event: Event) -> str:
        """The volcano's own time zone: from volcano/list, or the VEN's WIB/WITA/WIT label."""
        raw = event.raw_json or {}
        tz = ((raw.get("volcano") or {}).get("since") or {}).get("timezone")
        if not tz:
            tz = LABEL_TZ.get((raw.get("ven") or {}).get("time_zone") or "")
        try:
            ZoneInfo(tz or "")
            return tz
        except (ValueError, KeyError, OSError):
            return self.settings.tz_display

    @staticmethod
    def level_of(payload: dict) -> int | None:
        level = (payload.get("flags") or {}).get("level")
        if isinstance(level, int) and level in ref.LEVELS:
            return level
        return ref.level_from_label(payload.get("level_label"))

    @staticmethod
    def notes_for(payload: dict) -> list[str]:
        flags = payload.get("flags") or {}
        notes = []
        if flags.get("var_outdated"):
            notes.append(f"Rekomendasi dari laporan {flags.get('var_noticenumber')} ({flags.get('var_date')}); "
                         "laporan baru belum terbit.")
        if flags.get("var_missing"):
            notes.append("Laporan aktivitas (VAR) terbaru belum dapat diambil dari MAGMA; "
                         "periksa rekomendasi di tautan MAGMA.")
        if flags.get("level_label_missing"):
            notes.append("Label tingkat aktivitas belum dapat diambil dari MAGMA.")
        return notes

    # --- build ---------------------------------------------------------------

    def build_locked(self, event: Event, villages: list[dict] | None = None, issuer: str = "BPBD") -> dict:
        """Locked part from the event; ``villages`` is the village snapshot (localise.snapshot),
        ``issuer`` who the messages come from (localise.area.issuer_name)."""
        p = event.payload
        flags = p.get("flags") or {}
        tz = self.tz_for(event)
        level = self.level_of(p)
        issued = self._clock()
        next_at = issued + NEXT_UPDATE[level] if level else None

        if p["subtype"] == "level_change":
            rec_source = {"report": "VAR", "noticenumber": flags.get("var_noticenumber"),
                          "date": flags.get("var_date")}
        else:
            rec_source = {"report": "VEN", "id": p.get("source_id")}

        locked = {
            "hazard": p["hazard"],
            "kind": p["kind"],
            "subtype": p["subtype"],
            "title": p["title"],
            "subject_code": p.get("subject_code"),
            "subject_name": p.get("subject_name"),
            "level": level,
            "level_label": p.get("level_label"),
            "recommendation": p.get("recommendation"),
            "recommendation_source": rec_source,
            "description": p.get("description"),
            "event_time_label": p.get("local_time_label"),
            "occurred_at_utc": p.get("occurred_at_utc"),
            "source": SOURCE,
            "source_url": p.get("source_url"),
            "timezone": tz,
            "issued_at": issued.isoformat(),
            "issued_label": format_local(issued, tz),
            "updated_at": None,
            "updated_label": None,
            "next_update_at": next_at.isoformat() if next_at else None,
            "next_update_label": format_local(next_at, tz) if next_at else None,
            "disclaimer": DISCLAIMER,
            "simulated": bool(event.simulated),
            "notes": self.notes_for(p),
            "attached_eruptions": [],
            "level_tasks": ref.tasks(level),
            "response_by_zone": ref.responses(level),
            "issuer": issuer,
            "villages": [village_section(v, p.get("subject_name"), level) for v in villages or []],
            "press_releases": [],  # Phase 8
        }
        locked["glossary"] = glossary_for_locked(locked)
        return locked

    def attach(self, locked: dict, event: Event) -> dict:
        """Record a further VEN on an open draft; returns the new locked part."""
        p = event.payload
        now = self._clock()
        tz = locked.get("timezone") or self.settings.tz_display
        entry = {
            "event_id": event.id,
            "ven_id": p.get("source_id"),
            "time_label": p.get("local_time_label"),
            "level_label": p.get("level_label"),
            "recommendation": p.get("recommendation"),
            "source_url": p.get("source_url"),
        }
        out = dict(locked)
        out["attached_eruptions"] = [*locked.get("attached_eruptions", []), entry]
        out["updated_at"] = now.isoformat()
        out["updated_label"] = format_local(now, tz)
        out["glossary"] = glossary_for_locked(out)
        level = self.level_of(p) or locked.get("level")
        if level in NEXT_UPDATE:
            next_at = now + NEXT_UPDATE[level]
            out["next_update_at"] = next_at.isoformat()
            out["next_update_label"] = format_local(next_at, tz)
        return out

    # --- render --------------------------------------------------------------

    @staticmethod
    def render_body(locked: dict, editable: dict) -> str:
        name = TEMPLATES.get((locked["hazard"], locked["subtype"]))
        if name is None:
            raise ValueError(f"no template for {locked['hazard']}/{locked['subtype']}")
        text = _env.get_template(name).render(locked=locked, editable=editable)
        # Collapse runs of blank lines left by optional sections.
        lines, blank = [], False
        for line in text.splitlines():
            if not line.strip():
                if not blank:
                    lines.append("")
                blank = True
            else:
                lines.append(line.rstrip())
                blank = False
        return "\n".join(lines).strip() + "\n"

