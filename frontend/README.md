# Relay Peringatan: operator console

React + TypeScript + Tailwind, built with Vite. Talks to the backend in `../backend` over `/api` with the session cookie.

```sh
npm install
npm run dev        # http://localhost:5173, proxies /api and /r to http://localhost:8000 (BACKEND_URL overrides)
npm run typecheck
npm run lint
npm run build      # frontend/dist, served by the backend at /
```

- Phases and screens: [docs/frontend-phases.md](docs/frontend-phases.md)
- Plans per phase: [plans/README.md](plans/README.md)
- API calls: `src/api/client.ts` (adds `X-Requested-With`, maps errors to Indonesian text); response types: `src/api/types.ts`.
