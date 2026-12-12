"""GET /api/events: detected and simulated events, newest first (the console inbox).

Any logged-in role (see app/main.py).
"""

from fastapi import APIRouter, HTTPException, Query, Request
from sqlmodel import Session, select

from app.models import Event
from app.timeutil import as_utc

router = APIRouter(prefix="/api", tags=["events"])


def event_out(e: Event, include_raw: bool = False) -> dict:
    out = {
        "id": e.id,
        "dedupe_key": e.dedupe_key,
        "hazard": e.hazard,
        "kind": e.kind,
        "subtype": e.subtype,
        "subject_code": e.subject_code,
        "source_id": e.source_id,
        "simulated": e.simulated,
        "detected_at": as_utc(e.detected_at),
        "payload": e.payload,
    }
    if include_raw:
        out["raw"] = e.raw_json
    return out


@router.get("/events")
def list_events(
    request: Request,
    hazard: str | None = Query(None, pattern="^(volcano|ground_movement|earthquake)$"),
    simulated: bool | None = None,
    limit: int = Query(50, ge=1, le=200),
) -> list[dict]:
    q = select(Event).order_by(Event.detected_at.desc(), Event.id.desc()).limit(limit)
    if hazard:
        q = q.where(Event.hazard == hazard)
    if simulated is not None:
        q = q.where(Event.simulated == simulated)
    with Session(request.app.state.engine) as s:
        return [event_out(e) for e in s.exec(q).all()]


@router.get("/events/{event_id}")
def get_event(request: Request, event_id: int) -> dict:
    with Session(request.app.state.engine) as s:
        e = s.get(Event, event_id)
        if e is None:
            raise HTTPException(404, "Event not found")
        return event_out(e, include_raw=True)
