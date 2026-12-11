"""GET /api/health. Phase 1 extends it with token state, budget and stale flags."""

from fastapi import APIRouter, Request

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health")
def health(request: Request) -> dict:
    settings = request.app.state.settings
    return {
        "status": "ok",
        "magma_credentials_configured": settings.magma_credentials_configured,
        "watcher_enabled": settings.watcher_enabled,
    }
