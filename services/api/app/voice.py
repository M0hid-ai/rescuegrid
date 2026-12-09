"""Gemini Live voice intake: ephemeral tokens + the create_incident function declaration.

RescueGrid by InitialCommitSiri. The browser connects straight to Gemini Live with a
short-lived, single-use token that is locked to our model, system instruction and tool,
so the API key never leaves the backend.
"""

from __future__ import annotations

import copy
from datetime import timedelta

from app.config import get_settings
from app.llm.schemas import VULNERABLE
from app.models import HazardConfig
from app.ops import iso, now


def system_instruction(hazard: HazardConfig) -> str:
    q_en = "\n".join(f"- {q}" for q in (hazard.voice_questions_en or []))
    q_ur = "\n".join(f"- {q}" for q in (hazard.voice_questions_ur or []))
    return (
        f"You are RescueGrid's emergency intake voice for a {hazard.display_name_en} ({hazard.display_name_ur}).\n"
        "Speak calmly, warmly and briefly. Reply in the caller's language: Urdu, English, or a mix.\n"
        "Ask one short question at a time. Confirm: location (nearest village or landmark), number of people, "
        "injuries, vulnerable people (children, elderly, pregnant, disabled), and the hazard details below.\n"
        f"Questions (English):\n{q_en}\nQuestions (Urdu):\n{q_ur}\n"
        "As soon as you know the number of people and the hazard details (or after at most 6 questions), "
        "call create_incident exactly once with your best estimates, then tell the caller help is being arranged, "
        "to stay where they are, and to keep the phone on. Never promise an arrival time. Never give medical advice "
        "beyond basic safety (move to higher ground, stay away from electric wires)."
    )


def create_incident_declaration(hazard: HazardConfig) -> dict:
    hazard_fields = copy.deepcopy(hazard.triage_fields)
    hazard_fields.setdefault("type", "object")
    return {
        "name": "create_incident",
        "description": "Create a rescue incident from what the caller said. Call once when the key facts are known.",
        "parameters_json_schema": {
            "type": "object",
            "properties": {
                "hazard_fields": hazard_fields,
                "people_count": {"type": "integer", "minimum": 0},
                "vulnerable": {"type": "array", "items": {"type": "string", "enum": VULNERABLE}},
                "severity": {"type": "integer", "minimum": 1, "maximum": 5},
                "location_description": {"type": "string", "description": "Village / landmark the caller named."},
                "summary_en": {"type": "string"},
                "summary_ur": {"type": "string", "description": "Same summary in Urdu script."},
            },
            "required": ["hazard_fields", "people_count", "vulnerable", "severity", "summary_en", "summary_ur"],
        },
    }


def live_config(hazard: HazardConfig) -> dict:
    return {
        "response_modalities": ["AUDIO"],
        "system_instruction": system_instruction(hazard),
        "tools": [{"function_declarations": [create_incident_declaration(hazard)]}],
        "input_audio_transcription": {},
        "output_audio_transcription": {},
    }


def create_live_token(hazard: HazardConfig) -> dict:
    """Mint a single-use ephemeral token locked to our Live model + config."""
    from google import genai

    s = get_settings()
    client = genai.Client(api_key=s.gemini_api_key, http_options={"api_version": "v1alpha"})
    expire = now() + timedelta(minutes=30)
    token = client.auth_tokens.create(
        config={
            "uses": 1,
            "expire_time": expire,
            "new_session_expire_time": now() + timedelta(minutes=2),
            "live_connect_constraints": {"model": s.gemini_live_model, "config": live_config(hazard)},
            "http_options": {"api_version": "v1alpha"},
        }
    )
    return {"token": token.name, "model": s.gemini_live_model, "expires_at": iso(expire), "mode": "ephemeral"}
