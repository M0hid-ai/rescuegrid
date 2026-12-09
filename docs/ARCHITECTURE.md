# Architecture — RescueGrid by InitialCommitSiri

RescueGrid is a hazard-agnostic rescue pipeline: **report → verify → prioritise → dispatch → re-plan**.
One YAML file per hazard decides what Gemini extracts, how priority is weighted and which teams may serve which incidents.
Floods are fully built; earthquake, heatwave and road crash are config previews loaded by the same engine.

```
 Victim phone (/report)                         Command centre (/command)          Field team phone (/team?id=)
   photo · text · voice note · Gemini Live          map · ranked list · sitrep          ordered stops · navigate · status
            │                                                ▲                                   ▲     │
            ▼                                                │ Firestore listeners (or polling)  │     │ POST /teams/{id}/status
 ┌──────────────────────── FastAPI on Cloud Run ─────────────┴───────────────────────────────────┴─────▼───┐
 │  ADK CommandAgent (custom BaseAgent, root)                                                               │
 │    1 IntakeAgent   LlmAgent · Gemini multimodal · output_schema = hazard triage schema                   │
 │    2 VerifyAgent   tool verify_location → shapely STRtree point-in-polygon on Sentinel-1 flood extent    │
 │                    + Open Buildings counts within 750 m                                                  │
 │    3 TriageAgent   tool compute_priority (Python) → LlmAgent writes bilingual one-line rationale          │
 │    4 persist + re-rank all open incidents                                                                │
 │    5 DispatchAgent tool solve_dispatch → OR-Tools VRP (capacity, skills, optional nodes, time)           │
 │  SitrepAgent       LlmAgent · bilingual situation report from store stats                                │
 │  Travel matrix: Routes API computeRouteMatrix (cached) · boat legs = haversine/12 km/h · fallback /30    │
 └──────────────┬───────────────────────────────────────────────┬─────────────────────────────────────────┘
                │ firebase-admin                                │ FCM push on changed assignments
                ▼                                               ▼
          Firestore: incidents · teams · assignments · sitreps · meta/plan

 Offline, before the demo:  Earth Engine notebook → geo/exports/flood_extent.geojson + buildings_grid.geojson
```

**The LLM parses and explains; Python decides.** Gemini never chooses a location, a score or a route.
Location comes from device GPS, then photo EXIF, then a manual pin. Priority is a fixed formula. Routes come from OR-Tools.

## Demo safety

| Situation | Behaviour |
|---|---|
| `DEMO_CACHE=1` and a known demo photo | IntakeAgent output comes from `demo/cache/<sha256>.json` (no network) |
| No / failing Gemini key | Circuit breaker opens; deterministic mock triage, rationale and sitrep. Same ADK tree runs |
| No Routes API key or API error | Haversine ÷ 30 km/h road time |
| No Firebase config | In-memory store; browsers poll `GET /state` every 2 s |
| No Google Maps key | Leaflet + OpenStreetMap with the same layers (`NEXT_PUBLIC_MAP_PROVIDER`) |
| No Earth Engine export | Mock GeoJSON in `geo/exports/mock/` (loader prefers real exports) |
| Web push blocked | Team page still updates from Firestore / polling |

## Data contracts

Source of truth: JSON Schema in `shared/schemas/`. Generated code:
`scripts/gen_models.py` → Pydantic v2 models in `services/api/app/models/`, and
`apps/web/scripts/gen-types.mjs` (`npm run gen:types`) → `apps/web/src/types/contracts.ts`.

### Incident (`incidents/{id}`)
| Field | Type | Notes |
|---|---|---|
| id | string | `inc-xxxxxxxx` |
| hazard | string | hazard config id |
| created_at | date-time | waiting time is measured from here |
| source | `photo` \| `voice` \| `text` | |
| media_url? | string | `/media/<file>` on the API |
| transcript?, reporter_text? | string | voice transcript / typed text |
| location | {lat, lng, source: `gps`\|`exif`\|`manual`} | never inferred from image content |
| triage | {hazard_fields, people_count, vulnerable[], severity 1–5, confidence 0–1, summary_en, summary_ur} | `hazard_fields` shape comes from the hazard YAML |
| verification | {satellite_confirmed, buildings_nearby, layer} | `layer` = `real` or `mock` |
| priority | {score 0–1, rank, rationale_en, rationale_ur} | rank is dense over open incidents |
| status | `new` → `verified` → `assigned` → `en_route` → `on_scene` → `resolved` | |
| assigned_team? | string | |

