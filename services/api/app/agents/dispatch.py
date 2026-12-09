"""DispatchAgent: deterministic OR-Tools re-plan (no LLM). Calls the solve_dispatch tool via ops.replan."""

from __future__ import annotations

import asyncio
from typing import AsyncGenerator

from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions

from app.hazards.loader import get_hazard
from app.ops import replan
from app.store import get_store


class DispatchAgent(BaseAgent):
    """Assigns available teams to open incidents and increments plan_version."""

    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        hazard = get_hazard(ctx.session.state["hazard"])
        trigger = ctx.session.state.get("trigger", "dispatch")
        # OR-Tools runs for ~2 s; keep the event loop free for polling and other requests.
        plan = await asyncio.to_thread(replan, get_store(), hazard, trigger)
        yield Event(author=self.name, invocation_id=ctx.invocation_id, actions=EventActions(state_delta={"plan": plan}))
