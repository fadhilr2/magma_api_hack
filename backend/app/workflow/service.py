"""Draft workflow (F5, C5; docs/backend_architecture.md §9).

    draft --submit--> submitted --approve--> approved --send--> sent
      ^                   |
      +------return-------+

- One table of allowed transitions with the role each needs. Roles are checked
  here as well as on the route.
- Edits only in ``draft``/``returned``; each edit bumps ``version``. ``edit``
  and ``approve`` must name the current version, so approval covers exactly
  what the coordinator read.
- Approval freezes the message (``outputs_json``), including each village's
  copy; ``send`` uses the frozen ones and creates the village links.
- Every action writes ``draft_log`` in the same transaction.
- Nothing here runs on its own: every transition is a user's call (C5).
"""

from dataclasses import dataclass

from sqlalchemy.engine import Engine
from sqlmodel import Session

from app.auth.service import CurrentUser
from app.dissemination.service import create_for_send, village_bodies
from app.drafting.builder import DraftBuilder
from app.drafting.outputs import render_outputs
from app.hazards.registry import Adapters
from app.hazards.volcano import VolcanoAdapter
from app.localise import service as localise
from app.localise.area import get_area, issuer_name
from app.models import Draft, DraftEvent
from app.timeutil import Clock, utcnow
from app.watcher.detect import DetectionStore
from app.workflow.log import add_log

EDITABLE_FIELDS = ("pusdalops_contact", "notes", "village_notes", "selected_village_ids")


def rebuilt_selection(old_locked: dict, old_editable: dict, new_ids: list[int]) -> list[int]:
    """Selected villages after a rebuild: the operator's choice kept, villages added since selected."""
    before = {v["id"] for v in old_locked.get("villages") or []}
    chosen = set(old_editable.get("selected_village_ids") or [])
    return [i for i in new_ids if i in chosen or i not in before]


def check_village_changes(locked: dict, changes: dict) -> None:
    """Selected villages and village notes must name villages in this draft."""
    known = {v["id"] for v in locked.get("villages") or []}
    unknown = set(changes.get("selected_village_ids") or []) - known
    unknown |= {k for k in changes.get("village_notes") or {} if not (k.isdigit() and int(k) in known)}
    if unknown:
        raise Invalid(f"Villages not in this draft: {', '.join(sorted(map(str, unknown)))}")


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
    def __init__(self, engine: Engine, builder: DraftBuilder, adapter: "VolcanoAdapter | Adapters",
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
            check_village_changes(draft.locked_json, changes)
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
                # What each village's link will show (Phase 7): frozen with the approval.
                "village_bodies": village_bodies(draft.locked_json, draft.editable_json),
                # Channel outputs (Phase 8): WhatsApp, social, loudspeaker, print.
                "outputs": render_outputs(draft.locked_json, draft.editable_json),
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
        """Mark the approved (frozen) message as sent and create each selected village's link."""
        with Session(self.engine) as db:
            draft = self._load(db, draft_id)
            rule = self._check("send", draft, user)
            if not draft.outputs_json or draft.outputs_json.get("version") != draft.approved_version:
                raise Conflict("No frozen message for the approved version")
            draft.sent_at = self._clock()
            draft.sent_by = user.id
            links = create_for_send(db, draft, draft.sent_at)  # same transaction as the status change
            return self._finish(db, draft, "send", user, rule, note=f"{len(links)} tautan desa")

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
            villages = localise.snapshot(db)
            area = get_area(db)
            locked = self.builder.build_locked(row, villages, issuer_name(area), area.eq_radius_km if area else None)
            locked["attached_eruptions"] = draft.locked_json.get("attached_eruptions", [])
            draft.editable_json = {**draft.editable_json, "selected_village_ids": rebuilt_selection(
                draft.locked_json, draft.editable_json, [v["id"] for v in villages])}
            draft.locked_json = locked
            draft.version += 1
            draft.outputs_json = None
            draft.approved_version = draft.approved_by = draft.approved_at = None
            draft.new_data_note = None
            db.add(DraftEvent(draft_id=draft.id, event_id=row.id))
            return self._finish(db, draft, "rebuild", user, rule, note=f"Dari event {row.id}")
