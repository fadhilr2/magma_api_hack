"""App factory. Run with: uv run uvicorn app.main:app --workers 1

One worker only: the watcher runs inside this process (docs/backend_architecture.md §1).
"""

import logging
from contextlib import asynccontextmanager

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import Depends, FastAPI

from app import frontend, security_headers
from app.api import (
    errors,
    routes_auth,
    routes_config,
    routes_drafts,
    routes_events,
    routes_health,
    routes_simulation,
    routes_villages,
)
from app.auth.deps import current_user, require_role, require_xrw
from app.auth.service import AuthService
from app.config import Settings, get_settings
from app.db import create_tables, make_engine
from app.dissemination.service import ReceiptService
from app.drafting.builder import DraftBuilder
from app.drafting.service import DraftService
from app.drafting.verification import VerificationService
from app.localise.area import AreaService
from app.localise.service import VillageService
from app.localise.wilayah import WilayahClient
from app.magma.client import MagmaClient
from app.public import routes as public_routes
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
        app.state.simulation = SimulationService(watcher.adapters, engine, drafts=drafts)
        app.state.workflow = WorkflowService(engine, builder, watcher.adapters, watcher.store)
        app.state.area = AreaService(engine, magma, settings)
        app.state.villages = VillageService(engine, magma)
        app.state.wilayah = WilayahClient()
        app.state.receipts = ReceiptService(engine, settings.public_base_url)
        app.state.verification = VerificationService(magma)
        app.state.receipt_limiter = public_routes.RateLimiter()

        scheduler = AsyncIOScheduler(job_defaults={"max_instances": 1, "coalesce": True})
        app.state.scheduler = scheduler
        if settings.watcher_enabled:
            # Codes are read on every run, so a saved area setup applies at the next poll.
            register_jobs(scheduler, watcher)
            scheduler.start()
            codes = watcher.codes
            if codes:
                log.info("Watcher started for %s", ", ".join(codes))
            else:
                log.warning("Watcher started with no volcano codes; set them with PUT /api/config/area")
        try:
            yield
        finally:
            if scheduler.running:
                scheduler.shutdown(wait=False)
            await app.state.magma.aclose()
            await app.state.wilayah.aclose()
            engine.dispose()

    app = FastAPI(
        title="Geohazard Warning Relay Assistant",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    errors.install(app)
    security_headers.install(app, https=settings.session_cookie_secure)
    # Every console route needs a session; state-changing calls also need
    # X-Requested-With (docs/backend_architecture.md §12, §13).
    any_user = [Depends(require_xrw), Depends(current_user)]
    operator = [Depends(require_xrw), Depends(require_role("operator"))]
    app.include_router(routes_auth.router)
    app.include_router(routes_health.router, dependencies=any_user)
    app.include_router(routes_events.router, dependencies=any_user)
    app.include_router(routes_drafts.router, dependencies=any_user)
    app.include_router(routes_simulation.router, dependencies=operator)
    app.include_router(routes_config.router, dependencies=any_user)  # PUT checks operator itself
    app.include_router(routes_villages.router, dependencies=any_user)  # changes check operator
    # Village receipt pages: no login; the random code is the key (docs/backend_architecture.md §10).
    app.include_router(public_routes.router)
    # Last: the console's catch-all must not shadow any route above.
    if frontend.install(app, settings.frontend_dist):
        log.info("Serving the console from %s", settings.frontend_dist)
    return app


app = create_app()
