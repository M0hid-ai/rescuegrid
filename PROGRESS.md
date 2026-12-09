# Progress — RescueGrid by InitialCommitSiri

One entry per phase.

## Phase 1: Repo + skeleton (done)
- Public repo `M0hid-ai/rescuegrid`; monorepo layout; `.gitignore`, `.env.example`, `.gitattributes`.
- JSON Schema contracts in `shared/schemas/` → Pydantic models (`scripts/gen_models.py`) + TS types (`npm run gen:types`).
- Hazard YAMLs: `flood` (live), `earthquake`, `heatwave`, `road_crash` (config previews), validated on load.
- Mock flood extent + 500 m buildings grid for Kasur/Sutlej (`geo/scripts/make_mock_geo.py`).
- `demo/seed.json` (Boat-1, Med-1, Rescue-1 + 3 demo incidents + 1 replay voice incident), placeholder photos with GPS EXIF, demo cache.
- Dockerfile (python:3.11-slim), `firebase.json`, `firestore.rules`, README, `docs/ARCHITECTURE.md`, `docs/GOOGLE_TECH.md`, `tasks/SUPPORT.md`.
- Local run: `bash scripts/dev_api.sh` + `bash scripts/dev_web.sh`.
- Went beyond stubs: endpoints return real pipeline output (see Phase 2).

## Phase 2: Backend (done)
- ADK tree: CommandAgent (custom BaseAgent) → IntakeAgent (LlmAgent, hazard schema) → VerifyAgent (shapely STRtree) → TriageAgent (Python score + LlmAgent rationale) → DispatchAgent (OR-Tools) ; SitrepAgent.
- OR-Tools VRP: capacity, skills via VehicleVar.SetValues, disjunction penalties, time dimension with priority-weighted soft bounds, PATH_CHEAPEST_ARC + GLS 2 s.
- Routes API computeRouteMatrix (cached, disk + memory) with boat legs (12 km/h) and haversine fallback (30 km/h).
- Store: in-memory or Firestore (firebase-admin), same interface. FCM push for changed assignments.
- Gemini: demo cache by SHA-256, circuit breaker, deterministic roman-Urdu/English mock triage.
- **Mocked:** Gemini (key returns 401, see BLOCKERS #1), Firestore (no credentials), Routes API (no key).
- **Tests:** 27 passed (priority, geo, solver incl. boat-only + capacity overflow, hazards, e2e: 3 photos → EXIF → /dispatch → all assigned, voice + team-status re-plans, sitrep schema).

