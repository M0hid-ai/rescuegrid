"""SitrepAgent: bilingual situation report from store stats."""

from __future__ import annotations

from google.adk.agents import LlmAgent
from google.genai import types

from app.config import get_settings
from app.llm.schemas import SITREP_SCHEMA


def build_sitrep_agent() -> LlmAgent:
    return LlmAgent(
        name="SitrepAgent",
        description="Writes a short bilingual situation report for commanders.",
        model=get_settings().gemini_model,
        instruction=(
            "You write situation reports for a disaster rescue command centre. Use only the numbers and facts given. "
            "3 to 5 short sentences: overall picture, people at risk, the top priorities and which team is on them, "
            "and one recommended next action. text_ur must be the same report in Urdu script.\n"
            "Facts:\n{sitrep_facts_text}"
        ),
        output_schema=SITREP_SCHEMA,
        output_key="sitrep",
        include_contents="none",
        generate_content_config=types.GenerateContentConfig(temperature=0.3),
    )
