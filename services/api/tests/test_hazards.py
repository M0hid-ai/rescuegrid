import json
from pathlib import Path

import jsonschema
import yaml

from app.hazards.loader import list_hazards
from app.llm.mock import mock_triage
from app.models import Triage

ROOT = Path(__file__).resolve().parents[3]


def test_all_hazards_validate_against_json_schema():
    schema = json.loads((ROOT / "shared/schemas/hazard.schema.json").read_text(encoding="utf-8"))
    for p in (ROOT / "shared/hazards").glob("*.yaml"):
        jsonschema.validate(yaml.safe_load(p.read_text(encoding="utf-8")), schema)


def test_exactly_one_live_hazard_is_flood():
    live = [h.id for h in list_hazards() if h.status == "live"]
    assert live == ["flood"]


def test_mock_triage_valid_for_every_hazard():
    for h in list_hazards():
        t = mock_triage(h, "12 log chhat par hain, bachay aur zakhmi", None)
        Triage.model_validate(t)
        for k in h.triage_fields.get("required", []):
            assert k in t["hazard_fields"]


def test_mock_triage_understands_roman_urdu():
    flood = next(h for h in list_hazards() if h.id == "flood")
    t = mock_triage(flood, "hum chhat par hain, 6 log, bachay saath hain", None)
    assert t["people_count"] == 6
    assert t["hazard_fields"]["water_level"] == "roof"
    assert t["hazard_fields"]["stranded_on_roof"] is True
    assert "child" in t["vulnerable"]
    assert t["severity"] == 5


def test_no_flood_hardcoding_in_core():
    core = ROOT / "services/api/app"
    allowed = {"config.py"}  # default HAZARD env value
    for p in core.rglob("*.py"):
        if p.parent.name == "models" or p.name in allowed:
            continue
        assert "flood" not in p.read_text(encoding="utf-8").lower().replace("flood_extent", ""), p
