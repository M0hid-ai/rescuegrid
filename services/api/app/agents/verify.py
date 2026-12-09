"""VerifyAgent: deterministic satellite check (no LLM). Calls the verify_location tool."""

from __future__ import annotations

from typing import AsyncGenerator

from google.adk.agents import BaseAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions

from app.tools.geo import verify_location


class VerifyAgent(BaseAgent):
    """Point-in-polygon on the hazard extent (shapely STRtree) + building count."""

    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        report = ctx.session.state["report"]
        result = verify_location(report["lat"], report["lng"], ctx.session.state["hazard"])
        yield Event(author=self.name, invocation_id=ctx.invocation_id, actions=EventActions(state_delta={"verification": result}))
