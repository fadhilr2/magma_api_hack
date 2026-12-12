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


# --- Phase 3: login and roles (B4) ----------------------------------------


class User(SQLModel, table=True):
    """A console account. Seeded from env on start (operator, coordinator)."""

    __tablename__ = "user"

    id: int | None = Field(default=None, primary_key=True)
    username: str = Field(unique=True, index=True)
    display_name: str
    role: str  # operator | coordinator
    password_hash: str  # argon2
    created_at: datetime


class UserSession(SQLModel, table=True):
    """Server-side session. ``id`` is the SHA-256 of the cookie token, never the token itself."""

    __tablename__ = "session"

    id: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    created_at: datetime
    expires_at: datetime


# --- Phase 4: drafts (F3) ----------------------------------------------------


class Draft(SQLModel, table=True):
    """One message draft per event (eruption bursts attach to the open draft).

    ``locked_json`` is filled only by the builder from MAGMA data and is never
    writable through the API; ``editable_json`` is the operator's part.
    """

    __tablename__ = "draft"

    id: int | None = Field(default=None, primary_key=True)
    event_id: int = Field(foreign_key="event.id", index=True)  # the event that opened it
    subject_code: str | None = Field(default=None, index=True)
    hazard: str
    subtype: str
    simulated: bool = False
    status: str = Field(default="draft", index=True)  # draft | submitted | returned | approved | sent
    version: int = 1
    locked_json: dict = Field(sa_column=Column(JSON, nullable=False))
    editable_json: dict = Field(sa_column=Column(JSON, nullable=False))
    outputs_json: dict | None = Field(default=None, sa_column=Column(JSON, nullable=True))
    created_at: datetime
    updated_at: datetime
    # Phase 5: workflow (F5). Nullable, so existing databases gain them on start (app/db.py).
    approved_version: int | None = None
    approved_by: int | None = Field(default=None, foreign_key="user.id")
    approved_at: datetime | None = None
    sent_at: datetime | None = None
    sent_by: int | None = Field(default=None, foreign_key="user.id")
    new_data_note: str | None = None  # "Data baru tersedia: draf #N"


class DraftEvent(SQLModel, table=True):
    """Events behind a draft: the one that opened it and any VEN attached later."""

    __tablename__ = "draft_event"

    draft_id: int = Field(foreign_key="draft.id", primary_key=True)
    event_id: int = Field(foreign_key="event.id", primary_key=True)


# --- Phase 5: workflow (F5) ----------------------------------------------------


class DraftLog(SQLModel, table=True):
    """Audit trail: every action on a draft. ``user_id`` is null for system actions."""

    __tablename__ = "draft_log"

    id: int | None = Field(default=None, primary_key=True)
    draft_id: int = Field(foreign_key="draft.id", index=True)
    user_id: int | None = Field(default=None, foreign_key="user.id")
    action: str  # created | attached | new_data | edit | submit | approve | return | send | rebuild
    from_status: str | None = None
    to_status: str | None = None
    version: int  # draft version after the action
    note: str | None = None
    at: datetime


# --- Phase 6: area setup (B5) and villages (F4) -------------------------------


class AreaConfig(SQLModel, table=True):
    """One row (id=1): the deployment's regency and watched volcano(es).

    Until the operator saves it, the watcher falls back to WATCH_VOLCANO_CODES.
    """

    __tablename__ = "area_config"

    id: int = Field(default=1, primary_key=True)
    province_id: str | None = None
    province_name: str | None = None
    city_id: str | None = None
    city_name: str | None = None
    volcano_codes: list = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    eq_radius_km: float = 50.0  # used by the earthquake sweep (Phase 9)
    pusdalops_contact: str = ""  # default for each new draft's contact line
    updated_at: datetime
    updated_by: int | None = Field(default=None, foreign_key="user.id")


class Village(SQLModel, table=True):
    """A village post. Hazard zones come from MAGMA's ``my-location`` when it is saved.

    Never deleted (receipts in Phase 7 point at it): ``active`` is set false instead.
    """

    __tablename__ = "village"

    id: int | None = Field(default=None, primary_key=True)
    name: str
    kecamatan: str = ""
    lat: float
    lng: float
    contact_label: str = ""  # e.g. "Kasi Trantib"; no phone numbers needed
    zones_json: dict | None = Field(default=None, sa_column=Column(JSON, nullable=True))  # parsed
    zones_fetched_at: datetime | None = None
    zones_error: str | None = None  # last lookup failure; cleared on success
    active: bool = Field(default=True, index=True)
    created_at: datetime
    updated_at: datetime


# --- Phase 7: receipts (F6) -----------------------------------------------------


class Dissemination(SQLModel, table=True):
    """One village's copy of a sent draft: its link code, frozen message and receipt."""

    __tablename__ = "dissemination"

    id: int | None = Field(default=None, primary_key=True)
    draft_id: int = Field(foreign_key="draft.id", index=True)
    village_id: int = Field(foreign_key="village.id", index=True)
    village_name: str  # as it was when sent
    code: str = Field(unique=True, index=True)  # secrets.token_urlsafe(8): the link /r/<code>
    body: str  # the message this village sees, frozen at approval
    sent_at: datetime
    opened_at: datetime | None = None  # first open only
    confirmed_at: datetime | None = None  # first "Diterima" only
    confirmer_note: str | None = None
