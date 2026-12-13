# How to run things during development

Run every command from the `backend` folder:

```sh
cd C:\Users\lenovo\Documents\GitHub\magma_api_hackathon\backend
```

`uv run` uses the project's own Python and packages; no need to activate a virtual environment.

## Server

```sh
uv run uvicorn app.main:app --reload
```

- http://localhost:8000/api/health: token, budget and watcher state
- http://localhost:8000/docs: try every endpoint in the browser ("Try it out" → "Execute")
- Stop with `Ctrl+C`.

### Logging in (from Phase 3)

Every `/api` route except login needs a session. In `/docs`:

1. Open `POST /api/auth/login`, **Try it out**, put `XMLHttpRequest` in the `x-requested-with` field and `{"username": "operator", "password": "<SEED_OPERATOR_PASSWORD>"}` in the body, then **Execute**.
2. The browser keeps the session cookie, so later calls work. Any POST (simulation, logout) also needs `XMLHttpRequest` in its `x-requested-with` field, or it gets 403.
3. The coordinator account (`koordinator`) can read health and events but gets 403 on simulation.

Five wrong passwords for one username lock it for 15 minutes (429).

**Demo login (always on).** The console's login page shows "Masuk sebagai Operator" and "Masuk sebagai Koordinator" (no password), and the header shows "Ganti ke Koordinator/Operator" to switch roles in one click (it stays on a draft page, so submit → switch → approve works). The seeded accounts must exist (their seed passwords set). Anyone who can open the site gets in, by design for judging; the password form still works.

### Drafts (from Phase 4)

Every detected or replayed event becomes a draft. `POST /api/simulation` returns the `draft_id`; read it with `GET /api/drafts/{id}`: `body` is the message text, `locked` has the PVMBG fields plus the operator material (`level_tasks`, `response_by_zone`, `glossary`). An eruption for a volcano whose draft is still being edited (`draft` or `returned`) attaches to it (its `version` goes up). If that draft is already `submitted` or `approved`, the eruption opens a new draft and the older one shows `new_data_note` ("Data baru tersedia").

### Workflow (from Phase 5)

| Step | Who | Call |
|---|---|---|
| Edit operator fields | operator | `PATCH /api/drafts/{id}` with `{"version": <current>, "editable": {"pusdalops_contact": "...", "notes": "..."}}` |
| Submit for approval | operator | `POST /api/drafts/{id}/submit` |
| Send back | koordinator | `POST /api/drafts/{id}/return` with `{"note": "..."}` |
| Approve | koordinator | `POST /api/drafts/{id}/approve` with `{"version": <the version you read>}` |
| Mark as sent | operator | `POST /api/drafts/{id}/send` |
| Fetch MAGMA data again | operator | `POST /api/drafts/{id}/rebuild` (back to `draft`, approval cleared) |

Every POST/PATCH needs `x-requested-with`. Switch account by calling login again. A stale `version` gets 409: read the draft again. `GET /api/drafts/{id}` shows the `log`; once approved, `body` is the frozen message.

#### Testing a PATCH in `/docs`, step by step

1. `GET /api/drafts/{draft_id}` → **Execute**. In the response, note `version` (e.g. `3`) and, under `locked.villages`, the `id` of each village (e.g. Desa Atas is `1`).
2. Open `PATCH /api/drafts/{draft_id}` → **Try it out**. Put the same `draft_id`, `XMLHttpRequest` in `x-requested-with`, and this body, with your numbers:
   ```json
   {"version": 3, "editable": {"selected_village_ids": [1]}}
   ```
3. **Execute**. The response is the updated draft: `body` now says "Desa/kelurahan (1):" and `version` is one higher. Use that new version for the next PATCH; reusing the old one gets 409.

Other fields work the same way, e.g. `{"version": 4, "editable": {"village_notes": {"1": "Titik kumpul: balai desa."}}}`.

### Area and villages (from Phase 6)

