# Backend architecture

> Geohazard Warning Relay Assistant, MAGMA API Hackathon 2026. Drafted 2026-12-11. Scope comes from `description.md`; this file says how the backend delivers it. The frontend gets its own document.

## 1. Decisions so far

| Decision | Choice |
|---|---|
| Deployment scope | One BPBD per deployment. Area, volcano(es) and villages come from configuration. |
| Demo area | A regency near a volcano that is active **at demo time**. Pick on Day 1 from `volcano/list` (`ga_status` ≥ 3, or frequent VENs), and keep everything config-driven so the area can change up to demo day. |
| Draft granularity | **One draft per event**, with one localised section per village inside it. |
| Approval | Two accounts with different roles: operator drafts and sends, coordinator approves. |
| Stack | Python 3.12, FastAPI, httpx, APScheduler, SQLModel + SQLite, Jinja2, nh3, argon2-cffi. |
| Process model | One process, **one worker** (the scheduler runs inside it; more workers would poll twice). |

## 2. Facts from the MAGMA docs that shape the design

Source: `docs/api/magma-api.md`.

1. **Token lives until the app_id's `expired_at`** (about two years), not one hour. Only 1 successful login per hour; 10 failures per hour locks login. → Persist the token in the database and log in again only after a 401.
2. **Budget:** 60 requests/min and 5,000/day per app_id (day resets 07:00 WIB). A `429` carries `Retry-After`; the refused request is not counted.
3. **`volcano/list` gives every volcano's code, level (`ga_status`) and `since.date` in one call.** It is a better level-change detector than `home/esdm`, which has names only (no codes).
4. **`home/esdm` has no eruption notices**, and only the single latest landslide and earthquake. → VENs come from `volcano/ven/filter?code=` per configured volcano; landslides and earthquakes from their `filter` endpoints.
5. **Landslide list items carry 300-character excerpts.** The full recommendation needs `ground-movement/:id`. `rekomendasi = null` means PVMBG is still evaluating → no draft yet, re-check later.
6. **Earthquake filter has no area parameter** (only `search` text). → Filter by distance from the epicentre to the configured villages.
7. **Earthquake `deskripsi` and `rekomendasi` are HTML** → sanitise with nh3 to plain text; wording untouched.
8. **Response wrappers differ:** `volcano/list` is a bare array; `ven/:id` and `ven/latest` wrap in `{success, data}`; lists use `{data, links, meta}`; `home/esdm` hides volcano levels in `gunung_api.original`. → Each adapter unwraps its own endpoints.
9. **Date formats differ:** `d-m-Y` (home/esdm), `Y-m-d` (volcano/list), `H-i-s` (ground movement `laporan.local_time`), ISO UTC (`iso_datetime`). Filter `start_date`/`end_date` are UTC days.
10. **`my-location` is public** (no token, 60 req/s per IP), returns KRB level (`volcano.indga` 1–3), `volcano_advisory` (modelled, **never** shown as a KRB level), ground-movement, earthquake and tsunami zones.

## 3. Components

Diagram: `docs/backend-architecture.drawio`.

### Architecture style: modular monolith

One deployable backend (one process, one database) split into modules with strict boundaries. Chosen deliberately, because every MAGMA call shares one credential and one rate budget.

| Factor | Why a monolith fits |
|---|---|
| Shared MAGMA credential and limits | 1 successful login per hour, 60 requests/min, 5,000/day for the whole app. Separate services would each need the token and would have to coordinate one rate budget; a central "MAGMA service" would become a dependency of all the others anyway. |
| Time | About 2.5 days of build time. Every service boundary adds an API contract, retries, deploy config and health checks. |
| Consistency | Approval must check the draft version, freeze the outputs and write the audit log together. One database gives one transaction; across services that becomes a distributed-transaction problem. |
| Load | One regency, a few users, tens of villages. Nothing needs to scale independently. |
| Judging and handover | Finalists must explain every part of the code; PVMBG maintains it afterwards. One image, one `pip-audit`, one process to run. |
| Security | Fewer network endpoints; only one process ever holds the MAGMA token. |

