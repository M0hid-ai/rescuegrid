"""RescueGrid by InitialCommitSiri — FastAPI backend.

Routes: POST /report, POST /voice/token, POST /voice/incident, POST /voice/note,
POST /dispatch, POST /teams/{id}/status, POST /teams/{id}/fcm-token, POST /sitrep,
GET /hazards, GET /geo/{hazard}/{layer}, GET /state, GET /media/{name},
POST /demo/reset, GET /health.
"""

from __future__ import annotations

import asyncio
import os
import json
import logging
from contextlib import asynccontextmanager
from typing import Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from google.genai import types
from pydantic import BaseModel, Field

from app.agents.runner import run_command
from app.config import get_settings
from app.hazards.loader import active_hazard, get_hazard, list_hazards
from app.llm import client as gemini
from app.llm.cache import get_cached, sha256
from app.models import Triage
from app.notify import notify_teams
from app.ops import created_minutes_ago, iso, new_id, now, reset_to_seed
from app.store import get_store
from app.tools.exif import gps_from_exif
from app.tools.geo import get_layer
from app.tools.media import media_path, save_media

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logging.getLogger("google_adk.google.adk.runners").setLevel(logging.ERROR)
log = logging.getLogger("rescuegrid")

MAX_UPLOAD = 12 * 1024 * 1024

_settings = get_settings()


def _seed() -> dict:
    return json.loads((_settings.root / "demo" / "seed.json").read_text(encoding="utf-8"))


_background: set[asyncio.Task] = set()


async def _autoload_demo() -> None:
    """Load the demo incidents + plan after a cold start, so a fresh visitor never sees an empty board."""
    try:
        result = await demo_reset(ResetBody(with_incidents=True, dispatch=True))
        log.info("Demo autoload: %d incidents", len(result["incidents"]))
    except Exception:
        log.exception("Demo autoload failed; press 'Reset demo' on the dashboard")


@asynccontextmanager
async def lifespan(_app: FastAPI):
    store = get_store()
    if not store.list("teams"):
        reset_to_seed(store, _seed())
        log.info("Seeded teams into %s store", store.kind)
        if os.getenv("DEMO_AUTOLOAD") == "1":
            task = asyncio.create_task(_autoload_demo())
            _background.add(task)
            task.add_done_callback(_background.discard)
    yield


