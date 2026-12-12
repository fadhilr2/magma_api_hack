"""Turns each stored event into a draft (docs/backend_architecture.md §5, §8).

- A level change always opens a new draft.
- An eruption notice (VEN) for a volcano that already has an open draft
  (status not ``sent``) with the same ``simulated`` flag is attached to it,
  so a burst of VENs doesn't flood the inbox. Otherwise it opens a new draft.
- Simulated and real events never share a draft.
"""

import logging

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.drafting.builder import DraftBuilder, default_editable
from app.models import Draft, DraftEvent, Event
from app.timeutil import Clock, utcnow

log = logging.getLogger("app.drafting")

CLOSED_STATUSES = ("sent",)


class DraftService:
    def __init__(self, engine: Engine, builder: DraftBuilder, clock: Clock = utcnow):
        self.engine = engine
        self.builder = builder
        self._clock = clock

    def on_event(self, event: Event) -> Draft:
        """Open a draft for the event, or attach it to the volcano's open draft."""
        with Session(self.engine) as db:
            open_draft = self._open_draft_for(db, event) if event.subtype == "eruption" else None
            now = self._clock()
            if open_draft is not None:
                open_draft.locked_json = self.builder.attach(open_draft.locked_json, event)
                open_draft.version += 1
                open_draft.updated_at = now
                draft = open_draft
                log.info("Eruption notice attached to draft %s (version %s)", draft.id, draft.version)
            else:
                draft = Draft(
                    event_id=event.id,
                    subject_code=event.subject_code,
                    hazard=event.hazard,
                    subtype=event.subtype,
                    simulated=event.simulated,
                    locked_json=self.builder.build_locked(event),
                    editable_json=default_editable(),
                    created_at=now,
                    updated_at=now,
                )
            db.add(draft)
            db.flush()
            db.add(DraftEvent(draft_id=draft.id, event_id=event.id))
            db.commit()
            db.refresh(draft)
            return draft

    @staticmethod
    def _open_draft_for(db: Session, event: Event) -> Draft | None:
        if not event.subject_code:
            return None
        q = (
            select(Draft)
            .where(Draft.hazard == event.hazard,
                   Draft.subject_code == event.subject_code,
                   Draft.simulated == event.simulated,
                   Draft.status.not_in(CLOSED_STATUSES))
            .order_by(Draft.created_at.desc(), Draft.id.desc())
        )
        return db.exec(q).first()
