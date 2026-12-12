"""Drafts (F3), read-only for now: Phase 5 adds editing and the workflow transitions.

Any logged-in role (see app/main.py).
"""

from fastapi import APIRouter, HTTPException, Query, Request
from sqlmodel import Session, select

from app.drafting.builder import DraftBuilder
from app.models import Draft, DraftEvent
from app.timeutil import as_utc

router = APIRouter(prefix="/api", tags=["drafts"])

STATUS_PATTERN = "^(draft|submitted|returned|approved|sent)$"


def event_ids(db: Session, draft_id: int) -> list[int]:
    q = select(DraftEvent.event_id).where(DraftEvent.draft_id == draft_id).order_by(DraftEvent.event_id)
    return list(db.exec(q).all())


def draft_id_for_event(db: Session, event_id: int) -> int | None:
    return db.exec(select(DraftEvent.draft_id).where(DraftEvent.event_id == event_id)).first()


def draft_summary(d: Draft) -> dict:
    locked = d.locked_json
    return {
        "id": d.id,
        "status": d.status,
        "version": d.version,
        "title": locked.get("title"),
        "hazard": d.hazard,
        "subtype": d.subtype,
        "subject_code": d.subject_code,
        "level_label": locked.get("level_label"),
        "simulated": d.simulated,
        "attached_eruptions": len(locked.get("attached_eruptions") or []),
        "created_at": as_utc(d.created_at),
        "updated_at": as_utc(d.updated_at),
    }


@router.get("/drafts")
def list_drafts(
    request: Request,
    status: str | None = Query(None, pattern=STATUS_PATTERN),
    simulated: bool | None = None,
    limit: int = Query(50, ge=1, le=200),
) -> list[dict]:
    q = select(Draft).order_by(Draft.updated_at.desc(), Draft.id.desc()).limit(limit)
    if status:
        q = q.where(Draft.status == status)
    if simulated is not None:
        q = q.where(Draft.simulated == simulated)
    with Session(request.app.state.engine) as db:
        return [draft_summary(d) for d in db.exec(q).all()]


@router.get("/drafts/{draft_id}")
def get_draft(request: Request, draft_id: int) -> dict:
    with Session(request.app.state.engine) as db:
        d = db.get(Draft, draft_id)
        if d is None:
            raise HTTPException(404, "Draft not found")
        return {
            **draft_summary(d),
            "event_id": d.event_id,
            "event_ids": event_ids(db, d.id),
            "locked": d.locked_json,
            "editable": d.editable_json,
            "body": DraftBuilder.render_body(d.locked_json, d.editable_json),
        }
