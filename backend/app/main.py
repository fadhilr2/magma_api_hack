"""App factory. Run with: uv run uvicorn app.main:app --workers 1

One worker only: the watcher runs inside this process (docs/backend_architecture.md §1).
"""

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import Depends, FastAPI

from app.api import errors, routes_auth, routes_drafts, routes_events, routes_health, routes_simulation
from app.auth.deps import current_user, require_role, require_xrw
from app.auth.service import AuthService
from app.config import Settings, get_settings
from app.db import create_tables, make_engine
from app.drafting.builder import DraftBuilder
from app.drafting.service import DraftService
from app.magma.client import MagmaClient
from app.simulation.service import SimulationService
from app.watcher.jobs import Watcher, register_jobs
from app.workflow.service import WorkflowService

log = logging.getLogger("app")
# uvicorn only configures its own loggers; show ours (detections, watcher) too.
logging.basicConfig(level=logging.INFO, format="%(levelname)s:     %(name)s: %(message)s")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        engine = make_engine(settings)
        create_tables(engine)
        app.state.engine = engine
        auth = AuthService(engine, settings)
        auth.seed_users()
        app.state.auth = auth
        magma = MagmaClient(settings, engine)
        builder = DraftBuilder(settings)
        drafts = DraftService(engine, builder)
        watcher = Watcher(settings, magma, engine, drafts=drafts)
        app.state.magma = magma
        app.state.drafts = drafts
        app.state.watcher = watcher
        app.state.simulation = SimulationService(watcher.adapter, engine, drafts=drafts)
        app.state.workflow = WorkflowService(engine, builder, watcher.adapter, watcher.store)

        scheduler = AsyncIOScheduler(job_defaults={"max_instances": 1, "coalesce": True})
        app.state.scheduler = scheduler
        if settings.watcher_enabled and settings.watch_volcano_codes:
            register_jobs(scheduler, watcher)
            scheduler.start()
            log.info("Watcher started for %s", ", ".join(settings.watch_volcano_codes))
        elif settings.watcher_enabled:
            log.warning("WATCHER_ENABLED is true but WATCH_VOLCANO_CODES is empty; watcher not started")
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
    errors.install(app)
    # Every console route needs a session; state-changing calls also need
    # X-Requested-With (docs/backend_architecture.md §12, §13).
    any_user = [Depends(require_xrw), Depends(current_user)]
    operator = [Depends(require_xrw), Depends(require_role("operator"))]
    app.include_router(routes_auth.router)
    app.include_router(routes_health.router, dependencies=any_user)
    app.include_router(routes_events.router, dependencies=any_user)
    app.include_router(routes_drafts.router, dependencies=any_user)
    app.include_router(routes_simulation.router, dependencies=operator)
    return app


app = create_app()
