"""What every hazard adapter produces (docs/backend_architecture.md §6).

Adapters turn raw MAGMA responses into a ``NormalizedEvent``; everything above
the adapters (watcher, simulation, drafting) works only with this model.
"""

from datetime import datetime
from typing import Any, Literal, Protocol

from pydantic import BaseModel, Field

Hazard = Literal["volcano", "ground_movement", "earthquake"]


class Point(BaseModel):
    lat: float
    lng: float


class NormalizedEvent(BaseModel):
    dedupe_key: str  # e.g. volcano-level:SMR:3:2026-12-07, ven:<uuid>
    hazard: Hazard
    kind: Literal["early_warning", "follow_up"]  # volcano = early_warning
    subtype: str  # level_change | eruption | landslide | earthquake
    subject_code: str | None = None  # volcano code
    subject_name: str | None = None  # e.g. "Semeru"
    source_id: str  # VEN uuid, level change id, report uuid
    title: str
    occurred_at_utc: datetime
    local_time_label: str  # e.g. "05 Des 2026 12:39 WIB", from MAGMA's own fields where it has them
    level_label: str | None = None  # exactly as MAGMA writes it, e.g. "Level III (Siaga)"
    recommendation: str | None = None  # verbatim, markup stripped only
    description: str | None = None
    location: Point | None = None
    source_url: str | None = None  # human MAGMA page (share.url)
    flags: dict[str, Any] = Field(default_factory=dict)  # var_outdated, var_missing, direction, ...
    simulated: bool = False
    raw: dict[str, Any] = Field(default_factory=dict)  # untouched MAGMA responses

    def payload(self) -> dict[str, Any]:
        """JSON-safe dict for ``event.payload`` (everything except ``raw``)."""
        return self.model_dump(mode="json", exclude={"raw"})


class NoRecommendation(ValueError):
    """A landslide report or earthquake study without a recommendation yet: no draft."""


class HazardAdapter(Protocol):
    hazard: Hazard

    async def replay(self, kind: str, code: str, source_id: str | None = None) -> NormalizedEvent:
        """Build an event from a past MAGMA record, for simulation."""
        ...
