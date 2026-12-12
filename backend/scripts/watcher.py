"""Manual checks for the watcher (Phase 2), using the app's own client, database and token.

Run from the backend folder:

    uv run python scripts/watcher.py run-once             # run both watcher jobs once
    uv run python scripts/watcher.py state                # baselines and last job runs
    uv run python scripts/watcher.py events               # stored events, newest first
    uv run python scripts/watcher.py set-baseline SMR 1   # pretend SMR was at level 1, so the next run sees a change
    uv run python scripts/watcher.py clear-events --yes   # delete all events (dev database only)

Watched volcanoes come from the saved area (PUT /api/config/area), or from
WATCH_VOLCANO_CODES in .env until the area is first saved.
"""

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlmodel import Session, delete, select  # noqa: E402

from app.config import get_settings  # noqa: E402
from app.db import create_tables, make_engine  # noqa: E402
from app.magma.client import MagmaClient  # noqa: E402
from app.models import Event  # noqa: E402
from app.timeutil import as_utc  # noqa: E402
from app.watcher.detect import level_key  # noqa: E402
from app.watcher.jobs import Watcher  # noqa: E402


async def run(args) -> int:
    settings = get_settings()
    engine = make_engine(settings)
    create_tables(engine)
    magma = MagmaClient(settings, engine)
    watcher = Watcher(settings, magma, engine)
    try:
        if args.cmd == "run-once":
            codes = watcher.codes
            if not codes:
                print("No volcano codes: save the area (PUT /api/config/area) or set WATCH_VOLCANO_CODES")
                return 1
            print(f"Watching: {', '.join(codes)}")
            levels = await watcher.poll_volcano_levels()
            vens = await watcher.poll_eruptions()
            print(f"Events created: {levels} level change(s), {vens} eruption notice(s)")
            for name, state in watcher.job_states().items():
                print(f"  {name}: ok={state['ok']} events={state['events_created']} "
                      f"note={state.get('note')} error={state.get('error')}")
            print(f"Budget used today: {magma.budget.used_today()}")
        elif args.cmd == "state":
            print(f"Watched codes: {watcher.codes or '(none)'}")
            for key, value in sorted(watcher.store.with_prefix("").items()):
                if key.startswith("ven-baseline:"):
                    value = f"{len(value)} VEN id(s) seen at first run"
                print(f"  {key}: {json.dumps(value, ensure_ascii=False) if not isinstance(value, str) else value}")
        elif args.cmd == "events":
            with Session(engine) as s:
                rows = s.exec(select(Event).order_by(Event.id.desc()).limit(args.limit)).all()
            if not rows:
                print("No events.")
            for e in rows:
                p = e.payload
                sim = " [SIMULASI]" if e.simulated else ""
                print(f"#{e.id}{sim} {as_utc(e.detected_at):%Y-%m-%d %H:%M} UTC  {e.subtype}  {p.get('title')}")
                print(f"    level: {p.get('level_label')}   time: {p.get('local_time_label')}")
                rec = (p.get("recommendation") or "").replace("\n", " ")
                print(f"    recommendation: {rec[:160]}{'...' if len(rec) > 160 else ''}")
                print(f"    flags: {json.dumps(p.get('flags'), ensure_ascii=False)}")
                print(f"    source: {p.get('source_url')}")
        elif args.cmd == "set-baseline":
            code = args.code.upper()
            current = watcher.store.get(level_key(code)) or {}
            watcher.store.set(level_key(code), {"level": args.level, "since": current.get("since")})
            print(f"Baseline for {code} set to level {args.level}; the next run will detect a change "
                  f"(a real, non-simulated event for the volcano's current level).")
        elif args.cmd == "clear-events":
            if not args.yes:
                print("This deletes every event in the database. Re-run with --yes.")
                return 1
            with Session(engine) as s:
                n = s.exec(delete(Event)).rowcount
                s.commit()
            print(f"Deleted {n} event(s).")
        return 0
    finally:
        await magma.aclose()
        engine.dispose()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("run-once")
    sub.add_parser("state")
    e = sub.add_parser("events")
    e.add_argument("--limit", type=int, default=20)
    b = sub.add_parser("set-baseline")
    b.add_argument("code")
    b.add_argument("level", type=int, choices=[1, 2, 3, 4])
    c = sub.add_parser("clear-events")
    c.add_argument("--yes", action="store_true")
    args = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    return asyncio.run(run(args))


if __name__ == "__main__":
    sys.exit(main())
