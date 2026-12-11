"""SQLModel tables (docs/backend_architecture.md §7).

Tables are added phase by phase, each with the feature that needs it
(see docs/backend-phases.md). Datetimes are stored as UTC; SQLite drops the
time zone, so read them through ``app.timeutil.as_utc``.
"""

from datetime import datetime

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
