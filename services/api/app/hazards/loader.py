"""Hazard config loader. RescueGrid by InitialCommitSiri.

Reads shared/hazards/*.yaml and validates each against the HazardConfig model
(generated from shared/schemas/hazard.schema.json).
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import yaml

from app.config import get_settings
from app.models import HazardConfig


def hazards_dir() -> Path:
    return get_settings().root / "shared" / "hazards"


@lru_cache(maxsize=16)
def get_hazard(hazard_id: str) -> HazardConfig:
    path = hazards_dir() / f"{hazard_id}.yaml"
    if not path.is_file():
        raise KeyError(f"Unknown hazard '{hazard_id}'")
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    return HazardConfig.model_validate(data)


def list_hazards() -> list[HazardConfig]:
    out = []
    for p in sorted(hazards_dir().glob("*.yaml")):
        out.append(get_hazard(p.stem))
    # live hazards first
    return sorted(out, key=lambda h: (h.status != "live", h.id))


def active_hazard() -> HazardConfig:
    return get_hazard(get_settings().hazard)