**Kept from the microservice idea:** only `magma/` calls MAGMA; modules call each other's service functions, not each other's tables; each hazard is a separate adapter.

**Split point if ever needed:** the watcher could move to its own worker process, which is only worth it if the API must run several web workers (the watcher must run exactly once). That would require Postgres instead of SQLite and keeping the MAGMA client's state (token, budget, cache) in the database. Not for the MVP.

```
                 ┌────────────────── FastAPI process (1 worker) ──────────────────┐
console ──/api──▶│ api/        REST for the operator console (session auth)       │
village ──/r/───▶│ public/     receipt page (Jinja2, no JS)                        │
                 │                                                                 │
                 │ workflow/      draft state machine + audit log                  │
                 │ drafting/      builds drafts and channel outputs from templates │
                 │ localise/      village → hazard zones                           │
                 │ dissemination/ per-village links and receipts                   │
                 │ simulation/    replays a past MAGMA record as an event          │
                 │ watcher/       APScheduler jobs → detect → Event                │
                 │ hazards/       adapters: volcano · ground_movement · earthquake │
                 │ magma/         client: token store · rate limit · cache         │──HTTPS──▶ MAGMA
                 │ db/            SQLModel + SQLite (WAL)                          │
                 └─────────────────────────────────────────────────────────────────┘
```

**Dependency rule:** only `magma/` performs HTTP calls to MAGMA. Adapters turn raw responses into our own `NormalizedEvent`; everything above the adapters works only with our own models.

### Package layout

```
backend/
  pyproject.toml            # uv-managed; pinned deps
  .env.example
  app/
    main.py                 # app factory; lifespan starts/stops the scheduler
    config.py               # pydantic-settings, reads env
    db.py                   # engine, session, create_all
    models.py               # SQLModel tables (§7)
    magma/      client.py  token_store.py  ratelimit.py  cache.py  errors.py
    hazards/    base.py  volcano.py  ground_movement.py  earthquake.py
    watcher/    jobs.py  detect.py
    drafting/   builder.py  outputs.py  reference/*.yaml  templates/*.j2
    workflow/   service.py
    localise/   service.py
    dissemination/ service.py
    simulation/ service.py
    auth/       service.py  deps.py
    api/        routes_*.py  schemas.py
    public/     routes.py  templates/receipt.html
  tests/
  data/                     # SQLite file; git-ignored
```

## 4. MAGMA client (`magma/`)

The riskiest part; built first.

| Concern | Behaviour |
|---|---|
| **Token store** | Table `magma_token` (one row). On start: use the stored token if present. Log in only when none is stored or a call returns 401. Before logging in, check `last_login_at`: if under one hour ago, do not try; mark MAGMA "unavailable" and retry after the hour. Credentials come from env only; the token never leaves the server and is never logged. |
| **Login failure guard** | Count failed logins; stop after 3 within an hour (well below the 10 lockout) and alert in `/api/health`. |
| **Rate limit** | Process-wide token bucket at **50/min** (margin under 60). Daily counter persisted per UTC day; soft cap 4,000 (watcher slows to double intervals), hard cap 4,800 (only operator-initiated calls allowed). |
| **429** | Read `Retry-After`; pause all MAGMA calls until then; never retry in a loop. |
| **Cache** | Table `magma_cache` (key = path + sorted query, body, `fetched_at`, `ttl_s`). Single-flight: concurrent requests for the same key share one call. On upstream error, serve the stale entry **flagged stale** with its `fetched_at`. |
| **Errors** | Timeouts 10 s; one retry on network error / 5xx after 5 s; then stale cache or a typed `MagmaUnavailable`. 404 → `MagmaNotFound`. |
| **Audit** | Every outbound call logged (path, status, duration, cached?) without the token; counts shown in `/api/health`. |

