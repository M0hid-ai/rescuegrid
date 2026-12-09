"""Gemini Live config must be accepted by the google-genai SDK types (no network)."""

from datetime import datetime, timedelta, timezone

from google.genai import types

from app.hazards.loader import list_hazards
from app.voice import create_incident_declaration, live_config, system_instruction


def test_live_config_validates_for_every_hazard():
    for h in list_hazards():
        cfg = types.LiveConnectConfig.model_validate(live_config(h))
        assert cfg.tools and cfg.tools[0].function_declarations[0].name == "create_incident"
        assert cfg.input_audio_transcription is not None


def test_auth_token_config_shape():
    h = list_hazards()[0]
    now = datetime.now(timezone.utc)
    cfg = types.CreateAuthTokenConfig.model_validate(
        {
            "uses": 1,
            "expire_time": now + timedelta(minutes=30),
            "new_session_expire_time": now + timedelta(minutes=2),
            "live_connect_constraints": {"model": "gemini-live-model", "config": live_config(h)},
            "http_options": {"api_version": "v1alpha"},
        }
    )
    assert cfg.live_connect_constraints.model == "gemini-live-model"


def test_declaration_requires_hazard_fields_and_bilingual_summary():
    h = next(x for x in list_hazards() if x.status == "live")
    decl = create_incident_declaration(h)
    req = decl["parameters_json_schema"]["required"]
    assert {"hazard_fields", "people_count", "summary_en", "summary_ur"} <= set(req)
    props = decl["parameters_json_schema"]["properties"]["hazard_fields"]["properties"]
    assert set(h.triage_fields["properties"]) == set(props)


def test_system_instruction_is_bilingual():
    h = next(x for x in list_hazards() if x.status == "live")
    s = system_instruction(h)
    assert "create_incident" in s and h.display_name_ur in s
