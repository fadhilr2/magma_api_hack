"""Console accounts (same .env and database as the app).

Run from the backend folder:

    uv run python scripts/users.py list      # accounts and their active sessions
    uv run python scripts/users.py reseed    # reset both accounts to the .env passwords, ending their sessions

The app creates missing accounts on start but never overwrites existing ones:
use `reseed` after changing SEED_*_PASSWORD in .env.
"""

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sqlmodel import Session, func, select  # noqa: E402

from app.auth.service import AuthService  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.db import create_tables, make_engine  # noqa: E402
from app.models import User, UserSession  # noqa: E402
from app.timeutil import utcnow  # noqa: E402


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="accounts and their active sessions")
    sub.add_parser("reseed", help="reset both accounts to the .env passwords and end their sessions")
    args = parser.parse_args()

    settings = get_settings()
    engine = make_engine(settings)
    create_tables(engine)
    auth = AuthService(engine, settings)

    if args.cmd == "list":
        with Session(engine) as db:
            users = db.exec(select(User).order_by(User.id)).all()
            if not users:
                print("No accounts yet. Set SEED_*_PASSWORD in .env and start the server (or run reseed).")
            for u in users:
                active = db.exec(select(func.count()).select_from(UserSession).where(
                    UserSession.user_id == u.id, UserSession.expires_at > utcnow())).one()
                print(f"{u.username:<16} {u.role:<12} {u.display_name:<14} active sessions: {active}")
    elif args.cmd == "reseed":
        changed = auth.reseed()
        missing = [name for _, name, pw in auth.seed_accounts() if not pw]
        if changed:
            print("Password reset from .env, sessions ended: " + ", ".join(changed))
        if missing:
            print("No password in .env, skipped: " + ", ".join(missing))
    engine.dispose()
    return 0


if __name__ == "__main__":
    sys.exit(main())
