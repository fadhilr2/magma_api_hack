# Phase 7: F6 Receipt tracker

> **Status:** Done, 2026-12-12
> **Features:** F6.
> **References:** `docs/backend-phases.md` Phase 7; `docs/backend_architecture.md` §6 (`dissemination`), §10, §12–13.

## Context

Phase 5 lets a draft be approved and marked as sent, but nothing reached the villages and nobody knew who had read the message. In this phase each selected village gets its own link to its message, with a "Diterima" (received) button, and the operator sees which villages haven't confirmed.

## Scope

| Module | Work |
|---|---|
| `models.py` | `dissemination`: one row per village per sent draft. |
| `workflow/service.py` | Approve freezes each village's message; send creates the links in the same transaction. |
| `dissemination/service.py` | Per-village bodies, link creation, first open, confirm (once), receipts query. |
| `public/routes.py`, `public/templates/` | `GET/POST /r/{code}`: Jinja2, autoescaped, no JavaScript. |
| `api/routes_drafts.py` | `GET /api/drafts/{id}/receipts`; `receipts_summary` in `GET /api/drafts/{id}`. |

## Design

**Frozen per village.** On approve, `outputs_json.village_bodies` stores the message each selected village will see: the shared text plus only its own section, with a glossary for its own KRB zone only. On send, each selected village gets a row with a `secrets.token_urlsafe(8)` code and that body. Drafts approved before Phase 7 have no `village_bodies`; theirs are rendered at send, which gives the same text because an approved draft can't change. The send log note says how many links were made ("3 tautan desa"). With no village selected, send still works and makes no links.

**Village page** (`/r/{code}`, no login). It shows the village name, the frozen message, the send time in the volcano's time zone and a "Diterima" form with an optional note (≤ 200 characters). The first open sets `opened_at`. The first confirm sets `confirmed_at` and the note; any later confirm changes nothing and shows "Sudah dikonfirmasi sebelumnya; tidak ada yang diubah." Once confirmed, the form is replaced by "Sudah dikonfirmasi pada …". The village name, message and note are escaped.

**Protection.**
- The code is the only key, so a page never shows another village's data. A malformed or unknown code gets the same 404 page.
- The CSRF token is `HMAC-SHA256(APP_SECRET, "receipt:" + code)`, compared in constant time. A wrong token, or a token from another village's page, gets 403.
- Rate limits per IP, in memory: 60 GETs and 10 POSTs a minute; over the limit gets 429.
- Headers: `Cache-Control: no-store`, `Referrer-Policy: no-referrer`, `X-Robots-Tag: noindex`, and a CSP that allows no scripts.

**Receipts** (`GET /api/drafts/{id}/receipts`, any role):

```json
{"draft_id": 6, "status": "sent", "sent_at": "...", "total": 3, "opened": 1, "confirmed": 1,
 "villages": [{"village_id": 3, "name": "Desa Bawah", "link": "https://<host>/r/qMgGyWZh00Q",
               "sent_at": "...", "opened_at": null, "confirmed_at": null, "confirmer_note": null,
               "minutes_since_sent": 12}, "..."]}
```

Unconfirmed villages come first. Links use `PUBLIC_BASE_URL`.

## Tests

`tests/test_receipts.py` (17):

- The exit flow: 3 villages, one confirms, and receipts show 1 of 3 with the unconfirmed ones first.
- A page shows only its own village (other names absent; glossary for its own zone only), plus SIMULASI and the disclaimer, and needs no login.
- Headers; the first open is recorded once; a second confirm changes nothing.
- Unknown or malformed code → 404; bad or missing CSRF token → 403 with nothing recorded; a token from another page → 403.
- POST rate limit → 429, and allowed again after the window.
- HTML escaping. The page is frozen after send (editing or deactivating the village changes nothing).
- Only selected villages get links. Send with no villages works. A draft approved without `village_bodies` still sends.
- The coordinator can read receipts; the receipts API needs a login.

## Manual check

In `/docs` with the Phase 6 area and 3 villages (see `how-to-run.md`; every POST needs `XMLHttpRequest` in `x-requested-with`):

1. As `operator`: `POST /api/simulation` with `{"kind": "level_change", "code": "MER"}` → note `draft_id`. `GET /api/drafts/{draft_id}` → note `version`. `POST /api/drafts/{draft_id}/submit`.
2. Log in as `koordinator`: `POST /api/drafts/{draft_id}/approve` with `{"version": <version>}`.
3. Log in as `operator`: `POST /api/drafts/{draft_id}/send`. Expect `"status": "sent"` and `"receipts_summary": {"total": 3, "opened": 0, "confirmed": 0}`.
4. `GET /api/drafts/{draft_id}/receipts` → 3 villages, each with a `link`.
5. Open one link in a private browser window (no login). Expect that village's message only, with a "Diterima" button. Tap it → "Terima kasih, penerimaan pesan sudah dikonfirmasi." Refresh and resubmit → nothing changes.
6. `GET /api/drafts/{draft_id}/receipts` → `"confirmed": 1`, `"total": 3`, and that village listed last.

## Exit

A draft sent to 3 villages; one confirms; the receipts view shows 1 of 3.

## Deviations

- Each village's message is frozen at approval (`outputs_json.village_bodies`), not rendered at send, so a village sees exactly what the coordinator approved.
- Each village page carries a glossary for its own KRB zone only. Found in the live check: Desa Atas's page also explained KRB II, which applied to another village.
- `receipts_summary` added to `GET /api/drafts/{id}`.
- No link expiry: not in the spec. Old links keep working and show the message as sent.

## Result

- `uv run pytest`: **177 passed** (17 new in `tests/test_receipts.py`).
- Live check on a copy of the dev database: a Merapi replay was submitted, approved and sent in-process, giving 3 links. Through uvicorn with curl: the Desa Atas page showed only its own section and the expected headers; a bad token got 403; the confirm worked; the repeat changed nothing; an unknown code got 404. The database showed 1 of 3 confirmed. No MAGMA budget used (cached).
- Manual check (dev database, by the user): draft 7 sent to 1 village (Kel. Kota), link opened and confirmed in the browser; receipts showed `opened: 1, confirmed: 1, total: 1`. The 3-village exit count was shown by the live check above and the tests.
