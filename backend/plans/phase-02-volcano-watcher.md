# Phase 2: F1 Watcher (volcano), F7 Simulation mode

> **Status:** Done, 2026-12-12
> **Features:** F1 (volcano part), F7 (volcano part), B2 (completes: last poll per job), C2 (completes: watcher pacing).
> **References:** `docs/backend-phases.md` Phase 2; `docs/backend_architecture.md` §5, §6, §11.

## Context

Phase 1 delivered a MAGMA client that respects the login and request limits. Phase 2 turns MAGMA volcano changes (level changes and eruption notices) into `event` rows, which Phase 4 turns into drafts. It also lets the operator replay past events, because a real level change can't be scheduled for the demo.

**Watched volcanoes:** still to be chosen, so they are config-driven through a new env var, `WATCH_VOLCANO_CODES` (comma-separated, e.g. `SMR`). Phase 6 moves this into `area_config`, seeded from the env var. Each watched volcano costs about 720 requests a day for eruption polling. Level polling costs another 720 a day, whatever the number of volcanoes.

## Facts from the fixtures and docs that shape the design

- `volcano/list` is a bare array with `ga_status` (int), `since.date` (Y-m-d) and `since.timezone` (e.g. `Asia/Makassar`). It has no level label text.
- The level **label text** comes from MAGMA: `volcano/list/status-date` has `latest[].status` per level ("Level III (Siaga)"). Labels are per level, so we map level → label from that response (24 h cache). We never build the label ourselves.
- `volcano/var/:code` returns `{data, links, meta}`, newest first, with `laporan_terakhir.{noticenumber, tanggal, rekomendasi}` and `share.url`.
- `volcano/var/filter` uses **flat** pagination (page info at the top level), requires `code`, and rejects dates after today.
- `ven/filter` returns `{data, links, meta}` at 15 per page. Its items have the full VEN shape (`id`, `iso_datetime` in UTC, `local_date`/`local_time`/`time_zone`, `tingkat_aktivitas`, `rekomendasi`, `share.url`), so no detail call is needed. `ven/:id` wraps its item in `{success, data}`.
- Filter dates are UTC days and can't be after today.

## Scope and design