| Step | Who | Call |
|---|---|---|
| Pick IDs | any | `GET /api/ref/provinces`, `GET /api/ref/provinces/{id}/cities`, `GET /api/ref/volcanoes` |
| Save the area | operator | `PUT /api/config/area` with `{"province_id": "33", "city_id": "3308", "volcano_codes": ["MER"], "pusdalops_contact": "..."}` |
| Add a village | operator | `POST /api/villages` with `{"name": "...", "kecamatan": "...", "lat": -7.56, "lng": 110.41, "contact_label": "Kasi Trantib"}` |
| Edit / move | operator | `PUT /api/villages/{id}` (zones are fetched again when lat/lng change) |
| Retry the zone lookup | operator | `POST /api/villages/{id}/refresh-zones` |
| Remove | operator | `DELETE /api/villages/{id}` (deactivates; new drafts leave it out) |

The zone lookup (`my-location`) is public: no token and no budget. Every new draft gets a section per active village, all selected. Deselect with `PATCH /api/drafts/{id}` and `"selected_village_ids"`, or add `"village_notes": {"<village id>": "..."}`. Villages added later reach a draft through `rebuild`.

The watched volcanoes come from the saved area and apply at the next poll, without a restart. `WATCH_VOLCANO_CODES` is used only until the area is first saved.

### Village links and receipts (from Phase 7)

Sending a draft (`POST /api/drafts/{id}/send`) creates one link per selected village. `GET /api/drafts/{id}/receipts` lists them with who has opened and confirmed (unconfirmed first). Open a link in a private window to see the village's view: no login, one "Diterima" button. Links start with `PUBLIC_BASE_URL` from `.env` (default `http://localhost:8000`).

### Verification and channel outputs (from Phase 8)

| Call | What you get |
|---|---|
| `GET /api/drafts/{id}/verification` | Live camera frames and seismograph images of the draft's volcano (`image_url`: open it in the browser), up to 5 PVMBG press releases, the MAGMA report links. `stale: true` on a camera frame older than 1 hour. |
| `GET /api/drafts/{id}/outputs` | `whatsapp` (one per village: `text`, `wa_url` to open WhatsApp with the text filled in), `social` (public caption), `loudspeaker` (one script per village). Village links appear once the draft is sent. |
| `GET /api/drafts/{id}/print` | A4 page; open it in a browser tab and print, or save as PDF. In `/docs` the response shows as HTML text: copy the request URL into a new tab instead. |

Outputs follow edits until approval, then stay exactly as approved (`"frozen": true`).

`.env` is read only at start-up. After changing it (e.g. `WATCHER_ENABLED`, `WATCH_VOLCANO_CODES`), stop the server and start it again.

## Tests

```sh
uv run pytest
```

Tests never call the live MAGMA API and ignore `.env`.

## MAGMA client checks (`scripts/magma.py`, Phase 1)

```sh
uv run python scripts/magma.py status                         # token and budget state, no network call
uv run python scripts/magma.py login                          # log in, or confirm the stored token is reused
uv run python scripts/magma.py volcanoes --min-level 2        # volcanoes at Level II or higher
uv run python scripts/magma.py get volcano/var/SMR --ttl 600  # any endpoint; run twice to see the cache hit
```

The token is stored in `data/app.db` after the first login, so `login` normally says "Reusing the stored token (no login made)". MAGMA allows 1 successful login per hour per app_id: don't log in from Postman at the same time.

## Watcher checks (`scripts/watcher.py`, Phase 2)

Needs volcano codes: the saved area (Phase 6), or `WATCH_VOLCANO_CODES` in `.env` before that.

```sh
uv run python scripts/watcher.py run-once             # run both watcher jobs once
uv run python scripts/watcher.py state                # baselines and last job runs
uv run python scripts/watcher.py events               # stored events, newest first
uv run python scripts/watcher.py set-baseline SMR 1   # pretend SMR was at level 1, so the next run sees a change
uv run python scripts/watcher.py clear-events --yes   # delete all events (dev database only)
```

