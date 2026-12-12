"""Draft workflow (F5, C5; docs/backend_architecture.md §9).

    draft --submit--> submitted --approve--> approved --send--> sent
      ^                   |
      +------return-------+

- One table of allowed transitions with the role each needs. Roles are checked
  here as well as on the route.
- Edits only in ``draft``/``returned``; each edit bumps ``version``. ``edit``
  and ``approve`` must name the current version, so approval covers exactly
  what the coordinator read.
- Approval freezes the message (``outputs_json``); ``send`` uses the frozen one.
- Every action writes ``draft_log`` in the same transaction.
- Nothing here runs on its own: every transition is a user's call (C5).
"""

from dataclasses import dataclass

from sqlalchemy.engine import Engine
from sqlmodel import Session

from app.auth.service import CurrentUser
from app.drafting.builder import DraftBuilder
from app.hazards.volcano import VolcanoAdapter
from app.models import Draft, DraftEvent
from app.timeutil import Clock, utcnow
from app.watcher.detect import DetectionStore
from app.workflow.log import add_log

EDITABLE_FIELDS = ("pusdalops_contact", "notes", "village_notes", "selected_village_ids")


@dataclass(frozen=True)
class Rule:
    role: str
    from_statuses: tuple[str, ...]
    to_status: str | None  # None: status unchanged


RULES: dict[str, Rule] = {
    "edit": Rule("operator", ("draft", "returned"), None),
    "submit": Rule("operator", ("draft", "returned"), "submitted"),
    "approve": Rule("coordinator", ("submitted",), "approved"),
    "return": Rule("coordinator", ("submitted",), "returned"),
    "send": Rule("operator", ("approved",), "sent"),
    "rebuild": Rule("operator", ("draft", "returned", "submitted", "approved"), "draft"),
}


class WorkflowError(Exception):
    """Base class; ``status_code`` is what the API answers."""

    status_code = 409


class NotFound(WorkflowError):
    status_code = 404


class Forbidden(WorkflowError):
    status_code = 403


class Conflict(WorkflowError):
    status_code = 409


class Invalid(WorkflowError):
    status_code = 422