| Module | Work |
|---|---|
| `app/config.py` | Add `watch_volcano_codes: list[str]` (env `WATCH_VOLCANO_CODES`, comma-separated, upper-cased). Add the variable to `.env.example`. |
| `app/models.py` | `WatchState(key PK, value JSON text, updated_at)`. `Event(id, dedupe_key UNIQUE, hazard, kind, subtype, subject_code, source_id, payload JSON, raw_json, simulated, detected_at)`. `subject_code` (the volcano code) is added beyond §7 so Phase 4 can find an open draft per volcano. |
| `app/timeutil.py` | `format_local(dt, tz_label)` → "05 Des 2026 12:39 WIB" with Indonesian month abbreviations; time zone name → label map (Asia/Jakarta → WIB, Asia/Makassar → WITA, Asia/Jayapura → WIT). |
| `app/hazards/base.py` | `NormalizedEvent` (pydantic, fields per architecture §6; `location` as `{lat, lng}`), the `HazardAdapter` protocol and dedupe-key helpers. |
| `app/hazards/volcano.py` | `VolcanoAdapter(magma)`. `level_labels()` reads status-date (`TTL_REFERENCE`). `latest_var(code)` uses `TTL_VAR`, with `fresh=True` during detection. `level_change_event(row)` builds an event with MAGMA's label, the recommendation word for word (nh3 strips tags only), a `var_outdated` flag when the VAR `tanggal` is older than `since.date`, and an up/down `direction` flag. `eruption_event(ven_item)` takes the UTC time from `iso_datetime`, the local label from MAGMA's own `local_date`/`local_time`/`time_zone`, and `tingkat_aktivitas` word for word. `replay(kind, code, ven_id)` serves simulation: a level change uses the current `volcano/list` row plus the VAR from `var/filter` on or after `since.date` (falling back to the newest VAR); an eruption uses `ven/:id`. All calls go through `MagmaClient.get`. |
| `app/watcher/detect.py` | `seed_or_compare_levels(rows, codes)` returns the changed rows; the first run seeds a baseline and creates no events. The VEN baseline is the set of ids seen on the first run, stored in `watch_state` as `ven-baseline:<code>`; later, ids not in it become events. `store_event(event)` swallows unique-key conflicts, so detection is idempotent. Stale responses (`resp.stale`) are never used for detection. |
| `app/watcher/jobs.py` | `poll_volcano_levels` every 2 min: `volcano/list` with `fresh=True` and `ttl=TTL_REFERENCE`. `poll_eruptions` every 2 min: for each code, `ven/filter?code&start_date=<UTC yesterday>` (no `end_date`: MAGMA answers 422 "Date must be before today" for any filter date that isn't strictly before today, despite its docs saying "cannot be after today"; without `end_date` today's VENs are included), up to 3 pages. `register_jobs(scheduler, magma, engine, settings)` uses `next_run_time=now`, `max_instances=1` and `coalesce=True`. Each run writes `job:<name>` state `{last_run_at, ok, error, events_created, skipped}`. Once `budget.soft_cap_reached` is true, a job skips every other run (doubling its interval). `MagmaError`s are recorded, never raised out of a job. |
| `app/simulation/service.py` | `candidates(code?)` lists level changes (status-date plus a name → code map from `volcano/list`) and VENs from the last 30 UTC days (`ven/filter`). `run(kind, code, ven_id?)` calls `adapter.replay` and stores an event with `simulated=True` and dedupe key `sim:<key>:<timestamp>`. Simulation calls use `priority=True`. |
| `app/main.py` | The lifespan calls `register_jobs` when `WATCHER_ENABLED=true` and codes are set; otherwise it logs a warning and doesn't start the jobs. |
| `app/api/routes_events.py`, `routes_simulation.py` | `GET /api/events?hazard=&simulated=&limit=`, newest first. `GET /api/simulation/candidates?code=`. `POST /api/simulation {kind: level_change\|eruption, code, ven_id?}` returns the created event. `MagmaNotFound` maps to 404 and `MagmaUnavailable` to 503. No login until Phase 3. |
| `app/api/routes_health.py` | Add `watcher: {watched_codes, jobs: {name: last run state}}` from `watch_state` (completes B2). |
| `scripts/watcher.py` | Manual-check CLI: `run-once` (runs both jobs once in-process), `state` (baselines and job states), `events` (list), `set-baseline CODE LEVEL` (makes the next poll see a "change"), `clear-events`. |

**Reuse:** `MagmaClient.get`, `cache.TTL_*` and `Budget.soft_cap_reached` (`app/magma/`); `as_utc` and `utcnow` (`app/timeutil.py`); `load_fixture` and the settings/client fixtures (`tests/conftest.py`); the `FakeClock` from `tests/test_magma_client.py`, moved into `conftest.py`.

## Tests

`tests/test_volcano_adapter.py`, `tests/test_watcher.py` and `tests/test_simulation.py`, using respx and the fixtures:

- **Adapter:**
  - The level label comes from the status-date text.
  - The recommendation equals MAGMA's text with only tags stripped.
  - `var_outdated` is set when the VAR is older than `since.date`.
  - VEN times: `occurred_at_utc` comes from `iso_datetime`, and the local label from MAGMA's own fields.
  - `ven/:id` is unwrapped from `{success, data}`, and `var/filter`'s flat pagination is handled.
- **Detection:**
  - The first run seeds and creates no events.
  - A level change creates exactly one event, and the next poll creates none.
  - A level decrease is also an event.
  - The same VEN seen twice gives one event.
  - VENs present on the first run create no events.
  - A stale `volcano/list` triggers no detection.
  - Changes to unwatched volcanoes are ignored.
- **Jobs:** job state is written on success and on `MagmaUnavailable`; at the soft cap, every other run is skipped.
- **Simulation:** candidates are listed; a replayed event is always `simulated=True` with a `sim:` key; replaying twice gives two events.
- **API:**
  - `/api/events` filters work.
  - `POST /api/simulation` returns 201, 404 or 503 as appropriate.
  - `/api/health` shows the job states.

## Manual check

How to run the server and the scripts: [how-to-run.md](how-to-run.md).

Run against the live MAGMA API. It costs about 10–20 requests. The examples use `KAR` (Karangetang).

