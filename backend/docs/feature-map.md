# Feature map and progress

> Maps the feature list in `description.md` §5 (MVP, stretch, not doing) and the compliance constraints in §9 to the backend modules in `backend_architecture.md`. Features stay as written in `description.md`; this file only tracks where each one lives and how far it is.
>
> **Status values:** Not started · In progress · Done · Cut. Update the Status column as work lands.
> **Phase** refers to `backend-phases.md` (one phase per feature, with modules and exit checks). Console screens are tentative until the frontend architecture is written.

## Foundations

Not features on their own, but every feature depends on them.

| ID | Foundation | Backend modules | Phase | Status |
|---|---|---|---|---|
| B1 | MAGMA client: token store, rate limit, cache, errors | `magma/` | 1 | Done |
| B2 | Health view: token state, budget used, last polls, stale flags | `api/`, `magma/`, `watcher/` | 1, 2 | Done |
| B3 | Data model and database | `db/`, `models.py` | 1–7 (tables added per phase) | In progress (Phases 1–6 tables) |
| B4 | Login and roles (operator, coordinator) | `auth/`, `api/` | 3 | Done |
| B5 | Area setup: province, regency, volcano(es) | `api/`, `magma/` (`area/*`, `volcano/list`) | 6 | In progress (implemented; manual check pending) |

## MVP features (`description.md` §5)

| ID | Feature | Backend modules | Console screen (tentative) | Phase | Status |
|---|---|---|---|---|---|
| F1 | Watcher (detect) | `watcher/`, `hazards/`, `magma/` | Inbox | 2 (volcano), 9 (landslide, earthquake) | In progress (volcano done) |
| F2 | Verification panel | `api/` (verification endpoint), `magma/` (`volcano/visual`, `volcano/helicorder`, `press-release`) | Draft view, side panel | 8 | Not started |
| F3 | Draft generator | `drafting/` (builder, templates, reference tables, glossary), `hazards/` | Draft view | 4 | Done (volcano; other hazards in Phase 9; reference tables to check against PDFs) |
| F4 | Village localisation | `localise/`, `magma/` (`my-location`), `drafting/` (per-village sections) | Villages | 6 | In progress (implemented; manual check pending) |
| F5 | Approve → send, channel outputs | `workflow/`, `drafting/` (outputs), `auth/`, `api/` | Draft view, Approval queue | 5 (workflow), 8 (outputs) | In progress (workflow done; outputs in Phase 8) |
| F6 | Receipt tracker | `dissemination/`, `public/`, `api/` | Receipts | 7 | Not started |
| F7 | Simulation mode | `simulation/`, `hazards/` (`replay()`) | Simulation | 2 | In progress (volcano done; other hazards in Phase 9) |

**Cut order if late:** landslide and earthquake parts of F1 first (volcano + F2–F7 is still a complete demo).

## Stretch features (`description.md` §5, "If time allows")

| ID | Feature | Backend modules | Console screen (tentative) | Status |
|---|---|---|---|---|
| S1 | Printable map with hazard-zone WMS layer | `api/` (proxy for `map-layer/wms`, so the browser never calls MAGMA), `drafting/` (print page) | Print view | Not started |
| S2 | Aviation context (latest VONA) | `hazards/` (volcano), `drafting/` | Draft view | Not started |
| S3 | CAP v1.2 in (feed as extra detection source) and out (export approved drafts) | `watcher/`, `hazards/` (in); `drafting/` (out) | Draft view (export) | Not started |
| S4 | Push to operators via ntfy | new `notify/` module, called from `watcher/` | — | Not started |
| S5 | English fixed-field summary for tourists | `drafting/` (templates) | Draft view | Not started |

## Not doing (`description.md` §5)

Listed so nobody builds them by accident: automatic sending through WhatsApp Business API, area dashboard as a product, tsunami warnings, any prediction or re-grading of status.

## Cross-cutting constraints (`description.md` §9)

These apply to every feature; check them when a feature is marked Done.

| ID | Constraint | Enforced in | Status |
|---|---|---|---|
| C1 | All MAGMA calls via the backend; token server-side; log in once | `magma/`, `config.py` | Done |
| C2 | Server-side cache; 60/min and 5,000/day respected; polling well above 3 s | `magma/`, `watcher/` | Done |
| C3 | Level and recommendation exactly as MAGMA returns them | `hazards/`, `drafting/` (locked fields), `workflow/` | Done (adapters, drafts, PATCH accepts operator fields only) |
| C4 | "MAGMA Indonesia, PVMBG", update time and disclaimer on every view and message | `drafting/` templates, `public/`, console layout | In progress (draft messages; receipt page and console later) |
| C5 | Human approval before anything is sent; no auto-advance | `workflow/` | Done |
| C6 | Stale cache flagged; no PVMBG, Badan Geologi, ESDM or BNPB logos | `magma/` (cache), console, `public/` | Not started |
| C7 | Open-source components only; licence list in the submission | all; `pyproject.toml`, `package.json` | Not started |
| C8 | Input validation, HTML sanitising, auth on approval/admin, HTTPS | `api/`, `hazards/` (nh3), `auth/`, Caddy | Not started |

## Module coverage (reverse view)

Every backend module should serve at least one feature; if one doesn't, question whether it is needed.

| Module | Serves |
|---|---|
| `magma/` | B1, B2, B5, F1, F2, F4, C1, C2, C6 |
| `watcher/` | F1, S3, S4, C2 |
| `hazards/` | F1, F3, F7, S2, S3, C3, C8 |
| `drafting/` | F3, F4, F5, S1, S2, S3, S5, C3, C4 |
| `workflow/` | F5, C3, C5 |
| `localise/` | F4 |
| `dissemination/` | F6 |
| `simulation/` | F7 |
| `auth/` | B4, F5, C8 |
| `api/` | B2, B4, B5, F2, F5, F6, S1, C8 |
| `public/` | F6, C4, C6 |
| `db/` | B3 (all features store through it) |
