"""CommandAgent (root): orchestrates report -> intake -> verify -> triage -> dispatch, re-plans, sitreps.

RescueGrid by InitialCommitSiri. A custom ADK BaseAgent that runs its sub-agents in
a fixed order. LLM sub-agents (Intake, Triage, Sitrep) parse and explain; Python
tools (verify_location, compute_priority, solve_dispatch) decide. If Gemini is
unavailable the same tree runs with cached/mock outputs.
"""

from __future__ import annotations

import json
import logging
from typing import AsyncGenerator

from google.adk.agents import BaseAgent, LlmAgent
from google.adk.agents.invocation_context import InvocationContext
from google.adk.events import Event, EventActions
from pydantic import ValidationError

from app.agents.dispatch import DispatchAgent
from app.agents.intake import build_intake_agent
from app.agents.sitrep import build_sitrep_agent
from app.agents.triage import build_triage_agent
from app.agents.verify import VerifyAgent
from app.hazards.loader import get_hazard
from app.llm import mock
from app.llm.client import gemini_available, record_failure, record_success
from app.models import Incident, Triage
from app.ops import iso, now, new_id, priority_facts, rescore_all, sitrep_stats
from app.store import get_store

log = logging.getLogger(__name__)


class CommandAgent(BaseAgent):
    intake: LlmAgent
    verify: VerifyAgent
    triage: LlmAgent
    dispatch: DispatchAgent
    sitrep: LlmAgent

    def __init__(self, hazard_id: str):
        hazard = get_hazard(hazard_id)
        intake = build_intake_agent(hazard)
        verify = VerifyAgent(name="VerifyAgent", description="Satellite point-in-polygon + building count.")
        triage = build_triage_agent()
        dispatch = DispatchAgent(name="DispatchAgent", description="OR-Tools vehicle routing re-plan.")
        sitrep = build_sitrep_agent()
        super().__init__(
            name="CommandAgent",
            description="Root orchestrator for RescueGrid: one pipeline run per report, re-plan or sitrep.",
            intake=intake,
            verify=verify,
            triage=triage,
            dispatch=dispatch,
            sitrep=sitrep,
            sub_agents=[intake, verify, triage, dispatch, sitrep],
        )

    def _delta(self, ctx: InvocationContext, **delta) -> Event:
        return Event(author=self.name, invocation_id=ctx.invocation_id, actions=EventActions(state_delta=delta))

    async def _run_llm(self, agent: LlmAgent, ctx: InvocationContext, key: str) -> AsyncGenerator[Event, None]:
        """Run an LLM sub-agent; on any failure open the breaker and let the caller fall back."""
        if not gemini_available():
            return
        try:
            async for ev in agent.run_async(ctx):
                if getattr(ev, "error_code", None):
                    raise RuntimeError(f"{ev.error_code}: {ev.error_message}")
                yield ev
            if ctx.session.state.get(key):
                record_success()
        except Exception as exc:  # bad key, quota, network, schema
            record_failure(exc)

    async def _run_async_impl(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        mode = ctx.session.state.get("mode", "report")
        if mode == "report":
            async for ev in self._report(ctx):
                yield ev
        elif mode == "replan":
            async for ev in self.dispatch.run_async(ctx):
                yield ev
        elif mode == "sitrep":
            async for ev in self._sitrep(ctx):
                yield ev

    async def _report(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        state = ctx.session.state
        hazard = get_hazard(state["hazard"])
        report = state["report"]

        # 1. Intake (Gemini structured output; cache/mock preset or fallback)
        if not state.get("triage"):
            async for ev in self._run_llm(self.intake, ctx, "triage"):
                yield ev
            source = "gemini"
            triage = state.get("triage")
            try:
                triage = Triage.model_validate(triage).model_dump(mode="json") if triage else None
            except ValidationError:
                triage = None
            if not triage:
                text = " ".join(filter(None, [report.get("text"), report.get("transcript")]))
                triage = mock.mock_triage(hazard, text, report.get("media_digest"))
                source = "mock"
            yield self._delta(ctx, triage=triage, triage_source=source)

        # 2. Verify (deterministic tool)
        async for ev in self.verify.run_async(ctx):
            yield ev

        # 3. Priority (deterministic tool) + rationale (Gemini, bilingual)
        incident = {
            "id": report["id"],
            "hazard": hazard.id,
            "created_at": report["created_at"],
            "source": report["source"],
            "media_url": report.get("media_url"),
            "transcript": report.get("transcript"),
            "reporter_text": report.get("text"),
            "location": {"lat": report["lat"], "lng": report["lng"], "source": report["loc_source"]},
            "triage": state["triage"],
            "verification": state["verification"],
            "priority": None,
            "status": "verified",
            "assigned_team": None,
        }
        facts = priority_facts(incident, hazard)
        yield self._delta(ctx, priority_facts=facts, priority_facts_text=json.dumps(facts, ensure_ascii=False))
        async for ev in self._run_llm(self.triage, ctx, "rationale"):
            yield ev
        rationale = state.get("rationale")
        if not (isinstance(rationale, dict) and rationale.get("rationale_en") and rationale.get("rationale_ur")):
            rationale = mock.mock_rationale(facts)
            yield self._delta(ctx, rationale=rationale, rationale_source="mock")
        incident["priority"] = {"score": facts["score"], "rank": 1, **{k: rationale[k] for k in ("rationale_en", "rationale_ur")}}

        # 4. Persist + re-rank everything
        store = get_store()
        store.put("incidents", incident["id"], Incident.model_validate(incident).model_dump(mode="json"))
        rescore_all(store, hazard)
        yield self._delta(ctx, incident_id=incident["id"], trigger=f"new_incident:{incident['id']}")

        # 5. Dispatch (OR-Tools re-plan)
        if not state.get("skip_dispatch"):
            async for ev in self.dispatch.run_async(ctx):
                yield ev

    async def _sitrep(self, ctx: InvocationContext) -> AsyncGenerator[Event, None]:
        hazard = get_hazard(ctx.session.state["hazard"])
        store = get_store()
        stats, top = sitrep_stats(store, hazard)
        facts = {"hazard": hazard.display_name_en, "stats": stats, "top_priorities": top, "plan": store.get_plan()}
        yield self._delta(ctx, sitrep_stats=stats, sitrep_facts_text=json.dumps(facts, ensure_ascii=False, default=str))
        async for ev in self._run_llm(self.sitrep, ctx, "sitrep"):
            yield ev
        text = ctx.session.state.get("sitrep")
        source = "gemini"
        if not (isinstance(text, dict) and text.get("text_en") and text.get("text_ur")):
            text = mock.mock_sitrep(hazard, stats, top)
            source = "mock"
        doc = {"id": new_id("sitrep"), "created_at": iso(now()), "hazard": hazard.id, "text_en": text["text_en"], "text_ur": text["text_ur"], "stats": stats}
        store.put("sitreps", doc["id"], doc)
        yield self._delta(ctx, sitrep_doc=doc, sitrep_source=source)
