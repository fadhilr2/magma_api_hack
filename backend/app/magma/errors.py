"""Typed errors raised by the MAGMA client. Nothing here ever contains the token."""

from datetime import datetime


class MagmaError(Exception):
    """Base class."""


class MagmaNotFound(MagmaError):
    """MAGMA answered 404 for this record."""


class MagmaUnavailable(MagmaError):
    """MAGMA cannot be used right now. ``retry_at`` says when it may work again, if known."""

    def __init__(self, reason: str, retry_at: datetime | None = None):
        super().__init__(reason)
        self.reason = reason
        self.retry_at = retry_at


class MagmaRateLimited(MagmaUnavailable):
    """MAGMA answered 429, or we are still waiting out its Retry-After."""


class MagmaBudgetExceeded(MagmaUnavailable):
    """Our own daily cap is reached for this kind of call."""


class MagmaAuthError(MagmaUnavailable):
    """Credentials missing, rejected (401) or the app_id is disabled/expired (403)."""
