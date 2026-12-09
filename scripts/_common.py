"""Shared helpers for scripts/. Makes services/api importable."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
API = ROOT / "services" / "api"
if str(API) not in sys.path:
    sys.path.insert(0, str(API))


def load_seed() -> dict:
    return json.loads((ROOT / "demo" / "seed.json").read_text(encoding="utf-8"))
