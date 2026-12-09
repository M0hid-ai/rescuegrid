"""Runs the CommandAgent tree through an ADK InMemoryRunner. One session per pipeline run."""

from __future__ import annotations

from functools import lru_cache

from google.adk.runners import InMemoryRunner
from google.genai import types

from app.agents.command import CommandAgent

APP_NAME = "rescuegrid"
USER_ID = "command-centre"



@lru_cache(maxsize=8)
def get_runner(hazard_id: str) -> InMemoryRunner:
    return InMemoryRunner(agent=CommandAgent(hazard_id), app_name=APP_NAME)


async def run_command(hazard_id: str, state: dict, parts: list[types.Part] | None = None) -> dict:
    """Run one CommandAgent invocation and return the final session state."""
    runner = get_runner(hazard_id)
    session = await runner.session_service.create_session(app_name=APP_NAME, user_id=USER_ID, state={"hazard": hazard_id, **state})
    msg_parts = parts or [types.Part(text=f"mode={state.get('mode', 'report')}")]
    message = types.Content(role="user", parts=msg_parts)
    authors: list[str] = []
    async for ev in runner.run_async(user_id=USER_ID, session_id=session.id, new_message=message):
        if ev.author and (not authors or authors[-1] != ev.author):
            authors.append(ev.author)
    final = await runner.session_service.get_session(app_name=APP_NAME, user_id=USER_ID, session_id=session.id)
    out = dict(final.state) if final else {}
    out["_agent_trace"] = authors
    await runner.session_service.delete_session(app_name=APP_NAME, user_id=USER_ID, session_id=session.id)
    return out
