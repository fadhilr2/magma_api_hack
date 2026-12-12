"""Per-village links and receipts (F6; docs/backend_architecture.md §10).

On ``send`` every selected village gets one row with a random code (its link
``/r/<code>``) and the message it will see, frozen at approval. Opening the
link records ``opened_at``; "Diterima" records ``confirmed_at``. Both are set
once: later opens and confirms change nothing.
"""

import secrets
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.engine import Engine
from sqlmodel import Session, select

from app.drafting.builder import DraftBuilder, glossary_for_locked
from app.models import Dissemination, Draft
from app.timeutil import Clock, as_utc, utcnow

CODE_BYTES = 8  # secrets.token_urlsafe(8): about 64 bits, 11 characters


def village_bodies(locked: dict, editable: dict) -> dict[str, str]:
    """The message each selected village sees: the shared text plus its own section only."""
    out = {}
    for vid in editable.get("selected_village_ids") or []:
        own = {**locked, "villages": [v for v in locked.get("villages") or [] if v["id"] == vid]}
        own["glossary"] = glossary_for_locked(own)  # explain only this village's KRB zone
        out[str(vid)] = DraftBuilder.render_body(own, {**editable, "selected_village_ids": [vid]})
    return out


def _new_code(db: Session) -> str:
    while True:  # a collision is astronomically unlikely, but never reuse a code
        code = secrets.token_urlsafe(CODE_BYTES)
        if db.exec(select(Dissemination.id).where(Dissemination.code == code)).first() is None:
            return code


def create_for_send(db: Session, draft: Draft, now: datetime) -> list[Dissemination]:
    """One row per selected village, in the caller's transaction (the send itself)."""
    frozen = (draft.outputs_json or {}).get("village_bodies")
    if frozen is None:  # approved before Phase 7; an approved draft can't change, so render it now
        frozen = village_bodies(draft.locked_json, draft.editable_json)
    names = {v["id"]: v["name"] for v in draft.locked_json.get("villages") or []}
    rows = []
    for vid in draft.editable_json.get("selected_village_ids") or []:
        body = frozen.get(str(vid))
        if body is None or vid not in names:
            continue
        row = Dissemination(draft_id=draft.id, village_id=vid, village_name=names[vid], code=_new_code(db),
                            body=body, sent_at=now)
        db.add(row)
        db.flush()  # the code's uniqueness is checked against rows added in this loop too
        rows.append(row)
    return rows


def summarise(rows: list[Dissemination]) -> dict:
    return {"total": len(rows), "opened": sum(r.opened_at is not None for r in rows),
            "confirmed": sum(r.confirmed_at is not None for r in rows)}


def receipt_summary(db: Session, draft_id: int) -> dict:
    return summarise(db.exec(select(Dissemination).where(Dissemination.draft_id == draft_id)).all())


@dataclass
class Confirmation:
    row: Dissemination
    already: bool  # confirmed before this request


class ReceiptService:
    def __init__(self, engine: Engine, public_base_url: str, clock: Clock = utcnow):
        self.engine = engine
        self.base_url = public_base_url.rstrip("/")
        self._clock = clock

    def link(self, code: str) -> str:
        return f"{self.base_url}/r/{code}"

    def find(self, code: str) -> Dissemination | None:
        with Session(self.engine) as db:
            return db.exec(select(Dissemination).where(Dissemination.code == code)).first()

    def open(self, code: str) -> Dissemination | None:
        """The row for a link, recording the first open."""
        with Session(self.engine) as db:
            row = db.exec(select(Dissemination).where(Dissemination.code == code)).first()
            if row is not None and row.opened_at is None:
                row.opened_at = self._clock()
                db.add(row)
                db.commit()
                db.refresh(row)
            return row

    def confirm(self, code: str, note: str | None) -> Confirmation | None:
        """Record "Diterima" once. A repeat changes nothing (time and note are kept)."""
        with Session(self.engine) as db:
            row = db.exec(select(Dissemination).where(Dissemination.code == code)).first()
            if row is None:
                return None
            if row.confirmed_at is not None:
                return Confirmation(row, already=True)
            now = self._clock()
            row.confirmed_at = now
            row.opened_at = row.opened_at or now
            row.confirmer_note = (note or "").strip() or None
            db.add(row)
            db.commit()
            db.refresh(row)
            return Confirmation(row, already=False)

    def receipts(self, db: Session, draft: Draft) -> dict:
        """Per-village status of a sent draft; unconfirmed villages first."""
        rows = db.exec(select(Dissemination).where(Dissemination.draft_id == draft.id)).all()
        now = self._clock()
        villages = []
        for r in sorted(rows, key=lambda r: (r.confirmed_at is not None, r.sent_at, r.village_name)):
            sent = as_utc(r.sent_at)
            villages.append({
                "village_id": r.village_id,
                "name": r.village_name,
                "link": self.link(r.code),
                "sent_at": sent,
                "opened_at": as_utc(r.opened_at),
                "confirmed_at": as_utc(r.confirmed_at),
                "confirmer_note": r.confirmer_note,
                "minutes_since_sent": int((now - sent).total_seconds() // 60),
            })
        return {
            "draft_id": draft.id,
            "status": draft.status,
            "sent_at": as_utc(draft.sent_at),
            **summarise(rows),
            "villages": villages,
        }
