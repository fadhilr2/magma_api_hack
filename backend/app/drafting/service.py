"""Turns each stored event into a draft (docs/backend_architecture.md §5, §8, §9).

- A level change always opens a new draft.
- An eruption notice (VEN) attaches to the volcano's newest unsent draft (same
  ``simulated`` flag) while that draft is still being edited (``draft`` or
  ``returned``), so a burst of VENs doesn't flood the inbox.
- If that draft is already ``submitted`` or ``approved``, the VEN opens a new
  draft instead: what the coordinator is reviewing never changes underneath
  them. The older drafts get a "Data baru tersedia" note, as they do when a new
  level change arrives.
- Simulated and real events never share a draft. Every step is logged.
- A new draft gets a section per active village (zones as saved, no MAGMA
  call), all of them selected, and the area's Pusdalops contact.
"""

import logging

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.drafting.builder import DraftBuilder, default_editable
from app.localise import service as localise
from app.localise.area import get_area, issuer_name
from app.models import Draft, DraftEvent, Event
from app.timeutil import Clock, utcnow
from app.workflow.log import add_log

log = logging.getLogger("app.drafting")

CLOSED_STATUSES = ("sent",)
EDITABLE_STATUSES = ("draft", "returned")


def new_data_note(draft_id: int) -> str:
    return f"Data baru tersedia: draf #{draft_id}"


class DraftService:
    def __init__(self, engine: Engine, builder: DraftBuilder, clock: Clock = utcnow):
        self.engine = engine
        self.builder = builder
        self._clock = clock

    def on_event(self, event: Event) -> Draft:
        """Open a draft for the event, or attach it to the volcano's draft being edited."""
        with Session(self.engine) as db:
            now = self._clock()
            unsent = self._unsent_drafts(db, event)
            newest = unsent[0] if unsent else None
            if event.subtype == "eruption" and newest is not None and newest.status in EDITABLE_STATUSES:
                newest.locked_json = self.builder.attach(newest.locked_json, event)
                newest.version += 1
                newest.updated_at = now
                db.add(newest)
                db.add(DraftEvent(draft_id=newest.id, event_id=event.id))
                add_log(db, newest, "attached", now, from_status=newest.status,
                        note=f"Laporan erupsi {event.source_id}")
                db.commit()
                db.refresh(newest)
                log.info("Eruption notice attached to draft %s (version %s)", newest.id, newest.version)
                return newest

            villages = localise.snapshot(db)
            area = get_area(db)
            draft = Draft(
                event_id=event.id,
                subject_code=event.subject_code,
                hazard=event.hazard,
                subtype=event.subtype,
                simulated=event.simulated,
                locked_json=self.builder.build_locked(event, villages, issuer_name(area),
                                                      area.eq_radius_km if area else None),
                editable_json=default_editable(area.pusdalops_contact if area else "",
                                               [v["id"] for v in villages]),
                created_at=now,
                updated_at=now,
            )
            db.add(draft)
            db.flush()
            db.add(DraftEvent(draft_id=draft.id, event_id=event.id))
            add_log(db, draft, "created", now, note=f"Dari event {event.id}")
            for older in unsent:
                older.new_data_note = new_data_note(draft.id)
                older.updated_at = now
                db.add(older)
                add_log(db, older, "new_data", now, from_status=older.status, note=older.new_data_note)
            db.commit()
            db.refresh(draft)
            return draft

    @staticmethod
    def _unsent_drafts(db: Session, event: Event) -> list[Draft]:
        """The volcano's unsent drafts with the same simulated flag, newest first."""
        if not event.subject_code:
            return []
        q = (
            select(Draft)
            .where(Draft.hazard == event.hazard,
                   Draft.subject_code == event.subject_code,
                   Draft.simulated == event.simulated,
                   Draft.status.not_in(CLOSED_STATUSES))
            .order_by(Draft.created_at.desc(), Draft.id.desc())
        )
        return list(db.exec(q).all())
