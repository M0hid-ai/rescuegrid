"""End to end: 3 demo photos -> /report -> /dispatch -> 3 assignments (offline, cached triage)."""

import json
from pathlib import Path

import jsonschema
from fastapi.testclient import TestClient

from app.main import app

ROOT = Path(__file__).resolve().parents[3]
SEED = json.loads((ROOT / "demo/seed.json").read_text(encoding="utf-8"))


def schema(name):
    return json.loads((ROOT / f"shared/schemas/{name}.schema.json").read_text(encoding="utf-8"))


def test_three_photos_to_three_assignments():
    with TestClient(app) as c:
        assert c.post("/demo/reset", json={"with_incidents": False}).status_code == 200
        ids = []
        for d in SEED["demo_incidents"]:
            with open(ROOT / d["photo"], "rb") as f:
                # no lat/lng: location must come from EXIF
                r = c.post("/report", files={"photo": (Path(d["photo"]).name, f, "image/jpeg")}, data={"text": d["reporter_text"]})
            assert r.status_code == 200, r.text
            body = r.json()
            assert body["triage_source"] == "cache"
            inc = body["incident"]
            assert inc["location"]["source"] == "exif"
            assert abs(inc["location"]["lat"] - d["location"]["lat"]) < 1e-4
            assert {"VerifyAgent", "CommandAgent", "DispatchAgent"} - set(body["agent_trace"]) == set()
            ids.append(inc["id"])

        r = c.post("/dispatch", json={})
        assert r.status_code == 200
        plan = r.json()["plan"]
        assert plan["unassigned"] == []
        stops = [s["incident_id"] for a in r.json()["assignments"] for s in a["stops"]]
        assert sorted(stops) == sorted(ids)

        state = c.get("/state").json()
        assert len(state["assignments"]) >= 2
        for inc in state["incidents"]:
            jsonschema.validate(inc, schema("incident"))
            assert inc["status"] == "assigned"
        for t in state["teams"]:
            jsonschema.validate(t, schema("team"))
        for a in state["assignments"]:
            jsonschema.validate(a, schema("assignment"))
        jsonschema.validate(state["plan"], schema("plan"))

        # inside-extent incidents must be served by a boat team
        boats = {t["id"] for t in state["teams"] if "boat" in t["skills"]}
        for inc in state["incidents"]:
            if inc["verification"]["satellite_confirmed"]:
                assert inc["assigned_team"] in boats


def test_replan_on_new_voice_incident_and_team_status():
    with TestClient(app) as c:
        c.post("/demo/reset", json={"with_incidents": True})
        v0 = c.get("/state").json()["plan"]["plan_version"]
        d = SEED["replay_incidents"][0]
        r = c.post("/voice/incident", json={"lat": d["location"]["lat"], "lng": d["location"]["lng"], "transcript": d["transcript"], **d["triage"]})
        assert r.status_code == 200
        assert r.json()["plan"]["plan_version"] == v0 + 1
        assert r.json()["incident"]["source"] == "voice"
        assert r.json()["incident"]["assigned_team"] in {"boat-1", "boat-2"}  # critical case gets a boat

        r = c.post("/teams/rescue-1/status", json={"status": "en_route"})
        assert r.status_code == 200
        assert r.json()["plan"]["plan_version"] == v0 + 2

        r = c.post("/sitrep")
        sit = r.json()["sitrep"]
        jsonschema.validate(sit, schema("sitrep"))
        assert sit["text_ur"]


def test_report_requires_location_and_content():
    with TestClient(app) as c:
        assert c.post("/report", data={"text": "help"}).status_code == 422
        assert c.post("/report", data={"lat": "31.0", "lng": "74.4"}).status_code == 422
        r = c.post("/report", data={"text": "5 log kamar tak pani", "lat": "30.962", "lng": "74.458"})
        assert r.status_code == 200
        assert r.json()["triage_source"] == "mock"
        assert r.json()["incident"]["location"]["source"] == "gps"


def test_health_and_hazards():
    with TestClient(app) as c:
        h = c.get("/health").json()
        assert h["ok"] and h["store"] == "memory"
        hz = c.get("/hazards").json()
        assert [x["id"] for x in hz][0] == "flood"
        assert c.get("/geo/flood/extent").json()["features"]
        assert c.post("/voice/token").json()["mode"] == "unavailable"


def test_voice_note_fallback_runs_pipeline():
    with TestClient(app) as c:
        c.post("/demo/reset", json={"with_incidents": False})
        r = c.post(
            "/voice/note",
            files={"audio": ("note.webm", b"\x1a\x45\xdf\xa3" + b"\x00" * 64, "audio/webm")},
            data={"lat": "30.962", "lng": "74.458", "transcript": "chhat par 4 log, bachay"},
        )
        assert r.status_code == 200, r.text
        inc = r.json()["incident"]
        assert inc["source"] == "voice"
        assert inc["media_url"].endswith(".webm")
        assert inc["verification"]["satellite_confirmed"] is True
        assert inc["triage"]["people_count"] == 4
        assert inc["assigned_team"] in {"boat-1", "boat-2"}
        assert c.post("/voice/note", files={"audio": ("x.txt", b"hi", "text/plain")}, data={"lat": "1", "lng": "1"}).status_code == 415


def test_demo_autoload_on_cold_start(monkeypatch):
    """With DEMO_AUTOLOAD=1 a fresh process loads the demo incidents and a plan by itself."""
    import time

    from fastapi.testclient import TestClient

    from app import main
    from app.store import get_store

    monkeypatch.setenv("DEMO_AUTOLOAD", "1")
    get_store().clear()
    with TestClient(main.app) as c:
        for _ in range(100):
            state = c.get("/state").json()
            if state["incidents"] and (state.get("plan") or {}).get("plan_version", 0) >= 1:
                break
            time.sleep(0.1)
        assert len(state["incidents"]) == 3
        assert state["plan"]["plan_version"] >= 1
