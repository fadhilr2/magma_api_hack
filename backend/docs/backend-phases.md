# Backend development phases

> Each phase delivers one feature, or a pair that only make sense together, end to end, and lists the modules it touches. Feature IDs (B, F, S, C) and module names come from `feature-map.md` and `backend_architecture.md` §3. When a phase closes, update the feature's Status in `feature-map.md`.
>
> **Calendar:** written 2026-12-11 with no code yet. Remaining build days: **11, 12 and 13 Dec 2026**; submission before 14 Dec. Phases are ordered riskiest first; each one ends with something that runs and is tested.
>
> **Data model (B3)** is not a phase on its own: each phase adds the tables its feature needs (listed under `db/`), so the schema grows with the features.

## Overview

| Phase | Feature | Modules | Day | Depends on |
|---|---|---|---|---|
| 0 | Project skeleton | `config`, `main`, `db/` | 11 Dec AM | — |
| 1 | B1 MAGMA client, B2 Health view | `magma/`, `api/`, `db/` | 11 Dec | 0 |
| 2 | F1 Watcher (volcano), F7 Simulation | `hazards/`, `watcher/`, `simulation/`, `api/`, `db/` | 11 Dec PM | 1 |
| 3 | B4 Login and roles | `auth/`, `api/`, `db/` | 12 Dec AM | 0 |
| 4 | F3 Draft generator | `drafting/`, `hazards/`, `db/` | 12 Dec AM | 2 |
| 5 | F5 Approve → send (workflow) | `workflow/`, `auth/`, `api/`, `db/` | 12 Dec AM | 3, 4 |
| 6 | B5 Area setup, F4 Village localisation | `localise/`, `magma/`, `drafting/`, `api/`, `db/` | 12 Dec PM | 1, 4 |
| 7 | F6 Receipt tracker | `dissemination/`, `public/`, `api/`, `db/` | 12 Dec PM | 5, 6 |
| 8 | F2 Verification panel, F5 Channel outputs | `drafting/`, `magma/`, `api/` | 12 Dec PM | 5 |
| 9 | F1 Watcher (landslide, earthquake) | `hazards/`, `watcher/`, `simulation/`, `drafting/` | 13 Dec AM | 2, 4 |
| 10 | Hardening and deploy (C1–C8) | all | 13 Dec PM | all |
| S | Stretch S1–S5 | see below | only if 10 is green | 8 |

**Cut rule:** if a phase overruns by more than half a day, cut Phase 9 first, then trim Phase 8 to the WhatsApp and loudspeaker outputs. Phases 1–7 are the minimum demo.

**Constraints covered along the way:** C1, C2 in Phase 1; C3, C4 in Phase 4; C5 in Phase 5; C6 in Phases 1 and 7; C7, C8 checked in Phase 10.

---

## Phase 0: Project skeleton

**Delivers:** an app that starts, tests that run, and fixtures to test against.

| Module | Work |
|---|---|
| project root | `pyproject.toml` (uv), Python 3.12, pinned deps: fastapi, uvicorn, httpx, apscheduler 3.x, sqlmodel, jinja2, nh3, argon2-cffi, pydantic-settings, cryptography; dev: pytest, pytest-asyncio, respx. `.gitignore`, `git init`. |
| `config.py` | pydantic-settings for the variables in `backend_architecture.md` §14; `.env.example`. |
| `main.py` | App factory; lifespan starts and stops the scheduler (off when `WATCHER_ENABLED=false`). |
| `db/` | SQLite engine with WAL; `create_all` on start. |
| `tests/` | `scripts/extract_fixtures.py` pulls example responses from `docs/api/magma-api.postman_collection.json` into `tests/fixtures/`. |

**Exit:** the app serves `GET /api/health` → `{"status":"ok"}`; `pytest` passes; there is a fixture for every endpoint in `description.md` §6.

## Phase 1: B1 MAGMA client, B2 Health view

**Delivers:** one client that every module uses, which can never burn the login limit or the daily budget, and a view that shows its state. Riskiest part, built first.

