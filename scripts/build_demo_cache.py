"""Build demo/cache/<sha256>.json for the demo photos so the demo works offline (DEMO_CACHE=1).

RescueGrid by InitialCommitSiri.
Default: writes the hand-checked triage from demo/seed.json for each photo's current SHA-256.
--live:  calls Gemini (GEMINI_API_KEY) with the hazard's structured-output schema and caches that instead.
Re-run whenever a demo photo changes (the hash changes).

Usage:  python scripts/build_demo_cache.py [--live]
"""

from __future__ import annotations

import json
import sys

from _common import ROOT, load_seed

from app.config import get_settings
from app.hazards.loader import get_hazard
from app.llm.cache import put_cached, sha256
from app.llm.schemas import triage_output_schema
from app.agents.intake import intake_instruction
from app.models import Triage


def live_triage(hazard, data: bytes, text: str | None) -> dict:
    from google import genai
    from google.genai import types

    s = get_settings()
    client = genai.Client(api_key=s.gemini_api_key)
    resp = client.models.generate_content(
        model=s.gemini_model,
        contents=[types.Part.from_bytes(data=data, mime_type="image/jpeg"), f"Reporter text: {text or '-'}"],
        config=types.GenerateContentConfig(
            system_instruction=intake_instruction(hazard),
            response_mime_type="application/json",
            response_json_schema=triage_output_schema(hazard),
            temperature=0.2,
        ),
    )
    return Triage.model_validate(json.loads(resp.text)).model_dump(mode="json")


def main() -> int:
    live = "--live" in sys.argv
    seed = load_seed()
    hazard = get_hazard(seed["hazard"])
    for d in seed["demo_incidents"]:
        p = ROOT / d["photo"]
        if not p.is_file():
            print(f"missing {d['photo']}; run scripts/make_placeholder_photos.py")
            continue
        data = p.read_bytes()
        digest = sha256(data)
        if live:
            triage = live_triage(hazard, data, d.get("reporter_text"))
            source = f"gemini:{get_settings().gemini_model}"
        else:
            triage = Triage.model_validate(d["triage"]).model_dump(mode="json")
            source = "seed.json (hand-checked)"
        out = put_cached("triage", digest, triage, {"photo": d["photo"], "source": source, "hazard": hazard.id})
        print(f"{d['photo']} -> {out.relative_to(ROOT)} ({source})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
