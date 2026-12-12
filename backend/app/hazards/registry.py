"""All hazard adapters behind one ``replay``, for simulation and rebuild.

``kind`` is the event subtype, which is unique across hazards:
level_change and eruption (volcano), landslide, earthquake.
"""

from app.hazards.base import NormalizedEvent
from app.hazards.earthquake import EarthquakeAdapter
from app.hazards.ground_movement import GroundMovementAdapter
from app.hazards.volcano import VolcanoAdapter
from app.magma.client import MagmaClient
from app.timeutil import Clock, utcnow

KINDS = ("level_change", "eruption", "landslide", "earthquake")


class Adapters:
    def __init__(self, magma: MagmaClient, clock: Clock = utcnow, volcano: VolcanoAdapter | None = None):
        self.magma = magma
        self.volcano = volcano or VolcanoAdapter(magma, clock)
        self.ground_movement = GroundMovementAdapter(magma, clock)
        self.earthquake = EarthquakeAdapter(magma, clock)

    async def replay(self, kind: str, code: str | None = None, source_id: str | None = None) -> NormalizedEvent:
        if kind in ("level_change", "eruption"):
            if not code:
                raise ValueError("volcano replay needs a volcano code")
            return await self.volcano.replay(kind, code, source_id)
        if kind == "landslide":
            return await self.ground_movement.replay(kind, code, source_id)
        if kind == "earthquake":
            return await self.earthquake.replay(kind, code, source_id)
        raise ValueError(f"unknown kind {kind!r}")
