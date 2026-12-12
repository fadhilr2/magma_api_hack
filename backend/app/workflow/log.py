"""draft_log writer, shared by the draft service (system actions) and the workflow (user actions)."""

from datetime import datetime

from sqlmodel import Session

from app.models import Draft, DraftLog


def add_log(db: Session, draft: Draft, action: str, at: datetime, *, user_id: int | None = None,
            from_status: str | None = None, to_status: str | None = None, note: str | None = None) -> None:
    """Add a log row in the caller's transaction (written together with the change)."""
    db.add(DraftLog(draft_id=draft.id, user_id=user_id, action=action, from_status=from_status,
                    to_status=to_status or draft.status, version=draft.version, note=note, at=at))
