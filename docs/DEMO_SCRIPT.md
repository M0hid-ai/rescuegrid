# Demo script (3 minutes): RescueGrid by InitialCommitSiri

**Cast:** Mohid drives the laptop (`/command`). Support 3 speaks. Support 2 holds the "victim" phone (`/report`) and the "boat crew" phone (`/team?id=boat-2`).
**Before going on stage:** open `/command` → **Reset demo** (plan v1, 3 incidents). Open `/report` on phone A and `/team/?id=boat-2` on phone B (Boat-2 is idle until the school call). Turn phone volume up. Keep `docs/screenshots/` and the backup video ready.

| Time | Who / screen | Say | Do |
|---|---|---|---|
| 0:00–0:25 | Speaker | "August 2025: the Sutlej, Ravi and Chenab flood Punjab. [**sourced number** of people affected / villages, from Support 3's table]. Control rooms drown in WhatsApp voice notes and photos, in Urdu, with no location. Boats get sent blind." | Title slide → cut to laptop |
| 0:25–0:50 | Laptop `/command` | "This is RescueGrid. Blue is the flood: Sentinel-1 radar from Earth Engine, which sees through cloud. Orange cells are homes at risk from Google Open Buildings. Three reports are already ranked: the rooftop family with two children is number one. Gemini read the photo; Python computed the score; the reason is written in English and Urdu." | Click incident #1 to expand: photo, satellite badge, rationale. Point at the dashed boat route |
| 0:50–1:30 | Phone A `/report` | "A new call comes in." | Tap the mic. Speak (Urdu): *"Assalam o alaikum, hum school ki chhat par hain, baara log hain, paani seene tak hai, do hamla aurtein hain."* Let the Gemini Live agent ask 1–2 questions and confirm. (If Live is unavailable it records a voice note, and the result is the same.) |
| 1:30–1:50 | Laptop | "Within seconds: transcribed, structured, checked against the satellite map, inside the flood, so it needs a boat. Ranked number one. OR-Tools re-planned every team: watch the plan version flash." | Point at the plan badge (v2), new #1 pin, Boat-2's new dashed route |
| 1:50–2:15 | Phone B `/team?id=boat-2` | "Boat-2's phone updated over Firestore, with push through Cloud Messaging. One tap opens Google Maps navigation. When they mark *En route*, RescueGrid re-plans the others again." | Show the new stop order → tap **Navigate** (show Maps opening, come back) → tap **En route** → laptop shows v3 |
| 2:15–2:35 | Laptop | "Every box here is a Google tool doing real work." | Tick **Show Google tech**: labels appear on the map, list, dispatch and sitrep. Click **Generate sitrep**: bilingual situation report |
| 2:35–2:50 | Laptop `/hazards` | "Floods are live. The engine is hazard-agnostic: earthquake, heatwave and road crash are one config file each, the same pipeline." | Show the four cards |
| 2:50–3:00 | Speaker | "RescueGrid: every report verified, ranked and routed in seconds, in the language people actually speak. We're InitialCommitSiri." | Close slide |

## If something breaks
- **Live voice fails / no mic permission:** tap "use voice note" under the mic, or send a photo with the "Flooded village" demo pin. The story is unchanged.
- **API slow / cold start:** Cloud Run scales to zero, so hit `/health` 2 minutes before going on stage, then **Reset demo**.
- **Venue Wi-Fi down:** run locally (`bash scripts/dev_api.sh`, `bash scripts/dev_web.sh`). `DEMO_CACHE=1` serves the demo photos' triage with no network. Leaflet tiles need internet, so fall back to the backup video.
- **Everything down:** play the backup video (Support 3).

## Rehearsal replay
`services/api/.venv/Scripts/python scripts/demo_replay.py --api http://localhost:8080` plays the same sequence against the API (reset → voice incident → dispatch → boat en route → sitrep), with pauses, so you can rehearse the dashboard narration without phones.
