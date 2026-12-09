"""Core deterministic operations: access rules, scoring/ranking, re-planning, stats.

RescueGrid by InitialCommitSiri. "The LLM parses and explains; Python decides."
Everything here is hazard-agnostic and driven by the HazardConfig.
"""

from __future__ import annotations

import os
import threading
import uuid
from datetime import datetime, timedelta, timezone

from app.models import HazardConfig, Incident, Team
from app.solver.dispatch import SolverIncident, SolverTeam, solve_dispatch
from app.store.base import Store
from app.tools.geo import get_layer
from app.tools.priority import compute_priority

OPEN_STATUSES = {"new", "verified", "assigned", "en_route", "on_scene"}
_replan_lock = threading.Lock()


def now() -> datetime:
    return datetime.now(timezone.utc)


def iso(dt: datetime) -> str:
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def parse_iso(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


def new_id(prefix: str) -> str:
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def minutes_waiting(inc: dict, at: datetime | None = None) -> float:
    at = at or now()
    try:
        return max(0.0, (at - parse_iso(inc["created_at"])).total_seconds() / 60.0)
    except (KeyError, ValueError):
        return 0.0


def required_access(inc: dict, hazard: HazardConfig) -> tuple[list[str], str | None]:
    """Skills required to serve an incident (union over matching access rules) + forced travel mode."""
    verification = inc.get("verification") or {}
    inside = bool(verification.get("satellite_confirmed"))
    fields = ((inc.get("triage") or {}).get("hazard_fields")) or {}
    skills: set[str] = set()
    mode: str | None = None
    for rule in hazard.access_rules:
        when = rule.when.value if hasattr(rule.when, "value") else rule.when
        hit = (
            when == "always"
            or (when == "inside_extent" and inside)
            or (when == "outside_extent" and not inside)
            or (when == "hazard_field_equals" and rule.field is not None and fields.get(rule.field) == rule.equals)
        )
        if hit:
            skills.update(rule.require_skills)
            if rule.travel_mode is not None:
                mode = rule.travel_mode.value if hasattr(rule.travel_mode, "value") else rule.travel_mode
    return sorted(skills), mode


def priority_facts(inc: dict, hazard: HazardConfig, at: datetime | None = None) -> dict:
    tri = inc.get("triage") or {}
    ver = inc.get("verification") or {}
    waiting = minutes_waiting(inc, at)
    pb = compute_priority(
        severity=int(tri.get("severity", 1)),
        people_count=int(tri.get("people_count", 0)),
        vulnerable_count=len(tri.get("vulnerable", [])),
        minutes_waiting=waiting,
        satellite_confirmed=bool(ver.get("satellite_confirmed")),
        weights=hazard.priority_weights,
    )
    return {
        "score": pb.score,
        "terms": pb.as_dict()["terms"],
        "severity": int(tri.get("severity", 1)),
        "people_count": int(tri.get("people_count", 0)),
        "vulnerable": list(tri.get("vulnerable", [])),
        "minutes_waiting": round(waiting, 1),
        "satellite_confirmed": bool(ver.get("satellite_confirmed")),
        "buildings_nearby": int(ver.get("buildings_nearby", 0)),
        "summary_en": tri.get("summary_en", ""),
    }


def rescore_all(store: Store, hazard: HazardConfig) -> list[dict]:
    """Recompute score (minutes_waiting changes over time) and dense ranks for open incidents."""
    at = now()
    incidents = [i for i in store.list("incidents") if i.get("hazard") == hazard.id]
    open_incs = [i for i in incidents if i.get("status") in OPEN_STATUSES and i.get("triage")]
    for inc in open_incs:
        facts = priority_facts(inc, hazard, at)
        pr = inc.get("priority") or {"rationale_en": "", "rationale_ur": "", "rank": 1}
        pr["score"] = facts["score"]
        inc["priority"] = pr
    open_incs.sort(key=lambda i: (-i["priority"]["score"], i["created_at"]))
    for rank, inc in enumerate(open_incs, start=1):
        inc["priority"]["rank"] = rank
        store.put("incidents", inc["id"], Incident.model_validate(inc).model_dump(mode="json"))
    return open_incs


def replan(store: Store, hazard: HazardConfig, trigger: str, time_limit_s: float | None = None) -> dict:
    """Run the OR-Tools solver over available teams and unlocked open incidents."""
    with _replan_lock:
        rescore_all(store, hazard)
        layer = get_layer(hazard.id)
        teams = [t for t in store.list("teams")]
        avail = [t for t in teams if t.get("status") == "available"]
        busy_ids = {t["id"] for t in teams if t.get("status") in {"en_route", "on_scene"}}
        incidents = [i for i in store.list("incidents") if i.get("hazard") == hazard.id]
        open_incs = [i for i in incidents if i.get("status") in OPEN_STATUSES and i.get("triage")]
        locked = [i for i in open_incs if i.get("assigned_team") in busy_ids]
        candidates = [i for i in open_incs if i not in locked]

        s_inc = []
        for inc in candidates:
            skills, _mode = required_access(inc, hazard)
            loc = inc["location"]
            s_inc.append(
                SolverIncident(
                    id=inc["id"],
                    lat=loc["lat"],
                    lng=loc["lng"],
                    people=int(inc["triage"].get("people_count", 1)),
                    priority=float((inc.get("priority") or {}).get("score", 0.0)),
                    required_skills=skills,
                    inside_extent=layer.inside_extent(loc["lat"], loc["lng"]),
                )
            )
        s_team = [
            SolverTeam(id=t["id"], lat=t["location"]["lat"], lng=t["location"]["lng"], capacity=int(t["capacity"]), skills=list(t["skills"]))
            for t in avail
        ]
        speeds = hazard.travel_speeds_kmh or {}
        limit = time_limit_s if time_limit_s is not None else float(os.getenv("SOLVER_TIME_LIMIT_S", "2"))
        sol = solve_dispatch(s_inc, s_team, speeds_kmh=speeds, time_limit_s=limit)

        prev = store.get_plan() or {"plan_version": 0}
        version = int(prev.get("plan_version", 0)) + 1
        created = iso(now())

        assigned_to: dict[str, str] = {}
        new_assignments: dict[str, dict] = {}
        for r in sol.routes:
            for st in r.stops:
                assigned_to[st.incident_id] = r.team_id
            new_assignments[r.team_id] = {
                "id": r.team_id,
                "team_id": r.team_id,
                "stops": [
                    {"incident_id": st.incident_id, "eta_min": round(st.eta_min, 1), "travel_mode": st.travel_mode, "lat": st.lat, "lng": st.lng}
                    for st in r.stops
                ],
                "route_polyline": None,
                "path": r.path,
                "created_at": created,
                "plan_version": version,
            }

        changed_teams: list[str] = []
        for t in avail:
            old = store.get("assignments", t["id"])
            new = new_assignments.get(t["id"])
            old_stops = [s["incident_id"] for s in (old or {}).get("stops", [])]
            new_stops = [s["incident_id"] for s in (new or {}).get("stops", [])]
            if old_stops != new_stops:
                changed_teams.append(t["id"])
            if new:
                store.put("assignments", t["id"], new)
            elif old:
                store.delete("assignments", t["id"])

        for inc in candidates:
            team_id = assigned_to.get(inc["id"])
            inc["assigned_team"] = team_id
            inc["status"] = "assigned" if team_id else ("verified" if inc.get("verification") else "new")
            store.put("incidents", inc["id"], inc)

        plan = {
            "plan_version": version,
            "updated_at": created,
            "hazard": hazard.id,
            "unassigned": sol.unassigned,
            "trigger": trigger,
            "objective": float(sol.objective) if sol.objective is not None else None,
        }
        store.set_plan(plan)
        return {**plan, "changed_teams": changed_teams, "matrix_source": sol.matrix_source, "status": sol.status}


def sitrep_stats(store: Store, hazard: HazardConfig) -> tuple[dict, list[dict]]:
    incs = [i for i in store.list("incidents") if i.get("hazard") == hazard.id]
    open_incs = [i for i in incs if i.get("status") in OPEN_STATUSES]
    stats = {
        "open": len(open_incs),
        "assigned": sum(1 for i in open_incs if i.get("assigned_team")),
        "resolved": sum(1 for i in incs if i.get("status") == "resolved"),
        "people_at_risk": sum(int((i.get("triage") or {}).get("people_count", 0)) for i in open_incs),
    }
    top = sorted(
        [i for i in open_incs if i.get("priority")], key=lambda i: i["priority"].get("rank", 99)
    )[:3]
    top_brief = [
        {
            "rank": i["priority"]["rank"],
            "score": i["priority"]["score"],
            "summary_en": (i.get("triage") or {}).get("summary_en", ""),
            "assigned_team": i.get("assigned_team"),
            "satellite_confirmed": (i.get("verification") or {}).get("satellite_confirmed", False),
        }
        for i in top
    ]
    return stats, top_brief


def seed_teams(store: Store, seed: dict) -> None:
    store.put_many("teams", [Team.model_validate(t).model_dump(mode="json") for t in seed["teams"]])


def reset_to_seed(store: Store, seed: dict) -> None:
    store.clear()
    seed_teams(store, seed)
    store.set_plan({"plan_version": 0, "updated_at": iso(now()), "hazard": seed["hazard"], "unassigned": [], "trigger": "reset", "objective": None})


def created_minutes_ago(minutes: float) -> str:
    return iso(now() - timedelta(minutes=minutes))
