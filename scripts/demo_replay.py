"""Replay the 3-minute demo against a running RescueGrid API (rehearsal / smoke test).

RescueGrid by InitialCommitSiri.
Usage:  python scripts/demo_replay.py [--api http://localhost:8080] [--fast]
Open /command in a browser while this runs and narrate along with docs/DEMO_SCRIPT.md.
Exit code is non-zero if any step fails, so it doubles as a post-deploy smoke test.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import httpx

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser()
    ap.add_argument("--api", default="http://localhost:8080")
    ap.add_argument("--fast", action="store_true", help="no pauses (CI / smoke test)")
    args = ap.parse_args()
    seed = json.loads((ROOT / "demo" / "seed.json").read_text(encoding="utf-8"))
    c = httpx.Client(base_url=args.api.rstrip("/"), timeout=60)

    def pause(s: float, what: str) -> None:
        print(f"   … {what}")
        if not args.fast:
            time.sleep(s)

    def step(n: int, title: str) -> None:
        print(f"\n[{n}] {title}")

    def plan() -> dict:
        return c.get("/state").json()["plan"]

    try:
        step(0, "Health")
        h = c.get("/health").json()
        print(f"   store={h['store']} gemini={'live' if h['gemini']['available'] else 'mock/cache'} satellite={h['satellite_layer']} routes={'api' if h['routes_api'] else 'haversine'}")

        step(1, "Reset demo: 3 photo reports, dispatched")
        r = c.post("/demo/reset", json={"with_incidents": True}).json()
        assert r["ok"] and len(r["incidents"]) == 3
        p = plan()
        assert p["unassigned"] == [], p
        print(f"   plan v{p['plan_version']}  unassigned={p['unassigned']}")
        pause(20, "narrate the map: flood extent, buildings at risk, ranked list, boat route")

        step(2, "Live voice call: school roof, 12 people (Gemini Live -> create_incident)")
        v = seed["replay_incidents"][0]
        body = {"lat": v["location"]["lat"], "lng": v["location"]["lng"], "transcript": v["transcript"], **v["triage"]}
        r = c.post("/voice/incident", json=body).json()
        inc = r["incident"]
        print(f"   {inc['id']} rank #{inc['priority']['rank']} score {inc['priority']['score']:.2f} satellite={inc['verification']['satellite_confirmed']} team={inc['assigned_team']}")
        print(f"   agents: {' -> '.join(r['agent_trace'])}")
        print(f"   plan v{r['plan']['plan_version']}  trigger={r['plan']['trigger']}")
        assert inc["assigned_team"], "critical voice incident should be assigned"
        pause(15, "point at the new #1 pin and the plan badge flash")

        step(3, "Boat-1 marks en route")
        r = c.post("/teams/boat-1/status", json={"status": "en_route"}).json()
        print(f"   plan v{r['plan']['plan_version']}  unassigned={r['plan'].get('unassigned')}")
        pause(10, "team phone: stops, Navigate, status")

        step(4, "Situation report")
        r = c.post("/sitrep").json()
        print(f"   [{r['source']}] {r['sitrep']['text_en'][:160]}…")
        print(f"   UR: {r['sitrep']['text_ur'][:80]}…")

        step(5, "Final state")
        s = c.get("/state").json()
        for i in s["incidents"]:
            print(f"   #{i['priority']['rank']:<2} {i['status']:<9} {str(i['assigned_team']):<9} {i['triage']['summary_en'][:70]}")
        print("\nOK: demo replay complete")
        return 0
    except (httpx.HTTPError, AssertionError, KeyError) as exc:
        print(f"\nFAIL: {type(exc).__name__}: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
