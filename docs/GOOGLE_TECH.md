# Google technologies in RescueGrid — by InitialCommitSiri

Every tool below does real work in the product. "Fallback" is what runs when the key or service is missing, so the demo never breaks.

| Google technology | What it powers in RescueGrid | Where in the code | Fallback |
|---|---|---|---|
| **Gemini API** (google-genai, AI Studio key) | Multimodal triage of photos, text and voice notes into the hazard's structured schema (water level, rooftop, road access, people, vulnerable, severity) with English + Urdu summaries; one-line bilingual priority rationale; bilingual sitreps | `services/api/app/agents/intake.py`, `triage.py`, `sitrep.py`, `app/llm/` | Demo cache by photo SHA-256, then deterministic roman-Urdu/English keyword triage |
| **Gemini Live API** | Real-time Urdu/English voice intake: asks short calm questions, then calls `create_incident` | `services/api/app/voice.py`, `apps/web/src/components/report/VoiceIntake.tsx` | Voice note recorded in the browser and sent to Gemini as audio |
| **Agent Development Kit (ADK)** | The agent tree: CommandAgent (root) orchestrating IntakeAgent, VerifyAgent, TriageAgent, DispatchAgent and SitrepAgent through an ADK Runner with session state | `services/api/app/agents/` | Same tree runs; LLM sub-agents are skipped when Gemini is down |
| **Google OR-Tools** | Vehicle routing with capacities, boat-only access, optional low-priority drops and time windows; live re-plans | `services/api/app/solver/dispatch.py` | — (always on) |
| **Earth Engine** | Sentinel-1 SAR change detection (VV, speckle filter, JRC permanent-water and SRTM slope masks) → flood extent | `geo/notebooks/flood_punjab_2025.ipynb`, `geo/scripts/ee_flood_export.py` | Hand-drawn mock extent in `geo/exports/mock/` |
| **Google Open Buildings v3** (in Earth Engine) | Buildings per 500 m cell inside the flood → "buildings at risk" heat grid and per-incident building counts | same notebook; `app/tools/geo.py` | Synthetic grid |
| **Routes API** (`computeRouteMatrix`) | Real road travel times between teams and incidents for the solver | `services/api/app/solver/matrix.py` | Haversine ÷ 30 km/h |
| **Google Maps JavaScript API** (`@vis.gl/react-google-maps`) | Command map: flood extent, buildings grid, priority pins, team markers, road (solid) and boat (dashed) routes | `apps/web/src/components/map/GoogleMapView.tsx` | Leaflet + OpenStreetMap, same layers |
| **Google Maps URLs** | One-tap turn-by-turn navigation for field teams | `apps/web/src/app/team/page.tsx` | — |
| **Cloud Firestore** | Live state: incidents, teams, assignments, sitreps, plan version; browsers subscribe with listeners | `services/api/app/store/firestore.py`, `apps/web/src/lib/useLiveState.ts` | In-memory store + polling |
| **Firebase Anonymous Auth** | Demo sign-in for Firestore listeners | `apps/web/src/lib/firebase.ts` | Reads still allowed by demo rules |
| **Firebase Cloud Messaging** | Push to a team's phone when its assignment changes | `services/api/app/notify.py`, `apps/web/src/components/team/PushOptIn.tsx` | Team page listens live anyway |
| **Firebase Hosting** | Hosts the static Next.js app | `firebase.json`, `scripts/deploy_web.sh` | — |
| **Cloud Run** | Hosts the FastAPI + ADK backend | `services/api/Dockerfile`, `scripts/deploy_api.sh` | — |

Cost: all within free tiers (Gemini via AI Studio, Maps/Routes monthly credit, Cloud Run, Firebase Spark-level usage, Earth Engine noncommercial). No Vertex AI.