### Team (`teams/{id}`)
id, name, type, skills[], capacity, location {lat, lng}, status (`available`|`en_route`|`on_scene`|`offline`), fcm_token?

### Assignment (`assignments/{team_id}`)
id (= team_id), team_id, stops [{incident_id, eta_min, travel_mode `road`|`boat`, lat, lng}], route_polyline?, path [{lat, lng, mode}], created_at, plan_version

### Sitrep (`sitreps/{id}`)
id, created_at, hazard, text_en, text_ur, stats {open, assigned, resolved, people_at_risk}

### PlanMeta (`meta/plan`)
plan_version, updated_at, hazard, unassigned[], trigger (what caused the re-plan), objective

### HazardConfig (`shared/hazards/<id>.yaml`)
id, display_name_en/ur, status (`live`|`config_preview`), triage_fields (JSON Schema fragment used in Gemini structured output),
severity_rubric, team_types [{type, skills, capacity, travel_modes}], satellite_layer {extent_geojson, buildings_geojson, *_mock_geojson},
priority_weights {severity, people, vulnerable, minutes_waiting, satellite_confirmed, caps}, access_rules [{when, field?, equals?, require_skills, travel_mode?}],
travel_speeds_kmh, voice_questions_en/ur.

Flood triage fields: `water_level` (none|ankle|waist|chest|roof), `stranded_on_roof`, `road_access` (open|partial|cut_off).
Flood access rules: inside the satellite extent → needs `boat`; `road_access = cut_off` → needs `boat`.

## Priority

```
score = 0.35·severity_n + 0.25·people_n + 0.20·vulnerable_n + 0.10·waiting_n + 0.10·satellite_confirmed
severity_n = (severity−1)/4 · people_n = min(people/10, 1) · vulnerable_n = min(count/3, 1) · waiting_n = min(minutes/120, 1)
```
Weights and caps come from the hazard YAML and are re-normalised to sum to 1. Scores are recomputed on every re-plan (waiting time grows).

## Dispatch solver (`services/api/app/solver/dispatch.py`)
- Vehicles = available teams at their current positions; open-ended routes (dummy end node).
- Nodes = open incidents not locked to a busy team. Demand = people (capped at the largest eligible vehicle so big groups are still served by ferrying).
- `AddDimensionWithVehicleCapacity` for capacity; `VehicleVar(index).SetValues(allowed + [-1])` for skills/access.
- `AddDisjunction([index], int(priority·100000))` — every incident is optional; dropping a critical one is very expensive.
- Time dimension from the travel matrix + 10 min on scene; `SetCumulVarSoftUpperBound(…, 0, priority·100)` so urgent incidents are reached first.
- `PATH_CHEAPEST_ARC` → `GUIDED_LOCAL_SEARCH`, 2 s limit. Each run increments `meta/plan.plan_version`.

Re-plans are triggered by: a new incident, any team status change, or the Dispatch button.

## API

| Method | Path | Purpose |
|---|---|---|
| POST | /report | multipart photo and/or text + optional lat/lng → full agent pipeline |
| POST | /voice/token | single-use Gemini Live ephemeral token locked to model, prompt and tool |
| GET | /voice/config | the public Live config (no secrets) |
| POST | /voice/incident | incident from the Live `create_incident` function call |
| POST | /voice/note | fallback: recorded audio → IntakeAgent |
| POST | /dispatch | re-plan now |
| POST | /teams/{id}/status | en_route / on_scene / available (resolves current stop) / offline → re-plan |
| POST | /teams/{id}/fcm-token | register a web-push token |
| POST | /sitrep | bilingual situation report |
| GET | /hazards, /hazards/{id} | hazard configs |
| GET | /geo/{hazard}/extent \| buildings | the active satellite layers (real preferred over mock) |
| GET | /state | snapshot used when Firestore is not configured |
| POST | /demo/reset | reset to `demo/seed.json` (+ 3 demo incidents, dispatched) |
| GET | /health | which integrations are live vs mocked |
