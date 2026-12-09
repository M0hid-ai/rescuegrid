# RescueGrid by InitialCommitSiri

**An AI command centre for disaster rescue.** People report by photo or by live Urdu/English voice. Satellite radar confirms where the flood actually is. Google ADK agents parse, verify and rank every emergency. Google OR-Tools assigns rescue teams to routes and re-plans the moment something changes.

Built for the GDG on Campus IST **BuilderSpace** hackathon. Demo scenario: the **Punjab river floods of late August–September 2025** (Sutlej / Ravi / Chenab plains).

> Live app: _deploy pending, see [Deploy](#deploy)_ · API: _deploy pending_

---

## The problem

In a major flood, rescue control rooms are buried in thousands of WhatsApp messages, calls and photos. These come in mixed Urdu and English, with no reliable location and many duplicates. Commanders can't see which reports are inside the flooded area, who is most at risk, or which boat should go where. Teams get sent blind, and plans go stale within minutes.

## What RescueGrid does

1. **Report:** a photo (location from GPS → EXIF → manual pin, never guessed from the image), text, a voice note, or a live Gemini voice conversation in Urdu/English.
2. **Verify:** checks the point against a **Sentinel-1 radar flood extent** built in Earth Engine, and counts **Google Open Buildings** nearby.
3. **Prioritise:** Gemini extracts structured triage (water level, rooftop, road access, people, vulnerable, severity). A fixed, auditable formula scores it, and Gemini explains the score in English and Urdu.
4. **Dispatch:** OR-Tools solves a vehicle-routing problem with capacities, **boat-only access inside the flood**, and priority-weighted drops. Routes use Routes API travel times, with boat legs over water.
5. **Re-plan:** every new report or team status change re-solves the plan. The dashboard flashes the new plan version, and the team's phone updates over Firestore and FCM.

The engine is **hazard-agnostic**: floods are fully built, while earthquake, heatwave and road-crash are YAML configs on the same pipeline (see `/hazards`).

## Google technologies

| Technology | Powers |
|---|---|
| Gemini API | Multimodal photo/text/audio triage with structured output; bilingual summaries, rationales and sitreps |
| Gemini Live API | Real-time Urdu/English voice intake that calls `create_incident` |
| Agent Development Kit | CommandAgent → Intake / Verify / Triage / Dispatch / Sitrep agents |
| OR-Tools | Capacitated, skill-constrained vehicle routing with live re-plans |
| Earth Engine | Sentinel-1 SAR flood change detection (JRC water + SRTM slope masks) |
| Open Buildings | Buildings-at-risk grid and per-incident building counts |
| Routes API | Road travel-time matrix for the solver |
| Maps JavaScript API | Command map with flood, buildings, pins, teams and routes |
| Cloud Firestore + Anonymous Auth | Live state for every screen |
| Firebase Cloud Messaging | Assignment push to field teams |
| Firebase Hosting · Cloud Run | Web app · API and agents |

Full mapping to code and fallbacks: [docs/GOOGLE_TECH.md](docs/GOOGLE_TECH.md). Design: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md).

## Run locally (two commands)

Needs Python 3.11+ and Node 20+. Works fully offline with mocks; real keys are optional.

```bash
bash scripts/dev_api.sh   # FastAPI + ADK agents on http://localhost:8080
bash scripts/dev_web.sh   # Next.js on http://localhost:3000  → open /command, then "Reset demo"
```

Optional keys go in `.env` (backend) and `apps/web/.env.local` (frontend). See [.env.example](.env.example).
Tests: `bash scripts/test_api.sh`.

## Deploy

See `scripts/deploy_api.sh` (Cloud Run) and `scripts/deploy_web.sh` (Firebase Hosting).

## Team InitialCommitSiri

- **Mohid**: lead developer (backend, agents, solver, geo, frontend, voice, deployment)
- **Support 1**: geo helper (flood area, Earth Engine runs)
- **Support 2**: demo and QA
- **Support 3**: pitch, statistics, video

RescueGrid by InitialCommitSiri · GDG on Campus IST BuilderSpace
