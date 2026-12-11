"""GET /api/health (feature B2).

Shows the MAGMA client's state without making a MAGMA call: token state (never
the token), budget used today, cache, recent outbound calls. Phase 2 adds the
state of each watcher job (B2); Phase 3 puts it behind login.
"""

from fastapi import APIRouter, Request

from app.magma.client import MagmaClient
from app.magma.token_store import next_allowed

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health(request: Request) -> dict:
    settings = request.app.state.settings
    magma: MagmaClient = request.app.state.magma
    token = magma.tokens.state()
    budget = magma.budget.state()
    entries, expired = magma.cache.count()
    scheduler = getattr(request.app.state, "scheduler", None)

    if not token.configured:
        magma_status = "not_configured"
    elif budget.paused_until or (not token.token_present and next_allowed(token)):
        magma_status = "unavailable"
    elif magma.calls and magma.calls[-1].status not in (200, "cache"):
        magma_status = "degraded"  # the most recent call failed or was served stale
    else:
        magma_status = "ok"

    return {
        "status": "ok",
        "watcher": {
            "enabled": settings.watcher_enabled,
            "running": bool(scheduler and scheduler.running),
            "watched_codes": settings.watch_volcano_codes,
            "jobs": request.app.state.watcher.job_states(),
        },
        "magma": {
            "status": magma_status,
            "credentials_configured": token.configured,
            "token": {
                "present": token.token_present,
                "app_id_expires": token.expired_at,
                "last_login_at": token.last_login_at,
                "next_login_allowed_at": next_allowed(token),
                "failed_logins_last_hour": token.failed_logins,
                "last_error": token.last_error,
            },
            "budget": {
                "utc_day": budget.utc_day,
                "used_today": budget.used_today,
                "soft_cap": budget.soft_cap,
                "hard_cap": budget.hard_cap,
                "paused_until": budget.paused_until,
            },
            "cache": {"entries": entries, "expired": expired},
            "last_success_at": magma.last_success_at,
            "last_failure": magma.last_failure,
            "recent_calls": magma.recent_calls(),
        },
    }
