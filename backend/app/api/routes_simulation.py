"""Simulation mode (F7): list replayable records and replay one as a simulated event.

Operator only (see app/main.py).
"""

from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Query, Request
from pydantic import BaseModel, Field, model_validator
from sqlmodel import Session

from app.api.routes_drafts import draft_id_for_event
from app.api.routes_events import event_out

router = APIRouter(prefix="/api/simulation", tags=["simulation"])

CODE_PATTERN = "^[A-Za-z]{2,5}$"


class SimulationRequest(BaseModel):
    kind: Literal["level_change", "eruption"]
    code: str = Field(pattern=CODE_PATTERN, description="Volcano code, e.g. SMR")
    ven_id: UUID | None = Field(None, description="Required for kind=eruption")

    @model_validator(mode="after")
    def _ven_needed(self):
        self.code = self.code.upper()
        if self.kind == "eruption" and self.ven_id is None:
            raise ValueError("ven_id is required for kind=eruption")
        return self


@router.get("/candidates")
async def candidates(request: Request, code: str | None = Query(None, pattern=CODE_PATTERN)) -> list[dict]:
    return await request.app.state.simulation.candidates(code.upper() if code else None)


@router.post("", status_code=201)
async def run(request: Request, body: SimulationRequest) -> dict:
    row = await request.app.state.simulation.run(
        body.kind, body.code, str(body.ven_id) if body.ven_id else None
    )
    with Session(request.app.state.engine) as db:
        draft_id = draft_id_for_event(db, row.id)
    return {**event_out(row), "draft_id": draft_id}
