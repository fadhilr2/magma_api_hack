# FE1: Skeleton, API client, login

> **Status:** Done, 2026-12-12
> **References:** docs/frontend-phases.md FE1; backend/docs/backend_architecture.md §12, §13, §17

## Context
The backend (Phases 1–8) had only `/docs` as a UI. FE1 lays the console's base: the app, the API client, login, the layout by role, and the backend serving the build, so the demo runs as one server.

## Scope
- `frontend/`: Vite + React 19 + TypeScript, Tailwind v4, React Router, TanStack Query.
- `backend/app/frontend.py`, `config.py` (`frontend_dist`), `main.py`: serve `frontend/dist` at `/`.

## Design
- **API client** (`src/api/client.ts`): `fetch` with `credentials: "include"` and `X-Requested-With` on every call. Errors become `ApiError{status, detail}`, with the 422 list flattened. `messageFor()` gives Indonesian text per status. A 401 (except on login) clears the session, so the route guard sends the user to `/login`.
- **Session** (`src/auth/`): `useMe` (a 401 → `null`), `useLogin` and `useLogout`; both clear the query cache so nothing from the previous user survives. `RequireAuth` remembers the page you came from; `RequireRole("operator")` protects `/simulation`.
- **Layout**: app name, nav by role, user and role badge, "Keluar".
  - operator: Kotak masuk, Simulasi, Desa, Wilayah, Sistem;
  - koordinator: Persetujuan, Desa, Wilayah, Sistem.
- **Screens**:
  - login;
  - `/health` shows a short live summary (MAGMA status, quota used, watched volcanoes, watcher);
  - the other routes are placeholders naming the phase that fills them; a 404 page.
- **Styling**: Tailwind utilities only, in gray with `sky-700` for primary actions and red for SIMULASI (`src/components/ui.tsx`: `Button`, `PageTitle`, `ErrorLine`, `SimBadge`).
- **Backend serving**: only if `dist/index.html` exists.
  - `/assets` is served as static files; any other file inside `dist` (e.g. `favicon.svg`) is served as-is.
  - Any other path gets `index.html` with `Cache-Control: no-cache`.
  - `api/`, `r/`, `docs`, `redoc` and `openapi.json` keep their own 404s. Paths resolving outside `dist` are never served.
  - Tests set `frontend_dist` to a missing folder.

## Manual check
1. Backend on `:8000`, `npm run dev`, open http://localhost:5173 → redirected to the login page.
2. Wrong password → "Nama pengguna atau kata sandi salah."
3. Log in as `operator` → 5 nav links; Sistem shows MAGMA status and quota.
4. Keluar, then log in as `koordinator` → 4 nav links. Typing `/simulation` in the address bar goes back to `/`.
5. `npm run build`, then open http://localhost:8000/villages → the console loads; `/docs` is still the API docs.

## Exit
Log in with both roles and see the nav differ; `npm run build` passes; the built app works from the backend.

## Deviations
- **No generated API types.** Most backend routes return plain dicts, so `/openapi.json` doesn't describe their responses, and generated types would be `unknown`. Instead, response types are written by hand in `src/api/types.ts`, each naming the backend function it mirrors, and added screen by screen. If they drift, the fix is response models in the backend, then generation.
- React Router installed as v8 (current); the component API (`BrowserRouter`, `Routes`, `NavLink`) is the same as v7.
- `vite.config.ts` reads `BACKEND_URL` for the proxy target (default `http://localhost:8000`).

## Result
- `npm run typecheck`, `npm run lint` and `npm run build` pass (JS 302 kB, 95 kB gzip).
- Backend: 203 passed (195 + 8 in `tests/test_frontend_static.py`).
- Live check (throwaway DB, backend on :8018 and Vite on :5174):
  - through the Vite proxy: `/api/auth/me` gives 401 before login; operator login works and `me`/`health` answer with the cookie; a wrong password gives 401;
  - built app from the backend: `/`, `/villages` and `/drafts/5` return the console, the JS bundle and `/favicon.svg` are served, `/api/nope` is a JSON 404, `/docs` is unchanged.
- The browser steps (2–4: role nav, the simulation redirect) are for the user to run.
- Carried forward: FE2 (inbox, draft view, workflow, simulation).