class WorkflowService:
    def __init__(self, engine: Engine, builder: DraftBuilder, adapter: VolcanoAdapter,
                 store: DetectionStore, clock: Clock = utcnow):
        self.engine = engine
        self.builder = builder
        self.adapter = adapter
        self.store = store
        self._clock = clock

    # --- helpers -------------------------------------------------------------

    @staticmethod
    def _check(action: str, draft: Draft, user: CurrentUser) -> Rule:
        rule = RULES[action]
        if user.role != rule.role:
            raise Forbidden(f"'{action}' needs role {rule.role}")
        if draft.status not in rule.from_statuses:
            raise Conflict(f"Cannot {action} a draft in status '{draft.status}' "
                           f"(allowed from: {', '.join(rule.from_statuses)})")
        return rule

    @staticmethod
    def _check_version(draft: Draft, version: int, action: str) -> None:
        if version != draft.version:
            raise Conflict(f"Draft is at version {draft.version}, not {version}: reload it before you {action}")

    @staticmethod
    def _load(db: Session, draft_id: int) -> Draft:
        draft = db.get(Draft, draft_id)
        if draft is None:
            raise NotFound("Draft not found")
        return draft

    def _finish(self, db: Session, draft: Draft, action: str, user: CurrentUser, rule: Rule,
                note: str | None = None) -> Draft:
        before = draft.status
        if rule.to_status:
            draft.status = rule.to_status
        draft.updated_at = self._clock()
        db.add(draft)
        add_log(db, draft, action, draft.updated_at, user_id=user.id, from_status=before, note=note)
        db.commit()
        db.refresh(draft)
        return draft

    # --- actions ---------------------------------------------------------------

    def edit(self, draft_id: int, user: CurrentUser, version: int, changes: dict) -> Draft:
        """Merge operator fields into ``editable_json``. Locked fields can't be named here."""
        unknown = set(changes) - set(EDITABLE_FIELDS)
        if unknown:
            raise Invalid(f"Not editable: {', '.join(sorted(unknown))}")
        with Session(self.engine) as db:
            draft = self._load(db, draft_id)
            rule = self._check("edit", draft, user)
            self._check_version(draft, version, "edit")
            draft.editable_json = {**draft.editable_json, **changes}
            draft.version += 1
            return self._finish(db, draft, "edit", user, rule, note=", ".join(sorted(changes)) or None)

    def submit(self, draft_id: int, user: CurrentUser) -> Draft:
        with Session(self.engine) as db:
            draft = self._load(db, draft_id)
            rule = self._check("submit", draft, user)
            return self._finish(db, draft, "submit", user, rule)

    def approve(self, draft_id: int, user: CurrentUser, version: int) -> Draft:
        with Session(self.engine) as db:
            draft = self._load(db, draft_id)
            rule = self._check("approve", draft, user)
            self._check_version(draft, version, "approve")
            now = self._clock()
            draft.outputs_json = {
                "version": draft.version,
                "body": self.builder.render_body(draft.locked_json, draft.editable_json),
                "frozen_at": now.isoformat(),
            }
            draft.approved_version = draft.version
            draft.approved_by = user.id
            draft.approved_at = now
            return self._finish(db, draft, "approve", user, rule)

    def return_(self, draft_id: int, user: CurrentUser, note: str) -> Draft:
        note = (note or "").strip()
        if not note:
            raise Invalid("A return needs a note for the operator")
        with Session(self.engine) as db:
            draft = self._load(db, draft_id)
            rule = self._check("return", draft, user)
            return self._finish(db, draft, "return", user, rule, note=note)

    def send(self, draft_id: int, user: CurrentUser) -> Draft:
        """Mark the approved (frozen) message as sent. Village links come in Phase 7."""
        with Session(self.engine) as db:
            draft = self._load(db, draft_id)
            rule = self._check("send", draft, user)
            if not draft.outputs_json or draft.outputs_json.get("version") != draft.approved_version:
                raise Conflict("No frozen message for the approved version")
            draft.sent_at = self._clock()
            draft.sent_by = user.id
            return self._finish(db, draft, "send", user, rule)

    async def rebuild(self, draft_id: int, user: CurrentUser) -> Draft:
        """Fetch the draft's source again and rebuild the locked part (new version, back to draft)."""
        with Session(self.engine) as db:
            draft = self._load(db, draft_id)
            self._check("rebuild", draft, user)
            kind, code, simulated = draft.subtype, draft.subject_code, draft.simulated
            source_id = (draft.locked_json.get("recommendation_source") or {}).get("id")  # VEN id

        # MAGMA call outside the database session (replay calls are priority: operator-initiated).
        ev = await self.adapter.replay(kind, code, source_id)
        ev.simulated = simulated
        if simulated and not ev.title.startswith("SIMULASI: "):
            ev.title = f"SIMULASI: {ev.title}"
        stamp = self._clock().strftime("%Y%m%dT%H%M%S%f")
        row = self.store.store_event(ev, dedupe_key=f"rebuild:{draft_id}:{stamp}")
        if row is None:
            raise Conflict("Rebuild already in progress; try again")

        with Session(self.engine) as db:
            draft = self._load(db, draft_id)
            rule = self._check("rebuild", draft, user)  # status may have changed meanwhile
            locked = self.builder.build_locked(row)
            locked["attached_eruptions"] = draft.locked_json.get("attached_eruptions", [])
            draft.locked_json = locked
            draft.version += 1
            draft.outputs_json = None
            draft.approved_version = draft.approved_by = draft.approved_at = None
            draft.new_data_note = None
            db.add(DraftEvent(draft_id=draft.id, event_id=row.id))
            return self._finish(db, draft, "rebuild", user, rule, note=f"Dari event {row.id}")
