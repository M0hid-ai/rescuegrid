# RescueGrid by InitialCommitSiri

**Every flood report verified by satellite, ranked by need, and routed to the right rescue team in seconds, in Urdu or English.**

RescueGrid is an AI command centre for disaster rescue. People report by photo or by a live Urdu/English voice call. Sentinel-1 radar confirms where the flood actually is. Google ADK agents parse, verify and rank every emergency. Google OR-Tools assigns boats and teams to routes and **re-plans live** as new reports arrive or teams move. Built for the GDG on Campus IST **BuilderSpace** hackathon, around the **Punjab river floods of late August–September 2025** (Sutlej / Ravi / Chenab plains).

> **Live app:** https://rescuegrid-32c58.web.app/command/ (mirror: https://rescuegrid-two.vercel.app/command/) · **Report:** [/report](https://rescuegrid-32c58.web.app/report/) · **Boat crew:** [/team?id=boat-2](https://rescuegrid-32c58.web.app/team/?id=boat-2) · **API:** https://rescuegrid-api-rpuriwxqpq-uc.a.run.app/health

![Command dashboard](docs/screenshots/command.png)

## The problem

When the rivers break their banks, rescue control rooms (Rescue 1122, PDMA, district administrations, volunteers) are flooded with WhatsApp voice notes, photos and phone calls:

- **Unstructured and multilingual.** Panicked Urdu, Punjabi and English voice notes and photos, not forms.
- **No reliable location, many duplicates.** Commanders can't tell which reports are inside the flooded area.
- **No shared priority.** A family on a rooftop with children waits behind a report of a wet courtyard.
- **Static plans.** Boats are sent blind, and every new call makes the plan stale.

The scale is national: the 2022 Pakistan floods affected **33 million people** (UN OCHA), and the 2025 Punjab floods displaced people across hundreds of villages on three rivers _(sourced 2025 figures: see the pitch deck)_. The stakeholders include victims, rescue services and boat crews, district control rooms, hospitals and NGOs.

## How it works

| Step | What happens | Google tech |
|---|---|---|
| **1. Report** | Photo, text, voice note, or a live voice conversation. Location comes from GPS, then photo EXIF, then a manual pin, never guessed from the image | Gemini Live API, Gemini multimodal |
| **2. Verify** | The point is checked against a **Sentinel-1 SAR flood extent**; homes nearby are counted from **Open Buildings** | Earth Engine, Open Buildings |
| **3. Prioritise** | Gemini extracts structured triage (water level, rooftop, road access, people, vulnerable, severity). A fixed formula scores it, and Gemini explains the score in English and Urdu | Gemini structured output, ADK |
| **4. Dispatch** | Vehicle routing with team capacities, **boat-only access inside the flood**, priority-weighted drops and real road times | OR-Tools, Routes API |
| **5. Re-plan** | Every new report or team status change re-solves the plan; the dashboard flashes the new version, and the crew's phone updates and gets a push | Firestore, FCM, Maps |

**The LLM parses and explains; Python decides.** Gemini never picks a location, a score or a route, so every decision is auditable.

The engine is **hazard-agnostic**. Floods are fully built. Earthquake, heatwave and road crash are one YAML file each on the same pipeline ([shared/hazards/](shared/hazards/), `/hazards` page).

## Architecture

```
 /report (victim) ──photo/voice──▶  FastAPI on Cloud Run
                                    └─ ADK CommandAgent
                                        ├─ IntakeAgent   Gemini multimodal → hazard triage schema
                                        ├─ VerifyAgent   shapely point-in-polygon on Sentinel-1 extent + Open Buildings
                                        ├─ TriageAgent   Python priority score → Gemini bilingual rationale
                                        ├─ DispatchAgent OR-Tools VRP (Routes API matrix, boat legs over water)
                                        └─ SitrepAgent   Gemini bilingual situation report
                                          │ firebase-admin                     │ FCM
                                          ▼                                    ▼
 /command (map, ranked list) ◀── Firestore listeners ──▶ /team?id= (stops, Google Maps navigation, status)

 Offline: Earth Engine notebook → geo/exports/flood_extent.geojson + buildings_grid.geojson
```

Details, data contracts, solver formulation and API: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Google technologies