| Module | Work |
|---|---|
| `magma/token_store.py` | Token encrypted with Fernet from `APP_SECRET`. Log in only when no token is stored or a call returns 401. Never log in within an hour of `last_login_at`. Stop after 3 failed logins in an hour. |
| `magma/ratelimit.py` | Process-wide token bucket at 50/min. Persisted daily counter (UTC day). Soft cap 4,000 (watcher slows down), hard cap 4,800 (only `priority` calls pass). On `429`, pause all calls until `Retry-After`. |
| `magma/cache.py` | TTLs from §4; single-flight per key; on upstream error serve the stale entry, flagged with its `fetched_at`. |
| `magma/errors.py` | `MagmaUnavailable`, `MagmaNotFound`, `MagmaAuthError`. |
| `magma/client.py` | `get(path, params, ttl, priority)`: 10 s timeout, one retry after 5 s on network error or 5xx; outbound call log (path, status, duration, cached), never the token. |
| `api/routes_health.py` | `GET /api/health`: token state (present, expiry, last login), budget used today, stale entries, MAGMA reachable. Open until Phase 3. |
| `db/` | `magma_token`, `magma_cache`, `magma_usage`. |

**Tests (respx):** no second login within an hour; 401 → one re-login → retry; 429 pauses all calls; a cache hit makes no HTTP call; stale is served on 5xx; the hard cap blocks non-priority calls; the token never appears in logs.

**Live check (manual, once):** log in, call `volcano/list` and one `volcano/var/:code`, restart and confirm the token is reused. Pick the demo volcano and regency (`backend_architecture.md` §19) and put them in `.env`.

**Exit:** tests green, live check done, demo area chosen.

## Phase 2: F1 Watcher (volcano), F7 Simulation mode

**Delivers:** MAGMA volcano changes become events in the inbox, and past events can be replayed on demand for the demo.

| Module | Work |
|---|---|
| `hazards/base.py` | `HazardAdapter` protocol and `NormalizedEvent` (§6). |
| `hazards/volcano.py` | Unwrap `volcano/list`, `volcano/var/:code`, `ven/:id`, `ven/filter`. Level label from MAGMA's own text; recommendation verbatim (nh3 strip only); times to UTC using the volcano's time zone; `var_outdated` flag. `replay()` for simulation. |
| `watcher/jobs.py`, `detect.py` | `poll_volcano_levels` and `poll_eruptions` every 2 min, `max_instances=1`. The first run seeds a baseline and creates no events. `dedupe_key` with a unique index. |
| `simulation/service.py` | Candidates from `volcano/list/status-date` and `ven/filter`; replay creates `simulated=true` events with `sim:` keys. |
| `api/` | `GET /api/events`, `GET /api/simulation/candidates`, `POST /api/simulation`; `/api/health` gains the last poll per job (completes B2). |
| `db/` | `watch_state`, `event`. |

**Tests:** adapter parsing against the fixtures; the baseline run creates no events; a level change creates exactly one event; the same VEN twice creates one event; a replay is always marked simulated.

**Exit:** with the watcher on against the live API, a replayed event shows in `/api/events`, and `/api/health` shows the expected calls per poll cycle.

## Phase 3: B4 Login and roles

**Delivers:** two accounts (operator, coordinator) and protection on every console route.

