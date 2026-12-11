"""App factory. Run with: uv run uvicorn app.main:app --workers 1

One worker only: the watcher runs inside this process (docs/backend_architecture.md §1).
"""

from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI

from app.api import routes_health
from app.config import Settings, get_settings
from app.db import create_tables, make_engine
from app.magma.client import MagmaClient


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = make_engine(settings)
        create_tables(engine)
        app.state.engine = engine
        app.state.magma = MagmaClient(settings, engine)

        scheduler = AsyncIOScheduler(job_defaults={"max_instances": 1, "coalesce": True})
        app.state.scheduler = scheduler
        if settings.watcher_enabled:
            # Watcher jobs are registered here from Phase 2.
            scheduler.start()
        try:
            yield
        finally:
            if scheduler.running:
                scheduler.shutdown(wait=False)
            await app.state.magma.aclose()
            engine.dispose()

    app = FastAPI(
        title="Geohazard Warning Relay Assistant",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.include_router(routes_health.router)
    return app


app = create_app()