app = FastAPI(
    title="RescueGrid API",
    description="RescueGrid by InitialCommitSiri — AI command centre for disaster rescue.",
    version="0.1.0",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_settings.cors_origins or ["*"],
    # e.g. https://rescuegrid(-[a-z0-9-]+)?\.vercel\.app for Vercel production + preview URLs
    allow_origin_regex=os.getenv("CORS_ORIGIN_REGEX") or None,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


def _hazard_or_404(hazard_id: str | None):
    try:
        return get_hazard(hazard_id) if hazard_id else active_hazard()
    except KeyError:
        raise HTTPException(404, f"Unknown hazard '{hazard_id}'")


async def ingest(
    *,
    hazard_id: str,
    source: Literal["photo", "voice", "text"],
    lat: float,
    lng: float,
    loc_source: Literal["gps", "exif", "manual"],
    text: str | None = None,
    transcript: str | None = None,
    media: tuple[bytes, str] | None = None,
    preset_triage: dict | None = None,
    created_at: str | None = None,
    skip_dispatch: bool = False,
) -> dict:
    """Run one report through the CommandAgent pipeline and return the stored incident + plan."""
    hazard = _hazard_or_404(hazard_id)
    inc_id = new_id("inc")
    report = {
        "id": inc_id,
        "source": source,
        "lat": lat,
        "lng": lng,
        "loc_source": loc_source,
        "text": text,
        "transcript": transcript,
        "created_at": created_at or iso(now()),
        "media_url": None,
        "media_digest": None,
    }
    state: dict = {"mode": "report", "report": report, "skip_dispatch": skip_dispatch}
    parts: list[types.Part] = [
        types.Part(
            text=(
                f"Emergency report via {source}. Reporter text: {text or '-'}. "
                f"Transcript: {transcript or '-'}."
            )
        )
    ]
    if media:
        data, mime = media
        digest = sha256(data)
        report["media_digest"] = digest
        report["media_url"] = save_media(inc_id, data, mime)
        cached = get_cached("triage", digest)
        if cached and not preset_triage:
            preset_triage = cached
            state["triage_source"] = "cache"
        parts.append(types.Part.from_bytes(data=data, mime_type=mime.split(";")[0]))
    if preset_triage:
        state["triage"] = Triage.model_validate(preset_triage).model_dump(mode="json")
        state.setdefault("triage_source", "preset")

    final = await run_command(hazard.id, state, parts)
    store = get_store()
    incident = store.get("incidents", inc_id)
    plan = final.get("plan")
    push = notify_teams(store, plan.get("changed_teams", []), plan["plan_version"]) if plan else None
    return {
        "incident": incident,
        "plan": plan,
        "triage_source": final.get("triage_source"),
        "rationale_source": final.get("rationale_source", "gemini"),
        "agent_trace": final.get("_agent_trace", []),
        "push": push,
    }


# ---------------------------------------------------------------- health / meta


@app.get("/health")
def health() -> dict:
    s = get_settings()
    hz = active_hazard()
    layer = get_layer(hz.id)
    return {
        "ok": True,
        "service": "RescueGrid API by InitialCommitSiri",
        "hazard": hz.id,
        "store": get_store().kind,
        "gemini": gemini.status(),
        "demo_cache": s.demo_cache,
        "routes_api": bool(s.routes_api_key),
        "satellite_layer": layer.layer,
    }


@app.get("/hazards")
def hazards() -> list[dict]:
    return [h.model_dump(mode="json") for h in list_hazards()]


@app.get("/hazards/{hazard_id}")
def hazard(hazard_id: str) -> dict:
    return _hazard_or_404(hazard_id).model_dump(mode="json")


@app.get("/geo/{hazard_id}/{layer_name}")
def geo(hazard_id: str, layer_name: Literal["extent", "buildings"]) -> JSONResponse:
    _hazard_or_404(hazard_id)
    layer = get_layer(hazard_id)
    data = layer.extent_geojson if layer_name == "extent" else layer.buildings_geojson
    if data is None:
        return JSONResponse({"type": "FeatureCollection", "features": [], "properties": {"layer": "none"}})
    return JSONResponse(data, headers={"Cache-Control": "public, max-age=300", "X-RescueGrid-Layer": layer.layer})


@app.get("/state")
def state() -> dict:
    snap = get_store().snapshot()
    snap["incidents"].sort(key=lambda i: ((i.get("priority") or {}).get("rank", 9999), i.get("created_at", "")))
    return snap


@app.get("/media/{name}")
def media(name: str) -> FileResponse:
    p = media_path(name)
    if not p:
        raise HTTPException(404, "not found")
    return FileResponse(p)


# ---------------------------------------------------------------- intake


@app.post("/report")
async def report(
    photo: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
    lat: float | None = Form(default=None),
    lng: float | None = Form(default=None),
    location_source: Literal["gps", "manual"] | None = Form(default=None),
    hazard: str | None = Form(default=None),
) -> dict:
    """Photo and/or text report. Location: device GPS, else photo EXIF, else manual pin. Never from image content."""
    data, mime = None, None
    if photo is not None:
        data = await photo.read()
        if len(data) > MAX_UPLOAD:
            raise HTTPException(413, "photo too large")
        mime = photo.content_type or "image/jpeg"
        if not mime.startswith("image/"):
            raise HTTPException(415, "photo must be an image")
    if not data and not (text and text.strip()):
        raise HTTPException(422, "send a photo or a text description")

    if lat is not None and lng is not None:
        loc_source = location_source or "gps"
    elif data and (gps := gps_from_exif(data)):
        lat, lng = gps
        loc_source = "exif"
    else:
        raise HTTPException(422, "location required: allow GPS, use a photo with GPS EXIF, or drop a pin")

    return await ingest(
        hazard_id=hazard or get_settings().hazard,
        source="photo" if data else "text",
        lat=lat,
        lng=lng,
        loc_source=loc_source,
        text=text,
        media=(data, mime) if data else None,
    )


class VoiceIncident(BaseModel):
    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)
    location_source: Literal["gps", "manual"] = "gps"
    transcript: str | None = None
    hazard: str | None = None
    # Fields from the Gemini Live create_incident function call (optional)
    hazard_fields: dict | None = None
    people_count: int | None = Field(default=None, ge=0)
    vulnerable: list[str] | None = None
    severity: int | None = Field(default=None, ge=1, le=5)
    summary_en: str | None = None
    summary_ur: str | None = None
    location_description: str | None = None


