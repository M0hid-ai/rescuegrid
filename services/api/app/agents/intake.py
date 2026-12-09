"""IntakeAgent: Gemini multimodal triage with structured output from the hazard schema.

RescueGrid by InitialCommitSiri. Never infers location from image content.
"""

from __future__ import annotations

from google.adk.agents import LlmAgent
from google.genai import types

from app.config import get_settings
from app.llm.schemas import rubric_text, triage_output_schema
from app.models import HazardConfig


def intake_instruction(hazard: HazardConfig) -> str:
    return (
        f"You are the intake officer of RescueGrid, a disaster rescue command centre. Hazard: {hazard.display_name_en}.\n"
        "You receive one emergency report: a photo, a voice note, and/or text in English, Urdu or roman Urdu.\n"
        "Extract only what the report shows or says. Do NOT guess or mention the location; location comes from GPS/EXIF/manual pin.\n"
        f"Hints: {hazard.intake_hints_en or 'none'}\n"
        "Severity rubric (1-5):\n"
        f"{rubric_text(hazard)}\n"
        "people_count is the number of people needing help (best estimate, at least 1 if anyone is visible or mentioned).\n"
        "vulnerable lists categories present (child, elderly, pregnant, disabled, injured, sick); empty if none.\n"
        "confidence is 0-1 for how sure you are overall.\n"
        "summary_en is one plain sentence; summary_ur is the same sentence in Urdu script.\n"
        "Reply with JSON only."
    )


def build_intake_agent(hazard: HazardConfig) -> LlmAgent:
    return LlmAgent(
        name="IntakeAgent",
        description="Parses a photo/voice/text emergency report into structured triage fields.",
        model=get_settings().gemini_model,
        instruction=intake_instruction(hazard),
        output_schema=triage_output_schema(hazard),
        output_key="triage",
        include_contents="default",
        generate_content_config=types.GenerateContentConfig(temperature=0.2),
    )
