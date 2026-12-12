"""Map MAGMA client errors to HTTP responses for the console API."""

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.hazards.base import NoRecommendation
from app.localise.area import AreaInvalid
from app.localise.service import VillageNotFound
from app.magma.errors import MagmaError, MagmaNotFound, MagmaUnavailable
from app.workflow.service import WorkflowError


def install(app: FastAPI) -> None:
    @app.exception_handler(WorkflowError)
    async def _workflow(_: Request, exc: WorkflowError):
        return JSONResponse(status_code=exc.status_code, content={"detail": str(exc)})

    @app.exception_handler(NoRecommendation)
    async def _no_recommendation(_: Request, exc: NoRecommendation):
        return JSONResponse(status_code=409, content={"detail": str(exc)})

    @app.exception_handler(AreaInvalid)
    async def _area_invalid(_: Request, exc: AreaInvalid):
        return JSONResponse(status_code=422, content={"detail": str(exc)})

    @app.exception_handler(VillageNotFound)
    async def _village_not_found(_: Request, exc: VillageNotFound):
        return JSONResponse(status_code=404, content={"detail": "Village not found"})

    @app.exception_handler(MagmaNotFound)
    async def _not_found(_: Request, exc: MagmaNotFound):
        return JSONResponse(status_code=404, content={"detail": f"Not found in MAGMA: {exc}"})

    @app.exception_handler(MagmaUnavailable)
    async def _unavailable(_: Request, exc: MagmaUnavailable):
        body = {"detail": f"MAGMA unavailable: {exc.reason}"}
        if exc.retry_at:
            body["retry_at"] = exc.retry_at.isoformat()
        return JSONResponse(status_code=503, content=body)

    @app.exception_handler(MagmaError)
    async def _other(_: Request, exc: MagmaError):
        return JSONResponse(status_code=502, content={"detail": f"MAGMA error: {exc}"})