@app.post("/voice/token")
def voice_token(hazard: str | None = None) -> dict:
    hz = _hazard_or_404(hazard)
    if not gemini.gemini_available():
        return {"mode": "unavailable", "reason": "Gemini key missing or failing; use the voice-note fallback.", "model": get_settings().gemini_live_model}
    try:
        from app.voice import create_live_token

        return create_live_token(hz)
    except Exception as exc:
        gemini.record_failure(exc)
        return {"mode": "unavailable", "reason": f"token mint failed: {type(exc).__name__}", "model": get_settings().gemini_live_model}


@app.get("/voice/config")
def voice_config(hazard: str | None = None) -> dict:
    """Public Live session config (no secrets) so the browser can show what the agent will ask."""
    from app.voice import live_config

    return live_config(_hazard_or_404(hazard))


@app.post("/voice/incident")
async def voice_incident(body: VoiceIncident) -> dict:
    preset = None
    if body.people_count is not None and body.severity is not None and body.summary_en:
        preset = {
            "hazard_fields": body.hazard_fields or {},
            "people_count": body.people_count,
            "vulnerable": [v for v in (body.vulnerable or []) if v in {"child", "elderly", "pregnant", "disabled", "injured", "sick"}],
            "severity": body.severity,
            "confidence": 0.7,
            "summary_en": body.summary_en,
            "summary_ur": body.summary_ur or body.summary_en,
        }
    transcript = body.transcript
    if body.location_description:
        transcript = f"{transcript or ''}\n[location named by caller: {body.location_description}]".strip()
    return await ingest(
        hazard_id=body.hazard or get_settings().hazard,
        source="voice",
        lat=body.lat,
        lng=body.lng,
        loc_source=body.location_source,
        transcript=transcript,
        preset_triage=preset,
    )


@app.post("/voice/note")
async def voice_note(
    audio: UploadFile = File(...),
    lat: float = Form(...),
    lng: float = Form(...),
    location_source: Literal["gps", "manual"] = Form(default="gps"),
    transcript: str | None = Form(default=None),
    hazard: str | None = Form(default=None),
) -> dict:
    """Fallback: a recorded voice note goes to the IntakeAgent as audio, same structured output."""
    data = await audio.read()
    if len(data) > MAX_UPLOAD:
        raise HTTPException(413, "audio too large")
    mime = audio.content_type or "audio/webm"
    if not mime.startswith("audio/"):
        raise HTTPException(415, "audio must be an audio file")
    return await ingest(
        hazard_id=hazard or get_settings().hazard,
        source="voice",
        lat=lat,
        lng=lng,
        loc_source=location_source,
        transcript=transcript,
        media=(data, mime),
    )


# ---------------------------------------------------------------- dispatch / teams / sitrep


class DispatchBody(BaseModel):
    hazard: str | None = None
    trigger: str | None = None


@app.post("/dispatch")
async def dispatch(body: DispatchBody | None = None) -> dict:
    body = body or DispatchBody()
    hz = _hazard_or_404(body.hazard)
    final = await run_command(hz.id, {"mode": "replan", "trigger": body.trigger or "manual_dispatch"})
    plan = final.get("plan") or {}
    store = get_store()
    push = notify_teams(store, plan.get("changed_teams", []), plan.get("plan_version", 0))
    return {"plan": plan, "assignments": store.list("assignments"), "agent_trace": final.get("_agent_trace", []), "push": push}


class TeamStatusBody(BaseModel):
    status: Literal["available", "en_route", "on_scene", "offline"]
    incident_id: str | None = None
    lat: float | None = None
    lng: float | None = None


