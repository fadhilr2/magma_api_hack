# Phase 10a: Deploy to Railway (C8 HTTPS)

> **Status:** In progress
> **Features:** C8 (HTTPS part)
> **References:** docs/backend-phases.md Phase 10; docs/backend_architecture.md §1, §17

## Context

The demo must run at a public HTTPS address that judges can open at any time, and village receipt links (`PUBLIC_BASE_URL/r/<code>`) must work from a phone. There is no VPS, so instead of Docker Compose + Caddy (§17) the app is deployed on **Railway**: it builds a Dockerfile from the GitHub repo, provides HTTPS on a `*.up.railway.app` address and keeps a persistent volume for SQLite.

The rest of Phase 10 (C4–C7 checks, `pip-audit`, licence list, README, full-flow test) is not in this plan.

## Scope

| Item | Files |
|---|---|
| One image: console build + backend | `Dockerfile`, `.dockerignore` (repo root) |
| Railway settings in the repo | `railway.toml` (repo root) |
| Security headers Caddy would have added | `app/security_headers.py`, `app/main.py` |
| Run guide | `plans/how-to-run.md` (new section "Deploy (Railway)") |

## Design

**Dockerfile (multi-stage, repo root):**
1. `node:22-slim`: `npm ci` and `npm run build` in `frontend/`, giving `frontend/dist`.
2. `python:3.12-slim` with `uv` copied in from its official image (pinned version): `uv sync --frozen --no-dev` from `backend/pyproject.toml` + `uv.lock`, then copy `backend/app` and the built `dist`.
3. Env defaults in the image: `DATABASE_PATH=/data/app.db`, `FRONTEND_DIST=/app/frontend/dist`. No `.env` in the image: Railway passes every setting as an environment variable, which `Settings` already reads.
4. Start: `uvicorn app.main:app --host 0.0.0.0 --port $PORT --workers 1 --proxy-headers`, with `FORWARDED_ALLOW_IPS=*` set in the image. One worker, because the watcher lives in the process (§1). Proxy headers so the client IP (login lockout, receipt rate limit) is the visitor's, not Railway's proxy.

**`.dockerignore`:** `node_modules`, `dist`, `.venv`, `data`, `.env*` (except `.env.example`), caches, `.git`, so no secrets or local database go into the build.

**`railway.toml`:** builder `DOCKERFILE`, health check path `/` (the console; `/api/health` needs a login), restart on failure.

**Volume:** one Railway volume mounted at `/data` (SQLite + stored MAGMA token survive redeploys). Railway stops the old deployment before starting a new one when a volume is attached, so two watchers never run at once.

**Security headers middleware** (in place of Caddy): on every response, unless the route already set them: `Strict-Transport-Security: max-age=31536000`, `X-Content-Type-Options: nosniff`, `Referrer-Policy: same-origin`, `X-Frame-Options: DENY`. HSTS only when `SESSION_COOKIE_SECURE=true` (i.e. not on plain-HTTP hosts). Existing per-route CSPs (receipt page, print page) are kept; no global CSP for the console in this plan.

**Railway variables** (set in the dashboard, from `.env.example`):
`MAGMA_APP_ID`, `MAGMA_SECRET_KEY`, `APP_SECRET` (new random value, not the local one), `PUBLIC_BASE_URL=https://<app>.up.railway.app`, `SEED_OPERATOR_PASSWORD`, `SEED_COORDINATOR_PASSWORD`, `SESSION_COOKIE_SECURE=true`, `WATCHER_ENABLED=true`, `WATCH_VOLCANO_CODES` (until the area is saved), `TZ_DISPLAY=Asia/Jakarta`.

**Region:** Southeast Asia (Singapore), nearest to MAGMA and the users.

## Tests

- `test_security_headers.py`: headers present on an API response and on the console; HSTS absent when `session_cookie_secure=false`; the receipt page keeps its own CSP.
- Existing suite still passes.

## Manual check

Docker is not installed locally, so the image is first built by Railway.

1. Railway: New Project → Deploy from GitHub repo `fadhilr2/magma_api_hack`. Region Singapore. Add a volume at `/data`. Set the variables above. Settings → Networking → Generate Domain; put that address in `PUBLIC_BASE_URL` and redeploy.
2. Build log: frontend build and `uv sync` succeed; deploy log shows "Serving the console from /app/frontend/dist" and "Watcher started for …".
3. Open `https://<app>.up.railway.app/`: the login page loads; browser dev tools show `Strict-Transport-Security` on the response.
4. "Masuk sebagai Operator" → **Sistem**: MAGMA token obtained (confirms MAGMA accepts calls from Railway's IPs; **check this first**).
5. Run the demo flow: Wilayah → Desa → Simulasi → submit → switch to Koordinator → approve → send → open a village link on a phone (mobile data, not Wi-Fi) → "Diterima" → **Penerimaan** shows it confirmed.
6. Redeploy (Railway → Redeploy): data, login and the MAGMA token are still there (no second MAGMA login in the log).

## Exit

The Railway URL runs the demo flow end to end over HTTPS, data survives a redeploy, the watcher runs once.

## Risks

- **MAGMA may refuse calls from outside Indonesia or from cloud IPs.** Step 4 finds out. Fallback: run on the laptop behind a Cloudflare Tunnel.
- Railway volumes need the Hobby plan (about USD 5 a month).
- The first deploy uses a fresh database: the area and villages must be set up again in the console (or upload the local `data/app.db`; not planned).

## Deviations

- Railway instead of Docker Compose + Caddy on a VPS (§17): no VPS available. Caddy's headers move into the app.
- `--forwarded-allow-ips '*'` became `ENV FORWARDED_ALLOW_IPS="*"`: same effect, no shell quoting in the start command.

## Pre-deploy check (2026-12-13, no Docker locally)

- `uv run pytest`: 227 passed (3 new in `test_security_headers.py`). `uv lock --check`: OK.
- Clean `npm ci` + `npm run build` from git-tracked files only: OK, 0 vulnerabilities.
- The image's start command run locally with a fresh database, `$PORT`, `FRONTEND_DIST`: `/` serves the console with all four security headers, `/drafts/1` falls back to the console, demo login returns a `Secure` cookie, both accounts seeded.
- Not checked until Railway builds it: the image build itself, and MAGMA calls from Railway's network.

## Result

_To fill in._
