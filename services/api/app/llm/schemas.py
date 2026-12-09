"""Gemini structured-output schemas built from the hazard config. RescueGrid by InitialCommitSiri."""

from __future__ import annotations

import copy

from app.models import HazardConfig

VULNERABLE = ["child", "elderly", "pregnant", "disabled", "injured", "sick"]


def triage_output_schema(hazard: HazardConfig) -> dict:
    """JSON schema for IntakeAgent output: common triage fields + hazard_fields."""
    hazard_fields = copy.deepcopy(hazard.triage_fields)
    hazard_fields.setdefault("type", "object")
    return {
        "type": "object",
        "properties": {
            "hazard_fields": hazard_fields,
            "people_count": {"type": "integer", "minimum": 0, "description": "Number of people needing help (best estimate)."},
            "vulnerable": {"type": "array", "items": {"type": "string", "enum": VULNERABLE}},
            "severity": {"type": "integer", "minimum": 1, "maximum": 5, "description": "Use the severity rubric."},
            "confidence": {"type": "number", "minimum": 0, "maximum": 1},
            "summary_en": {"type": "string", "description": "One sentence in English."},
            "summary_ur": {"type": "string", "description": "The same sentence in Urdu script."},
        },
        "required": ["hazard_fields", "people_count", "vulnerable", "severity", "confidence", "summary_en", "summary_ur"],
    }


RATIONALE_SCHEMA = {
    "type": "object",
    "properties": {
        "rationale_en": {"type": "string", "description": "One line, English, why this incident has this priority."},
        "rationale_ur": {"type": "string", "description": "The same line in Urdu script."},
    },
    "required": ["rationale_en", "rationale_ur"],
}

SITREP_SCHEMA = {
    "type": "object",
    "properties": {
        "text_en": {"type": "string", "description": "3-5 sentence situation report in English."},
        "text_ur": {"type": "string", "description": "The same report in Urdu script."},
    },
    "required": ["text_en", "text_ur"],
}


def rubric_text(hazard: HazardConfig) -> str:
    return "\n".join(f"  {k}: {v}" for k, v in sorted(hazard.severity_rubric.items()))
