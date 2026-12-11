"""UTC helpers. A ``Clock`` is any callable returning an aware UTC datetime (swapped in tests)."""

from collections.abc import Callable
from datetime import UTC, date, datetime, time
from zoneinfo import ZoneInfo

Clock = Callable[[], datetime]


def utcnow() -> datetime:
    return datetime.now(UTC)


def as_utc(dt: datetime | None) -> datetime | None:
    """SQLite returns naive datetimes; we only ever store UTC."""
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


# --- Local time labels (drafts show times in the volcano's own zone) --------

MONTHS_ID = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
TZ_LABELS = {"Asia/Jakarta": "WIB", "Asia/Makassar": "WITA", "Asia/Jayapura": "WIT"}
LABEL_TZ = {label: name for name, label in TZ_LABELS.items()}


def format_date_id(d: date) -> str:
    """date(2026, 12, 7) → "07 Des 2026"."""
    return f"{d.day:02d} {MONTHS_ID[d.month - 1]} {d.year}"


def format_local(dt_utc: datetime, tz_name: str) -> str:
    """UTC datetime → "05 Des 2026 12:39 WIB" in the given IANA zone."""
    local = dt_utc.astimezone(ZoneInfo(tz_name))
    return f"{format_date_id(local.date())} {local:%H:%M} {TZ_LABELS.get(tz_name, tz_name)}"


def local_midnight_utc(d: date, tz_name: str) -> datetime:
    """Start of a local calendar day, in UTC."""
    return datetime.combine(d, time(0, 0), tzinfo=ZoneInfo(tz_name)).astimezone(UTC)
