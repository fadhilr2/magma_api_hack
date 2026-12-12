"""Drafts (F3) and their workflow (F5).

Reading: any logged-in role (see app/main.py). Workflow actions check the role
per route, and again in app/workflow/service.py.
"""

from collections.abc import Callable
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, ConfigDict, Field
from sqlmodel import Session, select

from app.auth.deps import require_role
from app.auth.service import CurrentUser
from app.dissemination.service import receipt_summary
from app.drafting.builder import DraftBuilder
from app.drafting.outputs import render_outputs, with_links
from app.models import Dissemination, Draft, DraftEvent, DraftLog, User
from app.timeutil import as_utc

FROZEN_STATUSES = ("approved", "sent")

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
        "new_data": d.new_data_note is not None,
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


def draft_detail(db: Session, d: Draft) -> dict:
    names = {u.id: u.username for u in db.exec(select(User)).all()}
    logs = db.exec(select(DraftLog).where(DraftLog.draft_id == d.id).order_by(DraftLog.at, DraftLog.id)).all()
    frozen = d.outputs_json if d.status in FROZEN_STATUSES and d.outputs_json else None
    return {
        **draft_summary(d),
        "event_id": d.event_id,
        "event_ids": event_ids(db, d.id),
        "new_data_note": d.new_data_note,
        "approved_version": d.approved_version,
        "approved_by": names.get(d.approved_by),
        "approved_at": as_utc(d.approved_at),
        "sent_at": as_utc(d.sent_at),
        "sent_by": names.get(d.sent_by),
        "locked": d.locked_json,
        "editable": d.editable_json,
        # Once approved, the message is the frozen one (what the coordinator approved).
        "body": frozen["body"] if frozen else DraftBuilder.render_body(d.locked_json, d.editable_json),
        "body_frozen": bool(frozen),
        # Villages reached so far (Phase 7); None until the draft is sent.
        "receipts_summary": receipt_summary(db, d.id) if d.status == "sent" else None,
        "log": [
            {"action": x.action, "user": names.get(x.user_id) if x.user_id else "system",
             "from_status": x.from_status, "to_status": x.to_status, "version": x.version,
             "note": x.note, "at": as_utc(x.at)}
            for x in logs
        ],
    }


def _detail_response(request: Request, draft_id: int) -> dict:
    with Session(request.app.state.engine) as db:
        d = db.get(Draft, draft_id)
        if d is None:
            raise HTTPException(404, "Draft not found")
        return draft_detail(db, d)


@router.get("/drafts/{draft_id}")
def get_draft(request: Request, draft_id: int) -> dict:
    return _detail_response(request, draft_id)


def _load_draft(db: Session, draft_id: int) -> Draft:
    d = db.get(Draft, draft_id)
    if d is None:
        raise HTTPException(404, "Draft not found")
    return d


def draft_outputs(db: Session, d: Draft, link: Callable[[str], str]) -> tuple[dict, bool]:
    """(outputs, frozen): the approved copy once approved, a live preview before."""
    frozen = d.outputs_json if d.status in FROZEN_STATUSES and d.outputs_json else None
    if frozen and "outputs" in frozen:
        outputs, is_frozen = frozen["outputs"], True
    else:  # still being drafted, or approved before Phase 8 (can't change, so the same text)
        outputs, is_frozen = render_outputs(d.locked_json, d.editable_json), bool(frozen)
    links = None
    if d.status == "sent":
        links = {r.village_id: link(r.code)
                 for r in db.exec(select(Dissemination).where(Dissemination.draft_id == d.id)).all()}
    return with_links(outputs, links), is_frozen


@router.get("/drafts/{draft_id}/verification")
async def draft_verification(request: Request, draft_id: int) -> dict:
    """Live images, press releases and MAGMA links for checking the event before submitting."""
    with Session(request.app.state.engine) as db:
        d = _load_draft(db, draft_id)
    return await request.app.state.verification.for_draft(d)


