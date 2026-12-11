"""Detection state: baselines in ``watch_state`` and idempotent event storage.

- The first run for a volcano seeds a baseline and creates no events, so
  current levels and existing VENs don't look "new".
- A baseline is updated only after the event for the change is stored, so a
  failure never loses a change.
- ``store_event`` relies on the unique ``dedupe_key``: storing twice is a no-op.
"""

from typing import Any

from sqlalchemy.engine import Engine
from sqlalchemy.exc import IntegrityError
from sqlmodel import Session, select

from app.hazards.base import NormalizedEvent
from app.models import Event, WatchState
from app.timeutil import Clock, utcnow


def level_key(code: str) -> str:
    return f"level:{code}"


def ven_baseline_key(code: str) -> str:
    return f"ven-baseline:{code}"


def job_key(name: str) -> str:
    return f"job:{name}"


def level_value(row: dict) -> dict:
    return {"level": int(row["ga_status"]), "since": (row.get("since") or {}).get("date")}


class DetectionStore:
    def __init__(self, engine: Engine, clock: Clock = utcnow):
        self._engine = engine
        self._clock = clock

    # --- watch_state -----------------------------------------------------

    def get(self, key: str) -> Any:
        with Session(self._engine) as s:
            row = s.get(WatchState, key)
            return row.value if row else None

    def set(self, key: str, value: Any) -> None:
        with Session(self._engine) as s:
            row = s.get(WatchState, key)
            if row is None:
                row = WatchState(key=key, value=value, updated_at=self._clock())
            else:
                row.value, row.updated_at = value, self._clock()
            s.add(row)
            s.commit()

    def with_prefix(self, prefix: str) -> dict[str, Any]:
        with Session(self._engine) as s:
            rows = s.exec(select(WatchState).where(WatchState.key.startswith(prefix))).all()
            return {r.key: r.value for r in rows}

    # --- levels ----------------------------------------------------------

    def level_changes(self, rows: list[dict], codes: list[str]) -> tuple[list[tuple[dict, dict]], list[str]]:
        """Compare watched volcanoes with their baselines.

        Returns ``(changes, seeded)``: changes are ``(row, previous_value)``;
        seeded lists codes whose baseline was created now (no event).
        """
        by_code = {r.get("ga_code"): r for r in rows}
        changes, seeded = [], []
        for code in codes:
            row = by_code.get(code)
            if row is None:
                continue
            current, previous = level_value(row), self.get(level_key(code))
            if previous is None:
                self.set(level_key(code), current)
                seeded.append(code)
            elif previous != current:
                changes.append((row, previous))
        return changes, seeded

    def accept_level(self, row: dict) -> None:
        self.set(level_key(row["ga_code"]), level_value(row))

    # --- eruptions -------------------------------------------------------

    def new_vens(self, code: str, items: list[dict]) -> tuple[list[dict], bool]:
        """VEN items not in the baseline and not stored yet. Returns ``(new, seeded)``."""
        baseline = self.get(ven_baseline_key(code))
        ids = [i["id"] for i in items if i.get("id")]
        if baseline is None:
            self.set(ven_baseline_key(code), ids)
            return [], True
        known = set(baseline)
        candidates = [i for i in items if i.get("id") and i["id"] not in known]
        if not candidates:
            return [], False
        keys = [f"ven:{i['id']}" for i in candidates]
        with Session(self._engine) as s:
            stored = set(s.exec(select(Event.dedupe_key).where(Event.dedupe_key.in_(keys))).all())
        return [i for i in candidates if f"ven:{i['id']}" not in stored], False

    # --- events ----------------------------------------------------------

    def store_event(self, ev: NormalizedEvent, dedupe_key: str | None = None) -> Event | None:
        """Insert an event; returns None if one with the same dedupe key exists."""
        row = Event(
            dedupe_key=dedupe_key or ev.dedupe_key,
            hazard=ev.hazard,
            kind=ev.kind,
            subtype=ev.subtype,
            subject_code=ev.subject_code,
            source_id=ev.source_id,
            payload=ev.payload(),
            raw_json=ev.model_dump(mode="json")["raw"],
            simulated=ev.simulated,
            detected_at=self._clock(),
        )
        with Session(self._engine) as s:
            s.add(row)
            try:
                s.commit()
            except IntegrityError:
                s.rollback()
                return None
            s.refresh(row)
            return row
