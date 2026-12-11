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

Needs `WATCH_VOLCANO_CODES` in `.env`.

```sh
uv run python scripts/watcher.py run-once             # run both watcher jobs once
uv run python scripts/watcher.py state                # baselines and last job runs
uv run python scripts/watcher.py events               # stored events, newest first
uv run python scripts/watcher.py set-baseline SMR 1   # pretend SMR was at level 1, so the next run sees a change
uv run python scripts/watcher.py clear-events --yes   # delete all events (dev database only)
```

Stop the server before using these if its watcher is on (`WATCHER_ENABLED=true`), so the two don't poll at the same time.

## Help

Add `--help` to any script to list its commands, e.g. `uv run python scripts/watcher.py --help`.
