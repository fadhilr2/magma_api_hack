"""Manual MAGMA checks through the app's own client (same .env, database and token store).

Run from the backend folder:

    uv run python scripts/magma.py status                 # token + budget state, no network
    uv run python scripts/magma.py login                  # get a token (or confirm the stored one is reused)
    uv run python scripts/magma.py volcanoes              # volcano/list sorted by level, to pick the demo area
    uv run python scripts/magma.py get volcano/var/SEM    # any endpoint; prints a preview
    uv run python scripts/magma.py get volcano/ven/filter code=SEM start_date=2026-12-10 --ttl 600

Every command except `status` may log in when no token is stored. MAGMA allows
1 successful login per hour per app_id: don't log in from Postman as well.
"""

import argparse
import asyncio
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import get_settings  # noqa: E402
from app.db import create_tables, make_engine  # noqa: E402
from app.magma.client import MagmaClient  # noqa: E402
from app.magma.errors import MagmaError, MagmaUnavailable  # noqa: E402
from app.magma.token_store import next_allowed  # noqa: E402

LEVELS = {1: "I (Normal)", 2: "II (Waspada)", 3: "III (Siaga)", 4: "IV (Awas)"}


def show_state(client: MagmaClient) -> None:
    t = client.tokens.state()
    b = client.budget.state()
    print(f"credentials configured : {t.configured}")
    print(f"token stored           : {t.token_present}")
    print(f"app_id expires         : {t.expired_at}")
    print(f"last successful login  : {t.last_login_at}")
    print(f"next login allowed at  : {next_allowed(t) or 'now'}")
    print(f"failed logins (1 h)    : {t.failed_logins}")
    print(f"last error             : {t.last_error}")
    print(f"budget today (UTC {b.utc_day}): {b.used_today} / soft {b.soft_cap} / hard {b.hard_cap}")


async def run(args) -> int:
    settings = get_settings()
    engine = make_engine(settings)
    create_tables(engine)
    client = MagmaClient(settings, engine)
    try:
        if args.cmd == "status":
            show_state(client)
        elif args.cmd == "login":
            before = client.tokens.state().token_present
            await client.tokens.get_token(client._http)
            print("Reusing the stored token (no login made)." if before else "Logged in; token stored (encrypted).")
            show_state(client)
        elif args.cmd == "volcanoes":
            r = await client.get("volcano/list", ttl=3600, priority=True)
            rows = sorted(r.data, key=lambda v: (-v["ga_status"], v["ga_nama_gapi"]))
            print(f"{'code':5} {'name':22} {'level':14} {'since':11} regency, province")
            for v in rows:
                if args.min_level and v["ga_status"] < args.min_level:
                    continue
                level = LEVELS.get(v["ga_status"], v["ga_status"])
                since = (v.get("since") or {}).get("date", "")
                print(f"{v['ga_code']:5} {v['ga_nama_gapi'][:22]:22} {level:14} {since:11} "
                      f"{v['ga_kab_gapi']}, {v['ga_prov_gapi']}")
            print(_flags(r))
        elif args.cmd == "get":
            params = dict(p.split("=", 1) for p in args.params)
            r = await client.get(args.path, params, ttl=args.ttl, priority=True)
            text = json.dumps(r.data, ensure_ascii=False, indent=2) if not isinstance(r.data, str) else r.data
            print(text[: args.chars] + ("\n... (truncated; use --chars)" if len(text) > args.chars else ""))
            print(_flags(r))
        print(f"\nbudget used today: {client.budget.used_today()}")
        return 0
    except MagmaUnavailable as exc:
        print(f"MAGMA unavailable: {exc.reason}" + (f" (retry at {exc.retry_at})" if exc.retry_at else ""))
        return 2
    except MagmaError as exc:
        print(f"MAGMA error: {type(exc).__name__}: {exc}")
        return 2
    finally:
        await client.aclose()
        engine.dispose()


def _flags(r) -> str:
    return f"\n[fetched_at={r.fetched_at:%Y-%m-%d %H:%M:%S} UTC  from_cache={r.from_cache}  stale={r.stale}]"


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status")
    sub.add_parser("login")
    v = sub.add_parser("volcanoes")
    v.add_argument("--min-level", type=int, default=0)
    g = sub.add_parser("get")
    g.add_argument("path", help="relative path, e.g. volcano/list or public/geohazard/my-location")
    g.add_argument("params", nargs="*", help="query params as key=value")
    g.add_argument("--ttl", type=int, default=None, help="cache seconds (default: no cache)")
    g.add_argument("--chars", type=int, default=2000)
    args = p.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")  # Windows consoles default to cp1252
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    return asyncio.run(run(args))


if __name__ == "__main__":
    sys.exit(main())
