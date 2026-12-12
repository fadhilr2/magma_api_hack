# Phase 3: B4 Login and roles

> **Status:** Done, 2026-12-12
> **Features:** B4; C8 (auth part).
> **References:** `docs/backend-phases.md` Phase 3; `docs/backend_architecture.md` §7, §12, §13, §14.

## Context

Phases 1 and 2 left every `/api` route open. This phase adds two seeded accounts, operator and coordinator, with server-side sessions, and puts every console route behind them. Phase 5's workflow relies on these roles: the operator submits and sends, and the coordinator approves.

## Scope

| Module | Work |
|---|---|
| `models.py` | `user`, `session` tables. |
| `config.py` | `SESSION_TTL_HOURS`, `SESSION_COOKIE_SECURE`; seed passwords need at least 8 characters. |
| `auth/service.py` | argon2 hashing, seeding, login with rate limiting, sessions. |
| `auth/deps.py` | `current_user`, `require_role(...)`, `require_xrw`. |
| `api/routes_auth.py` | `POST /api/auth/login`, `POST /api/auth/logout`, `GET /api/auth/me`. |
| `main.py` | Seed on start; health and events need any role, simulation needs operator; `X-Requested-With` on every state-changing `/api` call. |
| `scripts/users.py` | `list`, `reseed`. |

## Design

- **`user`**: `id, username UNIQUE, display_name, role (operator | coordinator), password_hash, created_at`.
- **`session`**: `id` is the SHA-256 of the cookie token, so a copy of the database holds no usable session. Also `user_id, created_at, expires_at`. Lifetime is `SESSION_TTL_HOURS` (default 12), absolute.
- **Seeding** on every start: for each role whose password is set in `.env` and whose username doesn't exist yet, create the user. Existing users are never overwritten; `scripts/users.py reseed` resets their passwords to the `.env` values and ends their sessions. A missing password logs a warning, and that account isn't created.
- **Passwords**: `argon2.PasswordHasher` defaults. An unknown username is still checked against a dummy hash, so timing doesn't reveal which usernames exist. Rehash on login when the parameters changed.
- **Login rate limit**: in memory (one worker, §1). Failures are counted in a 15-minute window, up to 5 per username and 20 per IP. Over the limit, the answer is 429 with `Retry-After`, without checking the password. A successful login clears that username's count.
- **Cookie** `session`: `HttpOnly`, `Secure` (unless `SESSION_COOKIE_SECURE=false`), `SameSite=Lax`, `Path=/`, `Max-Age` equal to the session lifetime. Browsers accept Secure cookies on `http://localhost`.
- **CSRF**: POST/PUT/PATCH/DELETE under `/api` without an `X-Requested-With` header get 403, login included (this blocks login CSRF). A cross-site form can't set that header, and a cross-site `fetch` that sets it needs CORS, which the app doesn't allow. It is declared as an optional header, so `/docs` shows a field for it.
- **Errors**: 401 `"Not logged in"` with no or an expired session; 401 `"Wrong username or password"` for both a wrong password and an unknown user; 403 for a wrong role or a missing header.

## Tests

`tests/test_auth.py`:
- Seeding creates both users and doesn't overwrite them on a second start.
- Right password: the cookie is set and `/me` answers. A wrong password and an unknown user get the same 401.
- The 6th failure for one username gets 429 with `Retry-After`. Other usernames from the same IP still work until the IP limit. The window expires.
- Logout deletes the session; the old cookie then gets 401. An expired session gets 401.
- A POST without `X-Requested-With` gets 403; a GET without it works.
- Every `/api` route except login gets 401 without a session. The coordinator gets 403 on `POST /api/simulation`.

The existing API tests log in first.

## Manual check

1. In `.env` (at least 8 characters each), then start the server:
   ```
   SEED_OPERATOR_PASSWORD=<operator password>
   SEED_COORDINATOR_PASSWORD=<koordinator password>
   ```
2. In `/docs`, `GET /api/health` gives 401.
3. `POST /api/auth/login`, with `XMLHttpRequest` in the `x-requested-with` field:
   ```json
   {"username": "operator", "password": "<operator password>"}
   ```
   Expect 200 with `{"username": "operator", "display_name": "Operator", "role": "operator"}`. Health, events and simulation now work. The same call without `x-requested-with` gives 403.
4. `POST /api/auth/logout` (with `x-requested-with`, no body) gives 204. Health then gives 401 again.
5. Log in as koordinator:
   ```json
   {"username": "koordinator", "password": "<koordinator password>"}
   ```
   Then `POST /api/simulation`:
   ```json
   {"kind": "level_change", "code": "KAR"}
   ```
   gives 403, while `GET /api/events` works.
6. `POST /api/auth/login` 6 times in a row with a wrong password:
   ```json
   {"username": "operator", "password": "salah-salah"}
   ```
   The first 5 give 401; the 6th gives 429 with a `Retry-After` header. The username stays locked for 15 minutes (`uv run python scripts/users.py list` still works).

## Exit

All `/api` routes except login require a session (`docs/backend-phases.md`).

## Deviations

- **Sessions are random tokens stored as hashes**, so `APP_SECRET` doesn't sign anything for sessions (§14 says "session signing").
- **Added `SESSION_COOKIE_SECURE`, `SESSION_TTL_HOURS` and `scripts/users.py`.**
- **The session model is `UserSession`** (table `session`), so it doesn't clash with SQLModel's `Session`.
- **`/api/auth/logout` doesn't need a session**: without one it still answers 204.
- **The "every route needs a session" test reads the OpenAPI schema**: FastAPI 0.167 keeps included routers nested, so `app.routes` doesn't list their routes.
- **Tests use `https://testserver`** as the TestClient base URL, so the Secure cookie is sent back.

## Result

- `uv run pytest`: **86 passed** (17 new in `tests/test_auth.py`; the existing API tests now log in first).
- Smoke test against a running server (throwaway database, `.env` passwords): health without a session 401; login without `X-Requested-With` 403; operator login 200, then health and events 200; logout 204, then health 401; coordinator simulation 403; 6th wrong password 429 with `Retry-After: 900`.
- Manual check in `/docs`: **passed**.
- Carried forward: Phase 5 re-checks roles on each workflow transition (operator submits and sends, coordinator approves and returns).
