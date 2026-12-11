# Geohazard Warning Relay Assistant: backend

FastAPI backend for the MAGMA API Hackathon 2026. Design: `docs/backend_architecture.md`; plan: `docs/backend-phases.md`.

## Setup

Requires [uv](https://docs.astral.sh/uv/). uv installs Python 3.12 itself.

```sh
uv sync                      # create .venv and install pinned deps
cp .env.example .env         # then fill in .env (see below)
uv run uvicorn app.main:app --reload --workers 1
```

Open http://localhost:8000/api/health and http://localhost:8000/docs.

## Credentials

All secrets live in **`backend/.env`**, which is git-ignored. `.env.example` lists the names only.

| Variable | What to put |
|---|---|
| `MAGMA_APP_ID` | The `app_id` (UUID) PVMBG issued to the team |
| `MAGMA_SECRET_KEY` | The matching `secret_key` |
| `APP_SECRET` | A long random string: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `SEED_*_PASSWORD` | Passwords for the two console accounts (used from Phase 3) |

Rules (from the MAGMA terms and `docs/backend_architecture.md` §4, §13):

- Only the backend talks to MAGMA; the credentials and token never reach the browser, the logs or git.
- The app logs in **once** and stores the token (encrypted with `APP_SECRET`) in the database, reusing it until it expires. MAGMA allows **1 successful login per hour** and locks the app_id after 10 failures in an hour, so do not log in from Postman and the app at the same time while testing.
- Budget: 60 requests/min and 5,000/day per app_id, shared by everyone using the same credentials.
- Changing `APP_SECRET` makes the stored token unreadable; the app then logs in again (subject to the 1-per-hour limit).

`GET /api/health` shows `magma.credentials_configured: true` once both MAGMA values are set.

## Manual MAGMA checks

`scripts/magma.py` calls MAGMA through the app's own client (same `.env`, database and stored token):

```sh
uv run python scripts/magma.py status        # token and budget state, no network
uv run python scripts/magma.py login         # first login, or confirms the stored token is reused
uv run python scripts/magma.py volcanoes --min-level 2
uv run python scripts/magma.py get volcano/var/SEM
```

## Tests

```sh
uv run pytest
```

Tests never call the live API and ignore `.env`. They use fixtures extracted from the Postman collection; to regenerate them:

```sh
uv run python scripts/extract_fixtures.py
```

## Layout

```
app/
  main.py  config.py  db.py  models.py
  magma/ hazards/ watcher/ drafting/ workflow/ localise/
  dissemination/ simulation/ auth/ api/ public/
tests/        fixtures/ from the Postman collection
scripts/      extract_fixtures.py
data/         SQLite database (git-ignored)
```
