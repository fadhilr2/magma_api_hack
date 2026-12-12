"""Village posts (F4). Reading: any logged-in role. Changes: operator."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.auth.deps import require_role
from app.auth.service import CurrentUser
from app.localise.service import LAT_RANGE, LNG_RANGE

router = APIRouter(prefix="/api", tags=["villages"])

Operator = Annotated[CurrentUser, Depends(require_role("operator"))]

Lat = Annotated[float, Field(ge=LAT_RANGE[0], le=LAT_RANGE[1], description="Latitude, Indonesia only")]
Lng = Annotated[float, Field(ge=LNG_RANGE[0], le=LNG_RANGE[1], description="Longitude, Indonesia only")]


class VillageCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=100)
    kecamatan: str = Field("", max_length=100)
    lat: Lat
    lng: Lng
    contact_label: str = Field("", max_length=100, description="A role, e.g. \"Kasi Trantib\"; no phone number")


class VillageUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = Field(None, min_length=1, max_length=100)
    kecamatan: str | None = Field(None, max_length=100)
    lat: Lat | None = None
    lng: Lng | None = None
    contact_label: str | None = Field(None, max_length=100)


@router.get("/villages")
def list_villages(request: Request, include_inactive: bool = False) -> list[dict]:
    return request.app.state.villages.list(include_inactive)


@router.post("/villages", status_code=201)
async def create_village(request: Request, body: VillageCreate, _: Operator) -> dict:
    return await request.app.state.villages.create(body.model_dump())


@router.put("/villages/{village_id}")
async def update_village(request: Request, village_id: int, body: VillageUpdate, _: Operator) -> dict:
    return await request.app.state.villages.update(village_id, body.model_dump(exclude_none=True))


@router.delete("/villages/{village_id}")
def delete_village(request: Request, village_id: int, _: Operator) -> dict:
    """Deactivates the village (kept for receipts already sent); new drafts leave it out."""
    return request.app.state.villages.deactivate(village_id)


@router.post("/villages/{village_id}/refresh-zones")
async def refresh_zones(request: Request, village_id: int, _: Operator) -> dict:
    return await request.app.state.villages.refresh_zones(village_id)