@router.get("/drafts/{draft_id}/outputs")
def get_outputs(request: Request, draft_id: int) -> dict:
    """WhatsApp (per village, with share link), social caption and loudspeaker scripts."""
    with Session(request.app.state.engine) as db:
        d = _load_draft(db, draft_id)
        outputs, frozen = draft_outputs(db, d, request.app.state.receipts.link)
    return {"draft_id": d.id, "status": d.status, "frozen": frozen,
            **{k: v for k, v in outputs.items() if k != "print_html"}}


@router.get("/drafts/{draft_id}/print", response_class=HTMLResponse)
def print_draft(request: Request, draft_id: int) -> HTMLResponse:
    """A4 page, ready to print or save as PDF from the browser."""
    with Session(request.app.state.engine) as db:
        d = _load_draft(db, draft_id)
        outputs, _ = draft_outputs(db, d, request.app.state.receipts.link)
    return HTMLResponse(outputs["print_html"], headers={
        "Content-Security-Policy": "default-src 'none'; style-src 'unsafe-inline'",
        "Cache-Control": "no-store",
    })


@router.get("/drafts/{draft_id}/receipts")
def draft_receipts(request: Request, draft_id: int) -> dict:
    """Per-village links and receipts of a sent draft; unconfirmed villages first."""
    with Session(request.app.state.engine) as db:
        return request.app.state.receipts.receipts(db, _load_draft(db, draft_id))


# --- workflow (Phase 5) --------------------------------------------------------


class EditableChanges(BaseModel):
    """Operator fields only: anything else (e.g. locked fields) is rejected with 422."""

    model_config = ConfigDict(extra="forbid")

    pusdalops_contact: str | None = Field(None, max_length=200)
    notes: str | None = Field(None, max_length=2000)
    village_notes: dict[str, Annotated[str, Field(max_length=1000)]] | None = Field(None, max_length=100)
    selected_village_ids: list[int] | None = Field(None, max_length=500)


class EditRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(description="The draft version you edited (from GET); 409 if it changed")
    editable: EditableChanges


class ApproveRequest(BaseModel):
    version: int = Field(description="The draft version you reviewed; 409 if it changed")


class ReturnRequest(BaseModel):
    note: str = Field(min_length=1, max_length=1000, description="What the operator should change")


Operator = Annotated[CurrentUser, Depends(require_role("operator"))]
Coordinator = Annotated[CurrentUser, Depends(require_role("coordinator"))]


@router.patch("/drafts/{draft_id}")
def edit_draft(request: Request, draft_id: int, body: EditRequest, user: Operator) -> dict:
    changes = body.editable.model_dump(exclude_unset=True, exclude_none=True)
    request.app.state.workflow.edit(draft_id, user, body.version, changes)
    return _detail_response(request, draft_id)


@router.post("/drafts/{draft_id}/submit")
def submit_draft(request: Request, draft_id: int, user: Operator) -> dict:
    request.app.state.workflow.submit(draft_id, user)
    return _detail_response(request, draft_id)


@router.post("/drafts/{draft_id}/approve")
def approve_draft(request: Request, draft_id: int, body: ApproveRequest, user: Coordinator) -> dict:
    request.app.state.workflow.approve(draft_id, user, body.version)
    return _detail_response(request, draft_id)


@router.post("/drafts/{draft_id}/return")
def return_draft(request: Request, draft_id: int, body: ReturnRequest, user: Coordinator) -> dict:
    request.app.state.workflow.return_(draft_id, user, body.note)
    return _detail_response(request, draft_id)


@router.post("/drafts/{draft_id}/send")
def send_draft(request: Request, draft_id: int, user: Operator) -> dict:
    request.app.state.workflow.send(draft_id, user)
    return _detail_response(request, draft_id)


@router.post("/drafts/{draft_id}/rebuild")
async def rebuild_draft(request: Request, draft_id: int, user: Operator) -> dict:
    await request.app.state.workflow.rebuild(draft_id, user)
    return _detail_response(request, draft_id)