| Module | Work |
|---|---|
| `auth/service.py` | argon2 hashes; two accounts seeded from env on first start; server-side sessions; login attempts limited per IP and per username. |
| `auth/deps.py` | `current_user`, `require_role(...)`; `X-Requested-With` check on state-changing calls. |
| `api/routes_auth.py` | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`; cookie `HttpOnly`, `Secure`, `SameSite=Lax`. Put health, events and simulation behind auth. |
| `db/` | `user`, `session`. |

**Tests:** wrong password rejected and rate-limited; logout deletes the session; a call without `X-Requested-With` is refused; routes return 401 without a session.

**Exit:** all `/api` routes except login require a session.

## Phase 4: F3 Draft generator

**Delivers:** every event automatically becomes a draft in the BPBD format, with locked PVMBG fields and editable operator fields.

| Module | Work |
|---|---|
| `drafting/builder.py` | `locked_json` from the event (fields in §8: level label, verbatim recommendation, source, MAGMA link, issue/update time, disclaimer, next-update time, press-release links, simulation flag); default `editable_json`. A new VEN for a volcano with an unsent draft attaches to it. |
| `drafting/reference/*.yaml` | `level_tasks.yaml` (Bali Table 5.6), `response_by_zone.yaml` (Andreastuti Table 1), `glossary.yaml`, each with its source cited. |
| `drafting/templates/volcano_*.j2` | Draft body; attribution, disclaimer and next-update time always present; "SIMULASI" when simulated. |
| `hazards/` | `NormalizedEvent` gives the builder everything it needs; `flags` used for the VAR-lag message. |
| `db/` | `draft`, `draft_event`. |

**Tests:** recommendation text equals the MAGMA text after HTML stripping; templates always include attribution and disclaimer, and SIMULASI when simulated; a VEN burst attaches to the open draft.

**Exit:** a replayed level change and eruption each produce a complete draft.

## Phase 5: F5 Approve → send (workflow)

**Delivers:** a draft moves draft → submitted → approved → sent (or is returned) under role checks, with a full audit trail.

| Module | Work |
|---|---|
| `workflow/service.py` | Allowed-transition table with roles; edits only in DRAFT/RETURNED, each edit bumps `version`; approval checks the version; every action writes `draft_log`; rebuild when "Data baru tersedia"; never auto-advances. |
| `auth/` | Role checks on each transition (operator: submit, send; coordinator: approve, return). |
| `api/routes_drafts.py` | `GET /api/drafts?status=`, `GET/PATCH /api/drafts/{id}`, `POST /api/drafts/{id}/submit · approve · return · send · rebuild`. |
| `db/` | `draft_log`. |

**Tests:** locked fields cannot be changed through PATCH; an operator cannot approve; approving an older version is rejected; every transition writes the log.

**Exit:** with `TestClient`: simulate → draft → submit → return → resubmit → approve → send, and the log shows each step.

## Phase 6: B5 Area setup, F4 Village localisation

**Delivers:** the operator sets the regency, volcano(es) and village posts once; each draft gets a section per village with the hazard zones that apply.

| Module | Work |
|---|---|
| `api/routes_config.py` | `GET/PUT /api/config/area`; `/api/ref/provinces`, `/provinces/{id}/cities`, `/volcanoes`. |
| `api/routes_villages.py` | Village CRUD and `POST /api/villages/{id}/refresh-zones`; coordinates checked against Indonesia's bounds. |
| `magma/` | `area/*` and `volcano/list` with a 24 h cache; `public/geohazard/my-location` (public, no token). |
| `localise/service.py` | Zones fetched when a village is saved and stored on the row; `volcano_advisory` kept apart from the KRB level. |
| `drafting/` | Per-village sections: zones that apply and the expected response for the village's KRB zone. |
| `db/` | `area_config`, `village`. |

**Tests:** `my-location` parsing against the fixture; advisory never shown as a KRB level; invalid coordinates rejected.

**Exit:** three test villages saved, each with zones; a draft shows one section per village.

## Phase 7: F6 Receipt tracker

**Delivers:** each village gets its own link, confirms with "Diterima", and the operator sees who hasn't.

| Module | Work |
|---|---|
| `dissemination/service.py` | On `send`, one row per selected village with a `token_urlsafe(8)` code; query for unconfirmed villages with time since sent. |
| `public/routes.py`, `templates/receipt.html` | `GET /r/{code}` (Jinja2, no JS, records `opened_at`, shows only that village's message with attribution and disclaimer); `POST /r/{code}` (CSRF token, idempotent, rate-limited per IP). |
| `api/` | `GET /api/drafts/{id}/receipts`. |
| `db/` | `dissemination`. |

**Tests:** a village page shows only its own data; a second confirm changes nothing; an unknown code returns 404; a bad CSRF token is rejected.

**Exit:** a sent draft to 3 villages; one confirms; the receipts view shows 1 of 3.

## Phase 8: F2 Verification panel, F5 Channel outputs

**Delivers:** the operator checks the event before submitting and gets ready-to-post text for every channel.

| Module | Work |
|---|---|
| `api/routes_drafts.py` | `GET /api/drafts/{id}/verification`: `volcano/visual` and `volcano/helicorder` images, MAGMA report link, `press-release?volcode=` links. `GET /api/drafts/{id}/print`. |
| `magma/` | 5 min cache for images, 30 min for press releases. |
| `drafting/outputs.py`, templates | WhatsApp text + `wa.me` share link with the village short link; social media caption; loudspeaker script (BNPB 2012 §3.2.2); A4 print HTML. Previewed in DRAFT, frozen into `outputs_json` at approval; `send` uses the frozen outputs. |

**Tests:** frozen outputs don't change after approval; every output carries attribution, update time and disclaimer; the WhatsApp link is URL-encoded correctly.

**Exit:** for one replayed eruption, all four outputs render and the verification panel shows live images.

## Phase 9: F1 Watcher (landslide, earthquake)

**Delivers:** follow-up advisories go through the same pipeline. Cut first if late.

| Module | Work |
|---|---|
| `hazards/ground_movement.py` | `ground-movement/filter?province_id&city_id`; full text from `ground-movement/:id`; skip while `rekomendasi` is null. |
| `hazards/earthquake.py` | `earthquake-tsunami/filter`; keep studies within `EQ_RADIUS_KM` of a village; HTML → text with nh3; BMKG note when `berpotensi_tsunami`. |
| `watcher/` | `poll_highlights` (5 min, `home/esdm` as trigger), `sweep_ground_movement`, `sweep_earthquakes` (30 min + on trigger), `recheck_pending` (15 min). |
| `simulation/` | Candidates and replay for both hazards. |
| `drafting/` | Follow-up templates (no next-update time). |

**Tests:** parsing against the fixtures; a null recommendation creates no draft until it is filled; earthquakes outside the radius are ignored.

**Exit:** a replayed landslide and earthquake each produce a correct draft; daily budget in `/api/health` stays near the §5 estimate.

## Phase 10: Hardening and deploy (C1–C8)

**Delivers:** a submission-ready backend on HTTPS.

| Area | Work |
|---|---|
| Deploy | Dockerfile (Python slim, `uvicorn --workers 1`); Docker Compose with Caddy (HTTPS, HSTS, CSP, `X-Content-Type-Options`); SQLite on a volume; frontend build served by FastAPI. |
| Constraints | Check C1–C8 in `feature-map.md` one by one. |
| Audit | `pip-audit`; licence list (C7). |
| Docs | README: setup, env, run, demo script (simulation walkthrough), AI-use disclosure. |
| Tests | Full-flow integration test: simulate → draft → approve → send → receipt. |

**Exit:** the deployed URL runs the demo script end to end; `pip-audit` clean or findings explained; `feature-map.md` up to date.

## Stretch (only after Phase 10 is green)

| Order | Feature | Modules |
|---|---|---|
| 1 | S2 Aviation context (VONA) | `hazards/` (volcano), `drafting/` |
| 2 | S1 Printable WMS map | `api/` (proxy), `drafting/` (print page) |
| 3 | S5 English tourist summary | `drafting/` (templates) |
| 4 | S3 CAP in and out | `watcher/`, `hazards/`, `drafting/` |
| 5 | S4 ntfy push | new `notify/`, called from `watcher/` |

## Working agreements

- Each phase starts with a plan in `plans/` (see `plans/README.md`) and closes by updating it.
- One phase at a time; a phase closes only when its exit check passes and `feature-map.md` is updated.
- No live MAGMA calls in tests; the live API is touched only in manual checks.
- Any change to scope or design goes into `backend_architecture.md` first, then the code.
