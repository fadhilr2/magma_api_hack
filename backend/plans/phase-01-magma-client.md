# Phase 1: B1 MAGMA client, B2 Health view

> **Status:** Done, 2026-12-11. Written retrospectively, after the build and the manual live check.
> **Features:** B1 (done), B2 (partial: last poll per job comes in Phase 2), C1, C2 (partial: watcher pacing in Phase 2), C6 (cache part).
> **References:** `docs/backend-phases.md` Phase 1; `docs/backend_architecture.md` §4, §13.

## Context

Every MAGMA call shares one app_id with hard limits: 1 successful login per hour, lockout after 10 failed logins per hour, 60 requests/min and 5,000/day. One mistake (logging in on every call, a retry loop on 429) can lock the team out during the hackathon. This phase is the riskiest part, so it was built first.

## Goal

One client that every module uses, which can never burn the login limit or the daily budget, and a health view that shows its state without calling MAGMA.

## Design as built

| Module | What it does |
|---|---|
| `app/magma/errors.py` | `MagmaError` → `MagmaNotFound`; `MagmaUnavailable(reason, retry_at)` → `MagmaRateLimited`, `MagmaBudgetExceeded`, `MagmaAuthError`. No error message contains the token or the secret. |
| `app/magma/token_store.py` | Token stored in `magma_token`, Fernet-encrypted with a key derived from sha256 of `APP_SECRET`. Logs in only when no token is stored, or once after a data call returns 401. Guards: no login within 1 h of the last success; stop after 3 failures in 1 h; honour a login 429's `Retry-After`. A token that can't be decrypted (after `APP_SECRET` changes) is treated as absent. |
| `app/magma/ratelimit.py` | Process-wide token bucket at 50/min. Daily counter per UTC day in `magma_usage`. Soft cap 4,000 (`soft_cap_reached`, for the watcher), hard cap 4,800 for normal calls, 4,950 for `priority` calls. After a 429, every call is refused until `Retry-After`. A 429 is not counted. |
| `app/magma/cache.py` | `magma_cache` table; TTL constants from §4 (`TTL_REFERENCE`, `TTL_LOCATION`, `TTL_VAR`, `TTL_IMAGES`, `TTL_PRESS`, `TTL_DETAIL`). Expired entries are kept for the stale fallback. |
| `app/magma/client.py` | `MagmaClient.get(path, params, ttl, fresh, priority)` → `MagmaResponse(data, fetched_at, from_cache, stale)`. `volcano/list` → `/api/v2/...` with token; `public/...` → `/api/public/...` without token and not counted. 10 s timeout; one retry after 5 s on a network error or 5xx; then stale cache or `MagmaUnavailable`. Single-flight per cache key. Ring buffer of the last 50 calls. The `httpx` and `httpcore` loggers are set to WARNING because the login URL carries `secret_key`. |
| `app/models.py`, `app/timeutil.py` | Tables `magma_token`, `magma_cache`, `magma_usage`. `Clock` type and `as_utc()` (SQLite drops the time zone). |
| `app/main.py` | Lifespan creates `app.state.magma` and closes it on shutdown. |
| `app/api/routes_health.py` | `GET /api/health`: token state (never the token), budget, cache counts, last 20 calls, status `ok`, `degraded`, `unavailable` or `not_configured`. Makes no MAGMA call. |
| `scripts/magma.py` | Manual-check CLI through the same client and database: `status`, `login`, `volcanoes [--min-level]`, `get <path> [k=v ...] [--ttl]`. |

## Deviations from `backend_architecture.md`

- The login guard also honours `Retry-After` on a login 429 (not in §4).
- Added a priority cap of 4,950; §4 only says that past the hard cap, only operator-initiated calls are allowed.
- Public endpoints (`my-location`, CAP) skip the daily counter: MAGMA limits them per IP, not per app_id.
- `/api/health` is unauthenticated until Phase 3 (B4).
- The manual live check uses a CLI instead of API routes, to avoid an open proxy route before auth exists.

## Tests

`tests/test_magma_client.py`, 19 cases, all MAGMA traffic mocked with respx and a fake clock:

- **Token:** login once and send the Bearer token; reuse across a restart; stored encrypted; `APP_SECRET` change forces a new login; 401 → one re-login → retry; no second login within an hour; stop after 3 failed logins; login 429 blocks until `Retry-After`; missing credentials.
- **Budget:** 429 pauses all calls and isn't counted; 50/min bucket; hard cap vs priority and the new UTC day; public endpoints need no token and aren't counted.
- **Cache and errors:** cache hit makes no HTTP call; `fresh` skips the read; stale served on 5xx after one retry; network error without cache → `MagmaUnavailable`; 404 → `MagmaNotFound`; single-flight; token and secret never logged.

## Manual check

How to run the server and the scripts: [how-to-run.md](how-to-run.md).

Done by the user on 2026-12-11 against the live API, all passed:

1. `scripts/magma.py login`: first login, token stored.
2. `login` again: stored token reused, no login made.
3. `volcanoes --min-level 2`: list of active volcanoes.
4. `get volcano/var/<CODE> --ttl 600` twice: second run from cache, budget unchanged.
5. `/api/health`: token present, expiry date, budget matches the CLI.

## Result

- `uv run pytest`: 43 passed (19 in this phase, 24 from Phase 0).
- Exit criteria in `docs/backend-phases.md` met, except choosing the demo area (carried forward).

## Carried forward

- Choose the demo volcano and regency (needed by Phase 2 for the watcher config and Phase 6 for the area).
- B2: add the last poll per watcher job to `/api/health` (Phase 2).
- C2: watcher intervals and slowing down at the soft cap (Phase 2).
- Starlette test-client deprecation warning in pytest output; harmless.
