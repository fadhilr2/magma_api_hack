"""SQLModel tables (docs/backend_architecture.md §7).

Tables are added phase by phase, each with the feature that needs it
(see docs/backend-phases.md). Datetimes are stored as UTC; SQLite drops the
time zone, so read them through ``app.timeutil.as_utc``.
"""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Column
from sqlmodel import Field, SQLModel

# --- Phase 1: MAGMA client (B1) -------------------------------------------


class MagmaToken(SQLModel, table=True):
    """One row (id=1): the stored MAGMA token and the login guard state."""

    __tablename__ = "magma_token"

    id: int = Field(default=1, primary_key=True)
    token_enc: str | None = None  # Fernet-encrypted with a key derived from APP_SECRET
    expired_at: str | None = None  # app_id expiry date as MAGMA returns it
    last_login_at: datetime | None = None  # last *successful* login
    failed_logins: int = 0
    failed_window_start: datetime | None = None
    login_blocked_until: datetime | None = None  # from a login 429 Retry-After
    last_error: str | None = None


class MagmaCache(SQLModel, table=True):
    __tablename__ = "magma_cache"

    key: str = Field(primary_key=True)  # path + sorted query
    body: str
    is_json: bool = True
    fetched_at: datetime
    ttl_s: int


class MagmaUsage(SQLModel, table=True):
    """Requests counted against the app_id's daily budget, per UTC day."""

    __tablename__ = "magma_usage"

    utc_day: str = Field(primary_key=True)  # YYYY-MM-DD
    count: int = 0


# --- Phase 2: watcher (F1) and simulation (F7) ------------------------------


class WatchState(SQLModel, table=True):
    """Detection baselines (``level:SMR``, ``ven-baseline:SMR``) and job states (``job:<name>``)."""

    __tablename__ = "watch_state"

    key: str = Field(primary_key=True)
    value: Any = Field(sa_column=Column(JSON, nullable=False))
    updated_at: datetime


class Event(SQLModel, table=True):
    """A detected (or simulated) MAGMA event. ``raw_json`` keeps MAGMA's data untouched as proof."""

    __tablename__ = "event"

    id: int | None = Field(default=None, primary_key=True)
    dedupe_key: str = Field(unique=True, index=True)
    hazard: str  # volcano | ground_movement | earthquake
    kind: str  # early_warning | follow_up
    subtype: str  # level_change | eruption | landslide | earthquake
    subject_code: str | None = Field(default=None, index=True)  # volcano code, for Phase 4 drafts
    source_id: str
    payload: dict = Field(sa_column=Column(JSON, nullable=False))  # NormalizedEvent without raw
    raw_json: dict = Field(sa_column=Column(JSON, nullable=False))
    simulated: bool = False
    detected_at: datetime