@app.post("/teams/{team_id}/status")
async def team_status(team_id: str, body: TeamStatusBody) -> dict:
    store = get_store()
    team = store.get("teams", team_id)
    if not team:
        raise HTTPException(404, "unknown team")
    assignment = store.get("assignments", team_id) or {"stops": []}
    open_stops = [s for s in assignment.get("stops", []) if (store.get("incidents", s["incident_id"]) or {}).get("status") != "resolved"]
    current = body.incident_id or (open_stops[0]["incident_id"] if open_stops else None)

    team["status"] = body.status
    if body.lat is not None and body.lng is not None:
        team["location"] = {"lat": body.lat, "lng": body.lng}

    if body.status == "en_route":
        for s in open_stops:
            inc = store.get("incidents", s["incident_id"])
            if inc:
                inc["status"], inc["assigned_team"] = "en_route", team_id
                store.put("incidents", inc["id"], inc)
    elif body.status == "on_scene" and current:
        inc = store.get("incidents", current)
        if inc:
            inc["status"], inc["assigned_team"] = "on_scene", team_id
            store.put("incidents", inc["id"], inc)
            team["location"] = {"lat": inc["location"]["lat"], "lng": inc["location"]["lng"]}
    elif body.status == "available" and current:
        inc = store.get("incidents", current)
        if inc and inc.get("status") in {"on_scene", "en_route", "assigned"}:
            inc["status"] = "resolved"
            store.put("incidents", inc["id"], inc)
            team["location"] = {"lat": inc["location"]["lat"], "lng": inc["location"]["lng"]}
    elif body.status == "offline":
        for s in open_stops:
            inc = store.get("incidents", s["incident_id"])
            if inc and inc.get("status") != "resolved":
                inc["status"], inc["assigned_team"] = "verified", None
                store.put("incidents", inc["id"], inc)
        store.delete("assignments", team_id)
    store.put("teams", team_id, team)

    hz = active_hazard()
    final = await run_command(hz.id, {"mode": "replan", "trigger": f"team_status:{team_id}:{body.status}"})
    plan = final.get("plan") or {}
    push = notify_teams(store, plan.get("changed_teams", []), plan.get("plan_version", 0))
    return {"team": store.get("teams", team_id), "plan": plan, "push": push}


class FcmTokenBody(BaseModel):
    token: str = Field(min_length=10, max_length=4096)


@app.post("/teams/{team_id}/fcm-token")
def team_fcm_token(team_id: str, body: FcmTokenBody) -> dict:
    store = get_store()
    team = store.get("teams", team_id)
    if not team:
        raise HTTPException(404, "unknown team")
    team["fcm_token"] = body.token
    store.put("teams", team_id, team)
    return {"ok": True}


@app.post("/sitrep")
async def sitrep(hazard: str | None = None) -> dict:
    hz = _hazard_or_404(hazard)
    final = await run_command(hz.id, {"mode": "sitrep"})
    return {"sitrep": final.get("sitrep_doc"), "source": final.get("sitrep_source"), "agent_trace": final.get("_agent_trace", [])}


# ---------------------------------------------------------------- demo


class ResetBody(BaseModel):
    with_incidents: bool = True
    dispatch: bool = True


@app.post("/demo/reset")
async def demo_reset(body: ResetBody | None = None) -> dict:
    """Reset the store to demo/seed.json; optionally load the three demo incidents and dispatch."""
    body = body or ResetBody()
    seed = _seed()
    store = get_store()
    reset_to_seed(store, seed)
    loaded = []
    if body.with_incidents:
        for d in seed["demo_incidents"]:
            photo = _settings.root / d["photo"] if d.get("photo") else None
            media = (photo.read_bytes(), "image/jpeg") if photo and photo.is_file() else None
            r = await ingest(
                hazard_id=seed["hazard"],
                source=d["source"] if media else "text",
                lat=d["location"]["lat"],
                lng=d["location"]["lng"],
                loc_source="exif" if media else "manual",
                text=d.get("reporter_text"),
                media=media,
                preset_triage=None if media else d["triage"],
                created_at=created_minutes_ago(d.get("minutes_ago", 0)),
                skip_dispatch=True,
            )
            loaded.append({"id": r["incident"]["id"], "triage_source": r["triage_source"]})
    plan = None
    if body.dispatch and loaded:
        final = await run_command(seed["hazard"], {"mode": "replan", "trigger": "demo_reset"})
        plan = final.get("plan")
    return {"ok": True, "incidents": loaded, "plan": plan, "store": store.kind}


@app.get("/demo/seed")
def demo_seed() -> dict:
    return _seed()
