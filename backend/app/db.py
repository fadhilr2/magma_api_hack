"""SQLite engine (WAL), table creation and sessions."""

import logging
from collections.abc import Iterator

from sqlalchemy import event, inspect
from sqlalchemy.engine import Engine
from sqlmodel import Session, SQLModel, create_engine

from app.config import Settings

log = logging.getLogger("app.db")


def make_engine(settings: Settings) -> Engine:
    db_file = settings.database_file
    db_file.parent.mkdir(parents=True, exist_ok=True)
    engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )

    @event.listens_for(engine, "connect")
    def _sqlite_pragmas(dbapi_conn, _record) -> None:
        cur = dbapi_conn.cursor()
        cur.execute("PRAGMA journal_mode=WAL")
        cur.execute("PRAGMA foreign_keys=ON")
        cur.execute("PRAGMA busy_timeout=5000")
        cur.close()

    return engine


def create_tables(engine: Engine) -> None:
    import app.models  # noqa: F401  (registers tables on SQLModel.metadata)

    SQLModel.metadata.create_all(engine)
    add_missing_columns(engine)


def add_missing_columns(engine: Engine) -> list[str]:
    """Add model columns missing from existing tables (``create_all`` never alters a table).

    No migrations tool for the MVP: later phases only add nullable or defaulted
    columns, which SQLite can add in place, so existing data (drafts, the MAGMA
    token) is kept. Returns ``table.column`` for each column added.
    """
    added = []
    insp = inspect(engine)
    with engine.begin() as conn:
        for table in SQLModel.metadata.sorted_tables:
            if not insp.has_table(table.name):
                continue
            existing = {c["name"] for c in insp.get_columns(table.name)}
            for col in table.columns:
                if col.name in existing:
                    continue
                if not col.nullable and col.server_default is None:
                    raise RuntimeError(
                        f"Column {table.name}.{col.name} is NOT NULL without a server default; "
                        "recreate the database or add it by hand"
                    )
                ddl = f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {col.type.compile(engine.dialect)}'
                if col.server_default is not None:
                    ddl += f" DEFAULT {col.server_default.arg}"
                conn.exec_driver_sql(ddl)
                added.append(f"{table.name}.{col.name}")
    if added:
        log.info("Added columns to existing tables: %s", ", ".join(added))
    return added


def session_scope(engine: Engine) -> Iterator[Session]:
    with Session(engine) as session:
        yield session