**Cache TTLs**

| Endpoint | TTL | Why |
|---|---|---|
| `area/*`, `volcano/list` (reference use) | 24 h | Reference data |
| `public/geohazard/my-location` | 30 days, refreshed manually | Zones rarely change; stored on the village row |
| `volcano/var/:code` | 10 min | Draft content |
| `volcano/visual`, `volcano/helicorder` | 5 min | Images refresh continuously (docs say don't cache helicorder URLs long) |
| `press-release` | 30 min | Hoax-countering links |
| Detail by id (`ven/:id`, `ground-movement/:id`, `earthquake-tsunami/:id`) | 1 h | Records rarely change once published |
| Watcher polls | no cache read; the poll *is* the refresh | |

## 5. Watcher (`watcher/`)

APScheduler `AsyncIOScheduler`, started in the FastAPI lifespan, `max_instances=1`, `coalesce=True`.

| Job | Every | Calls | Detects |
|---|---|---|---|
| `poll_volcano_levels` | 2 min | `volcano/list` (1) | `ga_status` or `since.date` changed for a configured volcano |
| `poll_eruptions` | 2 min | `volcano/ven/filter?code=X&start_date=yesterday UTC` (1 per configured volcano) | VEN ids not seen before |
| `poll_highlights` | 5 min | `home/esdm` (1) | Change in `gerakan_tanah` or `gempa_bumi` → triggers the two jobs below immediately |
| `sweep_ground_movement` | 30 min + on trigger | `ground-movement/filter?province_id&city_id&start_date` (1+) | New report ids in our area; then `ground-movement/:id` for full text |
| `sweep_earthquakes` | 30 min + on trigger | `earthquake-tsunami/filter?start_date` (1+) | New study ids with epicentre within `EQ_RADIUS_KM` of any village |
| `recheck_pending` | 15 min | detail calls | Landslides with `rekomendasi = null`; volcano drafts whose VAR is older than the level change |

**Budget, one volcano:** 720 + 720 + 288 + ~150 + ~150 ≈ **2,030/day**, leaving about 3,000 for drafts, verification and simulation. Two volcanoes ≈ 2,750.

**Detection rules**

- **First run seeds a baseline** and creates no events (otherwise every current level looks "new").
- Each event has a `dedupe_key` (`volcano-level:AGU:3:2026-12-07`, `ven:<uuid>`, `gm:<uuid>`, `eq:<uuid>`); a unique index makes detection idempotent.
- **Eruption bursts:** volcanoes like Semeru can post several VENs a day. A new VEN for a volcano that already has an unsent draft is **attached to that draft** ("+2 eruption notices since") instead of opening a new one.
- **VAR lag:** a level change can appear in `volcano/list` before its VAR. The draft quotes the newest VAR and, if its date is older than `since.date`, shows "Rekomendasi dari laporan <noticenumber> (<tanggal>); laporan baru belum terbit". `recheck_pending` refreshes it.

## 6. Hazard adapters (`hazards/`)

One interface; each adapter owns its endpoints, wrappers and date parsing.

```python
class HazardAdapter(Protocol):
    hazard: Literal["volcano", "ground_movement", "earthquake"]
    async def detect(self, ctx) -> list[NormalizedEvent]: ...
    async def fetch_detail(self, source_id: str) -> NormalizedEvent: ...
    async def replay(self, source_id: str) -> NormalizedEvent: ...   # simulation

class NormalizedEvent(BaseModel):
    hazard: str
    kind: Literal["early_warning", "follow_up"]     # volcano = early_warning
    subtype: str            # level_change | eruption | landslide | earthquake
    source_id: str          # VEN uuid, VAR noticenumber, report uuid
    title: str
    occurred_at_utc: datetime
    local_time_label: str   # "05 Des 2026 12:39 WIB" as PVMBG wrote it
    level_label: str | None # exactly as MAGMA returns it, e.g. "Level III (Siaga)"
    recommendation: str | None   # verbatim, HTML stripped
    description: str | None
    location: Point | None
    source_url: str         # MAGMA page (share.url)
    flags: dict             # berpotensi_tsunami, var_outdated, ...
    raw: dict               # the untouched MAGMA response
```

| Adapter | Detail source | Notes |
|---|---|---|
| Volcano | `volcano/list` + `volcano/var/:code` (level change); `ven/:id` (eruption) | Level label from MAGMA's own text (`tingkat_aktivitas`, `status`), never built from the integer. |
| Ground movement | `ground-movement/:id` | Full recommendation from detail. Skip when `rekomendasi` is null. |
| Earthquake | `earthquake-tsunami/:id` | HTML → text with nh3. If `berpotensi_tsunami`, the draft adds "Peringatan tsunami adalah kewenangan BMKG". |

## 7. Data model

| Table | Fields | Notes |
|---|---|---|
| `user` | id, username, display_name, role (`operator`/`coordinator`), password_hash | Seeded from env on first start |
| `session` | id (random), user_id, created_at, expires_at | Server-side; logout deletes the row |
| `area_config` | province_id, city_id, volcano_codes[], eq_radius_km, pusdalops_contact | One row |
| `village` | id, name, kecamatan, lat, lng, contact_label, zones_json, zones_fetched_at, active | Zones from `my-location` at save time |
| `magma_token` | token (encrypted at rest with `APP_SECRET`), expired_at, last_login_at, failed_logins | One row |
| `magma_cache` | key, body, fetched_at, ttl_s | |
| `magma_usage` | utc_day, count | Daily budget |
| `watch_state` | key (e.g. `level:AGU`), value, updated_at | Baselines for detection |
| `event` | id, dedupe_key (unique), hazard, kind, subtype, source_id, payload (NormalizedEvent JSON), raw_json, simulated, detected_at | Raw MAGMA data kept unchanged as proof |
| `draft` | id, event_id, subject_code, hazard, subtype, simulated, status, version, locked_json, editable_json, outputs_json, created_at, updated_at | §8 |
| `draft_event` | draft_id, event_id | Extra VENs attached to an open draft |
| `draft_log` | id, draft_id, user_id, action, from_status, to_status, note, at | Audit trail |
| `dissemination` | id, draft_id, village_id, code (unique, random), sent_at, opened_at, confirmed_at, confirmer_note | One row per village per sent draft |

Schema is created with `SQLModel.metadata.create_all` for the MVP (no migrations tool; the database can be recreated).

## 8. Drafting (`drafting/`)

**One draft per event** with two parts:

- **`locked_json`**, filled only by the builder from the event, never writable through the API: hazard, level label, PVMBG recommendation (verbatim), event time, source ("MAGMA Indonesia, PVMBG"), MAGMA link, issue/update time, disclaimer ("bukan kanal peringatan resmi PVMBG"), next-update time, related press-release links, simulation flag.
- **`editable_json`**, operator-owned: Pusdalops contact, additional notes, per-village notes, selected villages.

**Content assembled by the builder**

- Fields from the Bali handbook §3.8.1 / §5.4.4 (title, time, content, source, disclaimer, contact, hazard, exposed area, next update).
- Level checklist for the operator (Bali Table 5.6) and expected response per level × KRB zone (Andreastuti et al. 2023 Table 1). Both stored in `drafting/reference/*.yaml` with their source cited, so reviewers can trace every sentence.
- Glossary of technical terms (`reference/glossary.yaml`), attached as a separate block, never rewriting the recommendation.
- **Per-village section:** village name and the zones that apply (KRB level, ground-movement level, earthquake class, tsunami zone; `volcano_advisory` shown only with its own remark).
- Next update: 24 h at Level I–II, 6 h at Level III–IV (MAGMA VAR cadence); follow-ups have none.

**Channel outputs** (`outputs.py`), rendered from Jinja2 templates per draft type × channel:

| Channel | Output |
|---|---|
| WhatsApp | Text + per-village short link; `https://wa.me/?text=` share URL |
| Social media | Caption (shorter, with MAGMA link) |
| Loudspeaker | Script from the BNPB 2012 §3.2.2 template |
| Print | A4 HTML with print CSS |

Outputs are previewed while in `DRAFT` and **frozen into `outputs_json` at approval**, so what was approved is exactly what gets sent. Every output carries attribution, update time and disclaimer; when `simulated`, every output starts with "SIMULASI".

## 9. Workflow (`workflow/`)

```
DRAFT ──submit (operator)──▶ SUBMITTED ──approve (coordinator)──▶ APPROVED ──mark sent (operator)──▶ SENT
  ▲                              │
  └──────return with note (coordinator)── RETURNED
```

- Transitions live in one function with an allowed-transition table and role check; every transition writes `draft_log`.
- Editing is allowed only in `DRAFT`/`RETURNED`; each edit bumps `version`. Approval stores the version approved; an approve call for an older version is rejected (prevents approving something changed after review).
- If MAGMA publishes newer information for the same volcano while a draft is open, the draft shows "Data baru tersedia" and the operator can rebuild the locked part (new version, back to `DRAFT`).
- **Never** auto-advance: the system never approves or sends.

## 10. Dissemination and receipts (`dissemination/`, `public/`)

- On `mark sent`, one `dissemination` row per selected village with a random code (`secrets.token_urlsafe(8)`, about 64 bits) → link `https://<host>/r/<code>`.
- `GET /r/<code>`: server-rendered page with the message for that village, attribution, time, disclaimer and one "Diterima" button. Records `opened_at`. Shows no other village's data.
- `POST /r/<code>`: sets `confirmed_at` (idempotent; second tap shows "Sudah dikonfirmasi"). Rate-limited per IP. CSRF token in the form.
- Receipt tracker query: per draft, villages with `confirmed_at` null, with time since sent.

## 11. Simulation (`simulation/`)

- Operator chooses a past record: level change (from `volcano/list/status-date`), VEN (`ven/filter`), landslide or earthquake (`filter`).
- The adapter's `replay()` builds a `NormalizedEvent` with `simulated=true` and a dedupe key prefixed `sim:` + timestamp (replayable many times).
- Same pipeline from there. The "SIMULASI" label is added by the templates whenever `simulated` is set, so it cannot be forgotten.

## 12. HTTP API

Console API, JSON, under `/api`, session cookie required unless noted. OpenAPI schema is the contract for the TypeScript client.

| Method + path | Role | Purpose |
|---|---|---|
| `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me` | any (login: none) | Session |
| `GET /api/health` | any | MAGMA token state (not the token), budget used today, last poll per job, stale flags |
| `GET/PUT /api/config/area`; `GET /api/ref/provinces`, `/api/ref/provinces/{id}/cities`, `/api/ref/volcanoes` | operator | Area setup |
| `GET/POST /api/villages`, `PUT/DELETE /api/villages/{id}`, `POST /api/villages/{id}/refresh-zones` | operator | Village posts |
| `GET /api/events` | any | Detected events (inbox) |
| `GET /api/drafts?status=`, `GET /api/drafts/{id}` | any | Drafts with locked/editable parts, outputs preview, log |
| `PATCH /api/drafts/{id}` | operator | Edit `editable_json` (DRAFT/RETURNED only) |
| `POST /api/drafts/{id}/submit` · `/approve` · `/return` · `/send` · `/rebuild` | per §9 | Transitions |
| `GET /api/drafts/{id}/verification` | any | Visual frame, helicorder image URLs, MAGMA report link, press releases |
| `GET /api/drafts/{id}/receipts` | any | Per-village status |
| `GET /api/drafts/{id}/print` | any | A4 HTML |
| `POST /api/simulation` · `GET /api/simulation/candidates?hazard=` | operator | Replay |

Public: `GET/POST /r/{code}` (receipt page). Static: the built console at `/`.

## 13. Security

- Secrets only in env: `MAGMA_APP_ID`, `MAGMA_SECRET_KEY`, `APP_SECRET`, seed passwords. `.env.example` lists names only. The token is stored encrypted (Fernet key derived from `APP_SECRET`).
- Passwords hashed with argon2; login attempts limited per IP and per username.
- Session cookie: `HttpOnly`, `Secure`, `SameSite=Lax`. State-changing `/api` calls also require a custom header (`X-Requested-With`) as CSRF protection; the receipt form uses a CSRF token.
- Role checks in a FastAPI dependency per route; workflow re-checks roles.
- All MAGMA text sanitised with nh3 and rendered with Jinja2 autoescape; React renders text, never raw HTML.
- Input validation via Pydantic (coordinates within Indonesia's range, lengths).
- Security headers via Caddy (HSTS, CSP, X-Content-Type-Options).
- Personal data minimised: villages store a contact *label* (e.g. "Kasi Trantib"), no phone numbers required. Receipts store time and an optional note, not IPs.
- `pip-audit` in the submission.

## 14. Configuration (`.env.example`)

```
MAGMA_BASE_URL=https://vsi.esdm.go.id/data
MAGMA_APP_ID=
MAGMA_SECRET_KEY=
APP_SECRET=                 # session signing + token encryption
PUBLIC_BASE_URL=https://example.org
DATABASE_PATH=./data/app.db
SEED_OPERATOR_USERNAME=operator
SEED_OPERATOR_PASSWORD=
SEED_COORDINATOR_USERNAME=koordinator
SEED_COORDINATOR_PASSWORD=
SESSION_TTL_HOURS=12
SESSION_COOKIE_SECURE=true  # browsers accept Secure cookies on http://localhost
WATCHER_ENABLED=true
TZ_DISPLAY=Asia/Jakarta     # overridden per volcano by its own time zone
```

## 15. Time handling

Store UTC everywhere. Each adapter parses MAGMA's local formats once, using the event's own `time_zone` (WIB/WITA/WIT). Drafts show times in the volcano's local zone with its label, and keep PVMBG's own wording where it states a time.

## 16. Testing

- **Fixtures:** example responses from `docs/api/magma-api.postman_collection.json` saved under `tests/fixtures/`; no live MAGMA calls in tests.
- **Unit:** adapters (unwrap, dates, HTML strip, verbatim recommendation), detection (baseline, dedupe, VEN burst attach), rate limiter and token store (no second login within an hour, 429 pause), workflow transitions and role checks, output templates (attribution, disclaimer, SIMULASI always present).
- **Integration:** FastAPI `TestClient` through submit → approve → send → receipt, with `respx` mocking MAGMA.

## 17. Deployment

Docker image (Python slim) runs `uvicorn app.main:app --workers 1`; the frontend build is copied into the image and served by FastAPI. Docker Compose adds Caddy (automatic HTTPS, security headers). SQLite file on a mounted volume.

## 18. Build order

1. `magma/` client with token store, rate limit, cache; `/api/health`. Verify against the live API with a handful of calls.
2. Volcano adapter + `poll_volcano_levels` + `poll_eruptions`; simulation replay for volcano.
3. Data model, drafting (volcano template), workflow, auth with two seeded accounts.
4. Villages + `my-location`; per-village sections; dissemination and receipt page.
5. Verification endpoint; channel outputs; print page.
6. Ground-movement and earthquake adapters (cut first if late).
7. Docker + Caddy deploy, `.env.example`, `pip-audit`, README.

## 19. Open points

- Choose the demo regency and volcano on Day 1 from live `volcano/list` data.
- Confirm `ven/filter` returns today's VENs promptly (its date range is in UTC days).
- Confirm the exact wording of the Bali §3.8.1 fields and the BNPB §3.2.2 loudspeaker template when writing `templates/`.
