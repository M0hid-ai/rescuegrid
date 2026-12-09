"""Exercise the real ADK LlmAgent path offline.

before_model_callback intercepts each Gemini request (so we can inspect the schema and
the image part) and returns a canned model response, so the whole Intake -> Verify ->
Triage -> Dispatch tree runs through ADK exactly as it would with a live key.
"""

import io
import json

import pytest
from fastapi.testclient import TestClient
from google.adk.models import LlmResponse
from google.adk.runners import InMemoryRunner
from google.genai import types
from PIL import Image

import app.agents.command as command_mod
import app.agents.runner as runner_mod
from app.agents.command import CommandAgent
from app.main import app

TRIAGE = {
    "hazard_fields": {"water_level": "chest", "stranded_on_roof": True, "road_access": "cut_off"},
    "people_count": 5,
    "vulnerable": ["child"],
    "severity": 5,
    "confidence": 0.9,
    "summary_en": "Five people including a child on a roof, chest-deep water.",
    "summary_ur": "پانچ افراد بشمول ایک بچہ چھت پر، پانی سینے تک۔",
}
RATIONALE = {"rationale_en": "Critical: rooftop, child, inside flood.", "rationale_ur": "انتہائی اہم: چھت، بچہ، سیلابی علاقہ۔"}
SITREP = {"text_en": "Five people at risk; Boat-1 assigned.", "text_ur": "پانچ افراد خطرے میں؛ بوٹ-1 روانہ۔"}


@pytest.fixture
def llm_runner(monkeypatch):
    captured: dict = {}

    def fake(payload, name):
        def cb(callback_context, llm_request):
            captured[name] = llm_request
            return LlmResponse(content=types.Content(role="model", parts=[types.Part(text=json.dumps(payload, ensure_ascii=False))]))

        return cb

    agent = CommandAgent("flood")
    agent.intake.before_model_callback = fake(TRIAGE, "intake")
    agent.triage.before_model_callback = fake(RATIONALE, "triage")
    agent.sitrep.before_model_callback = fake(SITREP, "sitrep")
    runner = InMemoryRunner(agent=agent, app_name=runner_mod.APP_NAME)

    monkeypatch.setattr(runner_mod, "get_runner", lambda hazard_id: runner)
    monkeypatch.setattr(command_mod, "gemini_available", lambda: True)
    monkeypatch.setattr(command_mod, "record_failure", lambda exc: (_ for _ in ()).throw(exc))
    return captured


def _png() -> bytes:
    buf = io.BytesIO()
    Image.new("RGB", (32, 24), (10, 80, 160)).save(buf, "PNG")
    return buf.getvalue()


def test_report_goes_through_llm_agents(llm_runner):
    with TestClient(app) as c:
        c.post("/demo/reset", json={"with_incidents": False})
        r = c.post("/report", files={"photo": ("new.png", _png(), "image/png")}, data={"lat": "30.962", "lng": "74.458", "text": "help"})
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["triage_source"] == "gemini"
        inc = body["incident"]
        assert inc["triage"]["summary_ur"] == TRIAGE["summary_ur"]
        assert inc["priority"]["rationale_en"] == RATIONALE["rationale_en"]
        assert inc["assigned_team"] in {"boat-1", "boat-2"}
        assert body["agent_trace"][:2] == ["IntakeAgent", "CommandAgent"] or "IntakeAgent" in body["agent_trace"]

    req = llm_runner["intake"]
    # structured output schema comes from the hazard config
    schema = req.config.response_schema
    assert "water_level" in json.dumps(schema, default=str)
    # the photo reached Gemini as an inline image part; location was not sent as content
    parts = [p for content in req.contents for p in (content.parts or [])]
    assert any(p.inline_data and p.inline_data.mime_type == "image/png" for p in parts)
    # TriageAgent saw only computed facts, not the image
    t_parts = [p for content in llm_runner["triage"].contents for p in (content.parts or [])]
    assert not any(p.inline_data for p in t_parts)
    assert "0." in llm_runner["triage"].config.system_instruction  # the computed score is in the facts


def test_sitrep_goes_through_llm_agent(llm_runner):
    with TestClient(app) as c:
        c.post("/demo/reset", json={"with_incidents": True})
        r = c.post("/sitrep").json()
        assert r["source"] == "gemini"
        assert r["sitrep"]["text_ur"] == SITREP["text_ur"]
        assert r["sitrep"]["stats"]["open"] == 3