Stop the server before using these if its watcher is on (`WATCHER_ENABLED=true`), so the two don't poll at the same time.

## Console accounts (`scripts/users.py`, Phase 3)

The server creates the two accounts from `SEED_*` in `.env` on start, and never overwrites existing ones.

```sh
uv run python scripts/users.py list     # accounts and their active sessions
uv run python scripts/users.py reseed   # after changing a SEED_*_PASSWORD: reset both accounts and log them out
```

## Console (frontend, from FE1)

Two terminals, for development (the page reloads as you edit):

```sh
uv run uvicorn app.main:app --reload     # in backend/
npm run dev                              # in frontend/, then open http://localhost:5173
```

Vite forwards `/api` and `/r` to `:8000`. For the demo, build once and use only the backend:

```sh
npm run build                            # in frontend/: writes frontend/dist
uv run uvicorn app.main:app              # in backend/: the console is now at http://localhost:8000/
```

The backend serves `frontend/dist` whenever it exists (`FRONTEND_DIST` overrides the folder); delete `dist` to go back to API only.

Everything runs from the console now (FE1–FE4). Order for a fresh database, as operator:
1. **Wilayah:** province, regency, watched volcano(es), Pusdalops contact.
2. **Desa:** add each village post with coordinates; zones are fetched from MAGMA.
3. **Simulasi** (or wait for the watcher) → a draft → submit → as koordinator approve → send → **Penerimaan**. The Simulasi page has three tabs: Gunung api, Gerakan tanah (tick "Seluruh Indonesia" when the regency has no recent report) and Gempa bumi (each study shows its distance to the nearest active village).
4. **Sistem:** MAGMA token, daily quota, watcher jobs, recent MAGMA calls.

## Help

Add `--help` to any script to list its commands, e.g. `uv run python scripts/watcher.py --help`.

## Deploy (Railway, Phase 10)

One image (`Dockerfile` at the repo root) builds the console and runs the backend; `railway.toml` tells Railway to use it. The deployed app starts with an **empty database**: local `data/` and `.env` never leave the laptop (`.dockerignore`, `.gitignore`).

**Once, in the Railway dashboard:**

1. https://railway.com → log in with GitHub → **New Project** → **Deploy from GitHub repo** → `magma_api_hack` (grant access to the repo if asked). The first build starts; it may fail until the variables are set.
2. Service → **Settings** → **Region**: Southeast Asia (Singapore).
3. Add a **volume** (`Ctrl+K` → "Volume", or right-click the canvas) to this service, mount path **`/data`**. Railway may ask to upgrade to the Hobby plan here.
4. Service → **Settings** → **Networking** → **Generate Domain**. If asked for a port, use the one in the deploy log line "Uvicorn running on http://0.0.0.0:<port>".
5. Service → **Variables** → **Raw Editor**, paste and fill in, then **Deploy**:
   ```
   MAGMA_APP_ID=<same as local .env>
   MAGMA_SECRET_KEY=<same as local .env>
   APP_SECRET=<new: uv run python -c "import secrets; print(secrets.token_urlsafe(48))">
   PUBLIC_BASE_URL=https://<the generated domain>
   SEED_OPERATOR_PASSWORD=<at least 8 characters>
   SEED_COORDINATOR_PASSWORD=<at least 8 characters>
   SESSION_COOKIE_SECURE=true
   WATCHER_ENABLED=true
   WATCH_VOLCANO_CODES=<codes, until the area is saved>
   TZ_DISPLAY=Asia/Jakarta
   ```
   `DATABASE_PATH` and `FRONTEND_DIST` are already set in the image. Without the seed passwords, demo login fails.

**Check after each deploy:** the deploy log shows "Serving the console from /app/frontend/dist" and "Uvicorn running"; the domain opens the login page; **Sistem** shows a MAGMA token. Every push to `main` redeploys.

While the deployed watcher runs, keep the local server's watcher off (`WATCHER_ENABLED=false` in local `.env`): both share one MAGMA app_id, so one login per hour and 5,000 calls a day.