| Technology | What it powers |
|---|---|
| **Gemini API** (google-genai) | Multimodal photo/text/audio triage with structured output; English + Urdu summaries, priority rationales and sitreps |
| **Gemini Live API** | Real-time Urdu/English voice intake with ephemeral tokens; the agent calls `create_incident` |
| **Agent Development Kit** | CommandAgent orchestrating Intake / Verify / Triage / Dispatch / Sitrep agents with session state |
| **OR-Tools** | Capacitated, skill-constrained vehicle routing with optional drops and time dimension; live re-plans |
| **Earth Engine** | Sentinel-1 SAR change detection with JRC permanent-water and SRTM slope masks → flood extent |
| **Open Buildings** | Buildings-at-risk heat grid and per-incident building counts |
| **Routes API** | Road travel-time matrix for the solver |
| **Maps JavaScript API** + Maps URLs | Command map layers and one-tap navigation for crews |
| **Cloud Firestore** + Anonymous Auth | Live state for every screen |
| **Firebase Cloud Messaging** | Assignment push to field teams |
| **Firebase Hosting** · **Cloud Run** | Static web app · API and agents |

Code locations and fallbacks for each: [docs/GOOGLE_TECH.md](docs/GOOGLE_TECH.md).

## Screenshots

| Report (phone) | Team (phone) | Hazard engine |
|---|---|---|
| ![Report](docs/screenshots/report.png) | ![Team](docs/screenshots/team.png) | ![Hazards](docs/screenshots/hazards.png) |

## Run locally

Needs Python 3.11+, Node 20+ and Git Bash on Windows. **Works fully offline on mocks; every key is optional.**

```bash
bash scripts/dev_api.sh   # FastAPI + ADK agents  → http://localhost:8080/health
bash scripts/dev_web.sh   # Next.js               → http://localhost:3000/command  → "Reset demo"
```

- Tests: `bash scripts/test_api.sh` (33 tests: priority, geo, solver, hazards, voice config, end-to-end).
- Rehearse the demo against the API: `services/api/.venv/Scripts/python scripts/demo_replay.py`.
- Keys: copy [.env.example](.env.example) to `.env` (backend) and the `NEXT_PUBLIC_*` lines to `apps/web/.env.local`.
- Check Gemini: `services/api/.venv/Scripts/python scripts/check_gemini.py`.

| Missing | What runs instead |
|---|---|
| Gemini key | Demo cache for the demo photos (`DEMO_CACHE=1`), then deterministic Urdu/English keyword triage |
| Earth Engine export | Mock flood band along the Sutlej (`geo/exports/mock/`) |
| Routes API key | Haversine ÷ 30 km/h (boats ÷ 12 km/h) |
| Firebase config | In-memory store; pages poll `GET /state` |
| Maps key | Leaflet + OpenStreetMap with the same layers |

## Deploy

```bash
bash scripts/deploy_api.sh                       # Cloud Run (needs gcloud auth + GCP_PROJECT_ID in .env)
API_URL=<cloud run url> bash scripts/deploy_web.sh   # Firebase Hosting (needs firebase login)
HOST=vercel API_URL=<cloud run url> bash scripts/deploy_web.sh   # Vercel mirror (needs vercel login)
```

Free-tier settings only (min 0 instances, no Vertex AI). Step-by-step setup, including Maps key restrictions and Firestore/FCM: [BLOCKERS.md](BLOCKERS.md#3-deployment-gcloud-and-firebase-clis-not-installed-or-authenticated).

## Repository

```
apps/web/          Next.js static app: /command /report /team /hazards
services/api/      FastAPI, ADK agents, tools, OR-Tools solver, tests, Dockerfile
shared/schemas/    JSON Schema contracts → Pydantic + TypeScript
shared/hazards/    flood.yaml (live) · earthquake / heatwave / road_crash (previews)
geo/               Earth Engine notebook + headless script, exports (+ mocks)
demo/              seed, photos, offline Gemini cache
docs/              architecture, Google tech, demo script, QA checklist
tasks/SUPPORT.md   plain-language tasks for teammates
```

## Team InitialCommitSiri

- **Mohid**: lead developer (backend, ADK agents, OR-Tools, Earth Engine, frontend, voice, deployment)
- **Support 1**: geo (flood area, dates, Earth Engine runs)
- **Support 2**: demo media and QA
- **Support 3**: pitch, sourced statistics, rehearsal, video

Progress log: [PROGRESS.md](PROGRESS.md) · Decisions: [DECISIONS.md](DECISIONS.md) · Open items: [BLOCKERS.md](BLOCKERS.md)

**RescueGrid by InitialCommitSiri** · GDG on Campus IST BuilderSpace
