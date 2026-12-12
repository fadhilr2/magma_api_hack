# Frontend: operator console, phases

> Geohazard Warning Relay Assistant, MAGMA API Hackathon 2026. Drafted 2026-12-12; submission before 14 Dec.
> Backend contract: the FastAPI OpenAPI schema (`/openapi.json`); flow: the "Relay assistant system flow" page.

## Decisions

| Topic | Choice | Why |
|---|---|---|
| Stack | Vite + React + TypeScript | Planned in `backend/docs/backend_architecture.md` §12 (OpenAPI contract), §13 (React renders text). |
| Styling | Tailwind CSS v4 (`@tailwindcss/vite`), plain utility classes, no component library | Asked for: simple. One neutral palette, one accent for primary actions, red for SIMULASI. |
| API client | `openapi-typescript` (types generated from `/openapi.json`) + `openapi-fetch` | The OpenAPI schema is the contract. A small wrapper adds `X-Requested-With` and `credentials: "include"`. |
| Server state | TanStack Query | Caching and refetch, plus polling of the inbox (every 30 s) so new drafts appear without reloading. |
| Routing | React Router | One route per screen; the draft id is in the URL, so a draft can be linked. |
| UI language | Indonesian | Operators are BPBD staff, and every message is already in Indonesian. |
| Dev setup | Vite on `:5173`, proxy for `/api` and `/r` to `:8000` | Same origin in the browser, so the session cookie (SameSite=Lax) works as it will in production. |
| Production | `npm run build` → FastAPI serves `frontend/dist` at `/` (SPA fallback); `/api`, `/r`, `/docs` unchanged | One process, one origin (architecture §17). |
| Safety | MAGMA text is rendered as text, never `dangerouslySetInnerHTML`; the print page opens in a new tab | Architecture §13. |

## Screens

| Screen | Route | Who | Backend |
|---|---|---|---|
| Login | `/login` | everyone | `POST /api/auth/login`, `GET /api/auth/me` |
| Inbox | `/` | both. The operator lands on "draft + returned"; the coordinator on "submitted" (the approval queue). | `GET /api/drafts` |
| Draft | `/drafts/:id` | both, with actions by role | `GET /api/drafts/{id}`, `PATCH`, `submit`, `approve`, `return`, `send`, `rebuild` |
| Draft tabs | Verification, Outputs, Receipts, Log | both | `…/verification`, `…/outputs`, `…/print`, `…/receipts` |
| Simulation | `/simulation` | operator | `GET /api/simulation/candidates`, `POST /api/simulation` |
| Villages | `/villages` | operator edits; coordinator reads | `/api/villages…` |
| Area | `/area` | operator edits; coordinator reads | `/api/config/area`, `/api/ref/…` |
| System | `/health` | both | `GET /api/health` |

Layout: a top bar with the app name, nav links, the user and role, and logout. Content is max-width, on a white background. A red SIMULASI badge appears on every simulated draft.

## Phases

### FE1: Skeleton, client, login (done)
- Vite + React + TS + Tailwind scaffold in `frontend/`; dev proxy; `npm run gen:api` makes `src/api/schema.d.ts` from the running backend.
- API wrapper: header, cookie, errors mapped to readable Indonesian messages (401 → to login; 403, 409, 422, 503 with the server's `detail`).
- Login page, the session check on load (`/api/auth/me`), logout, a route guard, and the layout with nav by role.
- Backend: serve `frontend/dist` at `/` with SPA fallback when the folder exists.

**Exit:** log in as operator and as koordinator; the nav differs by role; `npm run build` passes and the built app works from `:8000`.

### FE2: Inbox, draft view, workflow (done)
- Inbox: status tabs (default by role), a "Simulasi" filter, and rows showing title, level, status, version, a "Data baru" badge, attached-eruption count and updated time. Polled every 30 s.
- Draft view:
  - left: message body (pre-wrap) and status, version and log;
  - right: the operator's form (Pusdalops contact, notes, a village checklist with a note per village);
  - action buttons allowed by role and status: submit, approve (sends the version shown), return (asks for a note), send (asks to confirm), rebuild.
  - A 409 shows "Draf sudah berubah, muat ulang" (the draft changed, reload) and refetches.
- Simulation screen: volcano picker → candidates (level change and eruptions) → "Putar ulang" (replay) → opens the new draft.

**Exit:** in the browser only, replay an eruption; then edit, submit, return, edit, submit, approve and send.

### FE3: Verification, outputs, receipts (done)
- Verification tab: camera grid (image, station, time, "lama" (stale) badge), seismograph images, press-release links, MAGMA report links; a section error shows in place.
- Outputs tab: WhatsApp per village (text, "Salin" (copy), "Buka WhatsApp" link), social caption with copy, loudspeaker scripts with copy, and an "Cetak A4" (print A4) button that opens `/api/drafts/{id}/print`. Labelled "pratinjau" (preview) before approval and "dibekukan" (frozen) after.
- Receipts tab (sent drafts): count `n dari N dikonfirmasi` (n of N confirmed), a table of villages (opened, confirmed, note, minutes since sent), unconfirmed first, a copy-link button per village; polled every 30 s.

**Exit:** for a sent draft, copy a WhatsApp text, open one village link in a private window, confirm, and see the count change.

### FE4: Setup and system (done)
- Area: province → regency dropdowns, a volcano multi-select (code, name, level), Pusdalops contact, save; shows the `.env` fallback when not yet saved.
- Villages: a table (name, kecamatan, KRB, ground movement, contact, zone status); add/edit form (name, kecamatan, lat, lng, contact) with warnings shown after save; refresh zones; deactivate (asks to confirm).
- System: MAGMA status, token, budget used / caps, watcher jobs with last run and errors, cache counts.

**Exit:** set up the area and 3 villages from the UI alone, then run the FE2 exit flow and see the village sections.

## Checks per phase
- `npm run typecheck` and `npm run build` pass.
- A manual check like the backend's, written in `frontend/plans/phase-FEn-*.md`, with the same plan template (Context, Scope, Design, Manual check, Exit, Deviations, Result).
- No component tests for the MVP: the backend's 195 tests cover the rules, and the UI is thin over them. Recorded as a deviation if that changes.

## After the frontend
Backend Phase 9 (landslide, earthquake) adds only new `hazard` and `kind` values: a hazard label in the inbox and two choices in the simulation picker.
