"""Area setup (B5) and MAGMA reference lists for its dropdowns.

Reading: any logged-in role. Saving the area: operator. The desa list comes
from emsifa, not MAGMA (app/localise/wilayah.py).
"""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Path, Query, Request
from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.auth.deps import require_role
from app.auth.service import CurrentUser
from app.localise.wilayah import SOURCE, WilayahUnavailable

router = APIRouter(prefix="/api", tags=["area"])

Operator = Annotated[CurrentUser, Depends(require_role("operator"))]


class AreaRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    province_id: str = Field(min_length=1, max_length=10, description="From GET /api/ref/provinces, e.g. \"33\"")
    city_id: str = Field(min_length=1, max_length=10,
                         description="From GET /api/ref/provinces/{id}/cities, e.g. \"3308\"")
    volcano_codes: list[str] = Field(max_length=20, description="From GET /api/ref/volcanoes, e.g. [\"MER\"]")
    eq_radius_km: float | None = Field(None, gt=0, le=500)
    pusdalops_contact: str | None = Field(None, max_length=200)

    @field_validator("volcano_codes")
    @classmethod
    def _codes(cls, v: list[str]) -> list[str]:
        out = [c.strip().upper() for c in v if c.strip()]
        for c in out:
            if not c.isalnum() or len(c) > 5:
                raise ValueError(f"invalid volcano code {c!r}")
        return out


@router.get("/config/area")
def get_area(request: Request) -> dict:
    return request.app.state.area.get()


@router.put("/config/area")
async def put_area(request: Request, body: AreaRequest, user: Operator) -> dict:
    return await request.app.state.area.save(body.model_dump(), user.id)


@router.get("/ref/provinces")
async def provinces(request: Request) -> list[dict]:
    return await request.app.state.area.provinces()


@router.get("/ref/provinces/{province_id}/cities")
async def cities(request: Request, province_id: Annotated[str, Path(pattern=r"^\d{1,4}$")]) -> list[dict]:
    return await request.app.state.area.cities(province_id)


@router.get("/ref/cities/{city_id}/districts")
async def districts(request: Request, city_id: Annotated[str, Path(pattern=r"^\d{1,6}$")]) -> list[dict]:
    return await request.app.state.area.districts(city_id)


@router.get("/ref/desa")
async def desa(
    request: Request,
    province_id: Annotated[str, Query(pattern=r"^\d{1,4}$")],
    city_name: Annotated[str, Query(min_length=1, max_length=100)],
    kecamatan: Annotated[str, Query(min_length=1, max_length=100)],
) -> dict:
    """Desa of a kecamatan with their centre points, from emsifa (MAGMA has no desa list)."""
    try:
        villages = await request.app.state.wilayah.villages(province_id, city_name, kecamatan)
    except WilayahUnavailable:
        raise HTTPException(503, "Daftar desa tidak tersedia saat ini; isi nama dan koordinat secara manual.") from None
    return {"villages": villages, "source": SOURCE}


@router.get("/ref/volcanoes")
async def volcanoes(request: Request) -> list[dict]:
    return await request.app.state.area.volcanoes()
