"""TriageAgent: Python computes the priority score; Gemini writes a bilingual one-line rationale."""

from __future__ import annotations

from google.adk.agents import LlmAgent
from google.genai import types

from app.config import get_settings
from app.llm.schemas import RATIONALE_SCHEMA


def build_triage_agent() -> LlmAgent:
    return LlmAgent(
        name="TriageAgent",
        description="Explains a computed priority score in one line, English and Urdu.",
        model=get_settings().gemini_model,
        instruction=(
            "You explain rescue priorities to a disaster command centre. The score was already computed by a "
            "deterministic formula; do not change or recompute it. Write ONE short line saying why this incident "
            "has this priority, naming the two or three biggest factors. rationale_ur must be the same line in Urdu script.\n"
            "Facts:\n{priority_facts_text}"
        ),
        output_schema=RATIONALE_SCHEMA,
        output_key="rationale",
        include_contents="none",
        generate_content_config=types.GenerateContentConfig(temperature=0.3),
    )
