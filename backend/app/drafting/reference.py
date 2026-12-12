"""Sourced reference text for drafts: level tasks, response by zone, glossary.

The YAML files in ``reference/`` are transcribed word for word from cited
sources (see each file's header). This module only loads, validates and looks
them up; it never rewords them.
"""

import re
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel, field_validator

REFERENCE_DIR = Path(__file__).resolve().parent / "reference"
LEVELS = (1, 2, 3, 4)
_ROMAN = {"I": 1, "II": 2, "III": 3, "IV": 4}
_LEVEL_RE = re.compile(r"\bLevel\s+(IV|III|II|I|[1-4])\b", re.IGNORECASE)


class _Tasks(BaseModel):
    term: str
    tasks: list[str]


class LevelTasks(BaseModel):
    source: dict[str, Any]
    levels: dict[int, _Tasks]

    @field_validator("levels")
    @classmethod
    def _all_levels(cls, v):
        assert set(v) == set(LEVELS), "level_tasks.yaml needs levels 1-4"
        return v


class _Andreastuti(BaseModel):
    original: str
    terjemahan: str


class _Bnpb(BaseModel):
    level: str
    respon_masyarakat: str
    keterangan: str


class _Response(BaseModel):
    andreastuti: _Andreastuti
    bnpb: _Bnpb


class ResponseByZone(BaseModel):
    sources: dict[str, dict[str, Any]]
    levels: dict[int, _Response]

    @field_validator("levels")
    @classmethod
    def _all_levels(cls, v):
        assert set(v) == set(LEVELS), "response_by_zone.yaml needs levels 1-4"
        return v


class Term(BaseModel):
    term: str
    definition: str
    source: str
    patterns: list[str]
    level: int | None = None


class Glossary(BaseModel):
    sources: dict[str, dict[str, Any]]
    terms: list[Term]

    @field_validator("terms")
    @classmethod
    def _known_sources(cls, v, info):
        known = set(info.data.get("sources") or {})
        for t in v:
            assert t.source in known, f"glossary term {t.term!r} cites unknown source {t.source!r}"
            for p in t.patterns:
                re.compile(p)
        return v


class Reference(BaseModel):
    level_tasks: LevelTasks
    response_by_zone: ResponseByZone
    glossary: Glossary


def _load(name: str) -> dict:
    return yaml.safe_load((REFERENCE_DIR / name).read_text(encoding="utf-8"))


@lru_cache
def reference() -> Reference:
    return Reference(
        level_tasks=_load("level_tasks.yaml"),
        response_by_zone=_load("response_by_zone.yaml"),
        glossary=_load("glossary.yaml"),
    )


def level_from_label(label: str | None) -> int | None:
    """MAGMA's own label ("Level III (Siaga)") → 3; None if it has no level."""
    m = _LEVEL_RE.search(label or "")
    if not m:
        return None
    g = m.group(1).upper()
    return int(g) if g.isdigit() else _ROMAN[g]


def tasks(level: int | None) -> dict | None:
    """Pusdalops tasks for a level, with their source."""
    if level not in LEVELS:
        return None
    ref = reference().level_tasks
    entry = ref.levels[level]
    return {"term": entry.term, "items": list(entry.tasks), "source": ref.source}


def responses(level: int | None) -> dict | None:
    """Expected community response for a level, per zone (translated, labelled) and overall."""
    if level not in LEVELS:
        return None
    ref = reference().response_by_zone
    entry = ref.levels[level]
    a, b = ref.sources["andreastuti"], ref.sources["bnpb"]
    return {
        "by_zone": {
            "terjemahan": entry.andreastuti.terjemahan,
            "original": entry.andreastuti.original,
            "translation_label": a["translation_label"],
            "source": {k: v for k, v in a.items() if k != "translation_label"},
        },
        "overall": {**entry.bnpb.model_dump(), "source": b},
    }


def glossary_for(texts: list[str | None], level: int | None) -> list[dict]:
    """Terms that appear in the texts, plus the draft's own level term, in file order."""
    ref = reference().glossary
    joined = "\n".join(t for t in texts if t)
    out = []
    for t in ref.terms:
        if (t.level is not None and t.level == level) or any(re.search(p, joined) for p in t.patterns):
            src = ref.sources[t.source]
            out.append({"term": t.term, "definition": t.definition,
                        "source": f"{src['citation']}, {src['table']}"})
    return out