1. In `.env`:
   ```
   WATCH_VOLCANO_CODES=KAR
   ```
2. Run `uv run python scripts/watcher.py run-once` twice. The first run seeds the baselines (0 events) and the second creates 0 events.
3. Run `uv run python scripts/watcher.py set-baseline KAR 1`, then `run-once`. Expect one level-change event with MAGMA's label and recommendation. Run `run-once` again: no new event. Finish with `uv run python scripts/watcher.py clear-events --yes`.
4. Start the server with `WATCHER_ENABLED=true` in `.env`. `/api/health` should show both jobs with `last_run_at` updating every 2 min, and the budget rising by about 2 per cycle for one volcano.
5. In `/docs`:
   - `GET /api/simulation/candidates` with `code` = `KAR`. Copy a `ven_id` from an `"kind": "eruption"` entry.
   - `POST /api/simulation`:
     ```json
     {"kind": "level_change", "code": "KAR"}
     ```
   - `POST /api/simulation`:
     ```json
     {"kind": "eruption", "code": "KAR", "ven_id": "<ven_id>"}
     ```
   - Both should appear in `GET /api/events` with `simulated: true`. Set `simulated` = `true` to see only those.

   From Phase 3 on, log in first and fill `x-requested-with` (see `phase-03-auth.md`).

## Exit

From `docs/backend-phases.md`: with the watcher on against the live API, a replayed event shows in `/api/events`, and `/api/health` shows the expected calls per poll cycle. In addition, `uv run pytest` passes (43 existing tests plus the new ones).

## Close-out

- Fill in Deviations and Result below, and update the index in `plans/README.md`.
- In `docs/feature-map.md`:
  - F1 → In progress (volcano done; landslide and earthquake come in Phase 9).
  - F7 → In progress (volcano done; the other hazards come in Phase 9).
  - B2 → Done.
  - C2 → Done.
- README stays untouched; it is written at the end of development.

## Deviations

- **Added `app/hazards/text.py`** (`to_plain_text`). Plain nh3 stripping glued list items together ("SatuDua"), so block tags and `<br>` become line breaks before stripping, and entities are decoded (`&deg;` → °). Wording is unchanged; only markup and whitespace are touched.
- **An event is still created when the VAR or labels can't be fetched**, flagged `var_missing` or `level_label_missing`, so a detected change is never lost. A 404 on the VAR is treated the same way.
- **Level-change replay uses the newest VAR published on the `since` date**, falling back to the newest VAR overall.
- **Simulated events also get a "SIMULASI: " title prefix**, on top of `simulated=True` and the `sim:` dedupe key.
- **Eruption candidates are listed only when a code is given**, to save one MAGMA call per request.
- **Extra route `GET /api/events/{id}`** returns one event with its raw MAGMA data.
- **Other MAGMA errors map to 502**, besides 404 (`MagmaNotFound`) and 503 (`MagmaUnavailable`).
- **`ven/filter` and `var/filter` dates must be strictly before today**: the live API answers 422 "Date must be before today" for today's date (its docs say "cannot be after today"). VEN searches leave out `end_date`, which still returns today's VENs; a VAR lookup for today falls back to the newest VAR. Found during the manual check.
- **The two jobs are offset by 20 s** so they don't fire in the same second. `/api/health` also shows whether the scheduler is `running`.
- **`tzdata` is an explicit dependency**: `zoneinfo` needs it on Windows.
- **`app/main.py` configures logging** at INFO so detections and watcher start-up show next to uvicorn's own logs.
- **The FakeClock and MAGMA client helpers moved to `tests/conftest.py`**, shared by the Phase 1 and 2 tests.

## Result

- `uv run pytest`: **69 passed** (26 new: 18 in `tests/test_volcano_watcher.py`, 8 in `tests/test_simulation.py`).
- Offline smoke test: the server starts and serves `/api/health` (with the `watcher` section), `/api/events`, `/api/simulation` and `/api/simulation/candidates`.
- Manual check against the live API with `KAR`: **passed** (all five steps).
- Carried forward: watched volcanoes move from `WATCH_VOLCANO_CODES` into `area_config` in Phase 6; landslide and earthquake watchers and replay in Phase 9.
