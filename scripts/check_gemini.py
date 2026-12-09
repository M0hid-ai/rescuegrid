"""Check the Gemini setup for RescueGrid by InitialCommitSiri: key, model IDs, Live token minting.

Usage:  services/api/.venv/Scripts/python scripts/check_gemini.py      (Windows)
        services/api/.venv/bin/python scripts/check_gemini.py          (macOS/Linux)
Never prints the key.
"""

from __future__ import annotations

import sys

from _common import ROOT  # noqa: F401  (adds services/api to sys.path)

from app.config import get_settings
from app.hazards.loader import active_hazard


def main() -> int:
    s = get_settings()
    if not s.gemini_api_key:
        print("FAIL  GEMINI_API_KEY is not set (put it in .env at the repo root)")
        return 1
    from google import genai

    client = genai.Client(api_key=s.gemini_api_key)
    ok = True
    try:
        names = [m.name.removeprefix("models/") for m in client.models.list()]
        print(f"OK    key works; {len(names)} models visible")
        for want, label in ((s.gemini_model, "GEMINI_MODEL"), (s.gemini_live_model, "GEMINI_LIVE_MODEL")):
            print(f"{'OK  ' if want in names else 'WARN'}  {label}={want} {'listed' if want in names else 'NOT listed: pick one from the list below'}")
        flash = [n for n in names if "flash" in n]
        live = [n for n in names if "live" in n or "native-audio" in n]
        print("      flash models:", ", ".join(sorted(flash)[:12]))
        print("      live models: ", ", ".join(sorted(live)[:12]))
    except Exception as exc:
        print(f"FAIL  listing models: {type(exc).__name__}: {str(exc)[:200]}")
        return 1
    try:
        r = client.models.generate_content(model=s.gemini_model, contents="Reply with the single word: ready")
        print(f"OK    generate_content on {s.gemini_model}: {r.text.strip()[:40]!r}")
    except Exception as exc:
        ok = False
        print(f"FAIL  generate_content on {s.gemini_model}: {type(exc).__name__}: {str(exc)[:200]}")
    try:
        from app.voice import create_live_token

        tok = create_live_token(active_hazard())
        print(f"OK    Live ephemeral token minted for {tok['model']} (expires {tok['expires_at']})")
    except Exception as exc:
        ok = False
        print(f"FAIL  Live token: {type(exc).__name__}: {str(exc)[:200]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
