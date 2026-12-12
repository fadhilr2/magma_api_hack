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
    kind: Literal["level_change", "eruption", "landslide", "earthquake"]
    code: str | None = Field(None, pattern=CODE_PATTERN, description="Volcano code, e.g. SMR (volcano kinds)")
    ven_id: UUID | None = Field(None, description="VEN id for kind=eruption (or use source_id)")
    source_id: UUID | None = Field(None, description="VEN, landslide report or earthquake study id")

    @model_validator(mode="after")
    def _ids_needed(self):
        if self.kind in ("level_change", "eruption"):
            if not self.code:
                raise ValueError(f"code is required for kind={self.kind}")
            self.code = self.code.upper()
        self.source_id = self.source_id or self.ven_id
        if self.kind != "level_change" and self.source_id is None:
            raise ValueError(f"source_id is required for kind={self.kind}")
        return self


@router.get("/candidates")
async def candidates(
    request: Request,
    code: str | None = Query(None, pattern=CODE_PATTERN),
    hazard: Literal["volcano", "ground_movement", "earthquake"] = "volcano",
    scope: Literal["area", "all"] = Query("area", description="Landslides: the area's regency or all Indonesia"),
) -> list[dict]:
    sim = request.app.state.simulation
    if hazard == "ground_movement":
        return await sim.ground_movement_candidates(scope)
    if hazard == "earthquake":
        return await sim.earthquake_candidates()
    return await sim.candidates(code.upper() if code else None)


@router.post("", status_code=201)
async def run(request: Request, body: SimulationRequest) -> dict:
    row = await request.app.state.simulation.run(
        body.kind, body.code, str(body.source_id) if body.source_id else None
    )
    with Session(request.app.state.engine) as db:
        draft_id = draft_id_for_event(db, row.id)
    return {**event_out(row), "draft_id": draft_id}
