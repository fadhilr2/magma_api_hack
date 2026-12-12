# Phase 5: F5 Approve → send (workflow)

> **Status:** Done, 2026-12-12
> **Features:** F5 (workflow part); C5; C3 (locked fields can't be edited).
> **References:** `docs/backend-phases.md` Phase 5; `docs/backend_architecture.md` §9, §12.

## Context

Phase 4 turns every event into a draft. This phase adds the human chain that BPBD procedures require:

```
draft --submit--> submitted --approve--> approved --send--> sent
  ^                   |
  +------return-------+
```

The operator submits and sends; the coordinator approves or returns. Every action is logged, and nothing advances a draft on its own (C5).

## Scope

| Module | Work |
|---|---|
| `workflow/service.py` | Transition table with roles, edits, approval with version check, freeze, send, rebuild, log. |
| `drafting/service.py` | Attach VENs only to drafts being edited; "Data baru tersedia" notes; system log entries. |
| `api/routes_drafts.py` | `PATCH /api/drafts/{id}`; `POST .../submit · approve · return · send · rebuild`; log and approval details in `GET`. |
| `db.py` | Add missing columns to existing tables on start. |
| `models.py` | New `Draft` columns; `draft_log`. |

## Design

| Action | Role | From | To |
|---|---|---|---|
| `edit` | operator | draft, returned | (same), version+1 |
| `submit` | operator | draft, returned | submitted |
| `approve` | coordinator | submitted | approved |
| `return` | coordinator | submitted | returned |
| `send` | operator | approved | sent |
| `rebuild` | operator | draft, returned, submitted, approved | draft, version+1 |

- **Status and version checks:**
  - A wrong status gives 409; a wrong role gives 403. The service checks the role again even though the route already did.
  - `edit` and `approve` must name the current `version`, or they get 409. That way approval always covers exactly what the coordinator read, and two edits can't silently overwrite each other.
  - `return` needs a note.
- **Approval freezes the message**: `outputs_json = {version, body, frozen_at}`. After that, `GET` shows the frozen body and `send` uses it. Phase 7 adds the village links and Phase 8 the per-channel outputs.
- **Rebuild:**
  - Fetches the draft's source again through `VolcanoAdapter.replay`.
  - Stores the result as an event with key `rebuild:<draft_id>:<stamp>` (the raw data is kept as proof) and links it to the draft.
  - Rebuilds `locked_json`, keeping attached eruptions. `editable_json` stays as it is.
  - Clears the approval, the frozen output and the new-data note.
- **Attaching new eruptions:**
  - A VEN attaches only to a draft in `draft` or `returned`.
  - If the volcano's newest unsent draft is `submitted` or `approved`, the VEN opens a new draft, and the older one gets `new_data_note = "Data baru tersedia: draf #N"`. What the coordinator is reviewing never changes underneath them.
  - A new level-change draft puts the same note on the volcano's other unsent drafts.
- **`draft_log`**: every action, including the system's own `created` and `attached` (with `user_id` null), is written in the same transaction as the change.
- **Schema**: `create_all` doesn't alter existing tables. `create_tables` therefore adds missing nullable or defaulted columns with `ALTER TABLE ... ADD COLUMN`, so existing databases (drafts, MAGMA token) are kept.

## Tests

`tests/test_workflow.py`:
- **Full flow:** simulate → submit → return → edit → resubmit → approve → send. The log shows every step, and the frozen body equals the body at approval.
- **Roles:**
  - The operator can't approve or return.
  - The coordinator can't edit, submit, send or rebuild.
  - The service refuses a wrong role even when called directly.
- **Edits:**
  - Refused outside `draft`/`returned`.
  - A locked field in the PATCH body gets 422.
  - A stale `version` gets 409.
- **Approval:**
  - Approving an older version gets 409.
  - Return without a note gets 422.
  - Sending before approval gets 409.
  - Nothing advances on its own: the watcher and simulation only ever create `draft`.
- **Rebuild:** version+1, a linked `rebuild:` event, cleared approval and note.
- **New data:** a VEN for a submitted draft opens a new draft and puts a note on the old one; a VEN for a returned draft still attaches.
- **Schema step:** an old `draft` table gets the new columns and keeps its rows.

## Manual check

In `/docs`. On every POST and PATCH, put `XMLHttpRequest` in the `x-requested-with` field. `{id}` is the `draft_id` from step 1. Versions below assume a fresh draft (version 1). If the eruption attached to an open KAR draft instead, read the current `version` with `GET /api/drafts/{id}` and use that.

1. **Operator: log in, simulate, edit, submit.**
   - `POST /api/auth/login`:
     ```json
     {"username": "operator", "password": "<SEED_OPERATOR_PASSWORD>"}
     ```
   - `GET /api/simulation/candidates` with `code` = `KAR`. Copy a `ven_id` from an `"kind": "eruption"` entry.
   - `POST /api/simulation`:
     ```json
     {"kind": "eruption", "code": "KAR", "ven_id": "<ven_id>"}
     ```
     Expect 201; note `draft_id`.
   - `PATCH /api/drafts/{id}`:
     ```json
     {"version": 1, "editable": {"pusdalops_contact": "Pusdalops BPBD Kab. Kepulauan Sitaro, 0812-0000-0000"}}
     ```
     Expect 200, `version` 2, and the contact in `body`.
   - `POST /api/drafts/{id}/submit`, no body. Expect `status` `submitted`.
2. **Koordinator: log in, return.**
   - `POST /api/auth/login`:
     ```json
     {"username": "koordinator", "password": "<SEED_COORDINATOR_PASSWORD>"}
     ```
   - `POST /api/drafts/{id}/return`:
     ```json
     {"note": "Tambahkan catatan untuk desa di sekitar KRB."}
     ```
     Expect `status` `returned`.
3. **Operator: log in, edit, resubmit.**
   - Log in as operator (step 1).
   - `PATCH /api/drafts/{id}`:
     ```json
     {"version": 2, "editable": {"notes": "Warga di bantaran sungai yang berhulu di puncak agar meningkatkan kewaspadaan."}}
     ```
     Expect `version` 3 and "Catatan BPBD" in `body`.
   - `POST /api/drafts/{id}/submit`, no body.
4. **Koordinator: log in, approve.**
   - Log in as koordinator (step 2).
   - `POST /api/drafts/{id}/approve` with an older version:
     ```json
     {"version": 2}
     ```
     Expect 409 ("Draft is at version 3, not 2").
   - `POST /api/drafts/{id}/approve` with the current version:
     ```json
     {"version": 3}
     ```
     Expect `status` `approved` and `body_frozen` true.
5. **Operator: log in, send.**
   - Log in as operator.
   - `POST /api/drafts/{id}/send`, no body. Expect `status` `sent`.
6. **Check the result.**
   - `GET /api/drafts/{id}`. `log` lists the following (plus `attached` if the eruption attached to an older draft):

     | action | user | from → to |
     |---|---|---|
     | `created` | system | → `draft` |
     | `edit` | operator | `draft` → `draft` |
     | `submit` | operator | `draft` → `submitted` |
     | `return` | koordinator | `submitted` → `returned` |
     | `edit` | operator | `returned` → `returned` |
     | `submit` | operator | `returned` → `submitted` |
     | `approve` | koordinator | `submitted` → `approved` |
     | `send` | operator | `approved` → `sent` |

   - `body` is the approved message.
   - Refusals to try:
     - `POST /api/drafts/{id}/rebuild` gives 409, because a sent draft is final.
     - As koordinator, `PATCH` gives 403.
     - A PATCH with a locked field gives 422:
       ```json
       {"version": 3, "editable": {"recommendation": "x"}}
       ```

## Exit

With `TestClient`: simulate → draft → submit → return → resubmit → approve → send, with every step in the log (`docs/backend-phases.md`).

## Deviations

- **Missing columns are added on start**, so existing databases keep their data (no migrations tool).
- **VENs attach only to drafts being edited**; otherwise they open a new draft, and the older draft gets a "Data baru tersedia" note.
- **Rebuild stores a `rebuild:` event** with the fresh MAGMA data.
- **PATCH requires `version`**, like approve.
- **Approval freezes the message body now**; Phase 8 adds the channel outputs to `outputs_json`.
- **`draft` gains** `approved_version`, `approved_by`, `approved_at`, `sent_at`, `sent_by`, `new_data_note`.

## Result

- `uv run pytest`: **130 passed** (18 new in `tests/test_workflow.py`).
- Live check on a copy of the dev database (no new MAGMA login):
  - The six new `draft` columns were added on start; the 3 existing drafts and the MAGMA token were kept.
  - A KAR eruption replay attached to an open Phase 4 draft. That draft then went edit → submit → return → edit → submit → approve → send. Approving version 1 got 409, and rebuild after send got 409.
  - The log listed every step with its user and statuses.
- Drafts created before Phase 5 have no `created` log entry; their log starts at the first action after the upgrade.
- Manual check in `/docs`: passed.
