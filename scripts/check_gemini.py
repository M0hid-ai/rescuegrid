"""Check the Gemini setup for RescueGrid by InitialCommitSiri: key, model IDs, a real Live session.

Usage:  services/api/.venv/Scripts/python scripts/check_gemini.py      (Windows)
        services/api/.venv/bin/python scripts/check_gemini.py          (macOS/Linux)
Never prints the key.
"""

from __future__ import annotations

import asyncio
import os
import sys
import time

from _common import ROOT

_SYSTEM_KEY = os.environ.get("GEMINI_API_KEY")  # captured before app.config loads .env

from app.config import get_settings  # noqa: E402
from app.hazards.loader import active_hazard  # noqa: E402


def _dotenv_key() -> str | None:
    env = ROOT / ".env"
    if not env.is_file():
        return None
    for line in env.read_text(encoding="utf-8").splitlines():
        if line.strip().startswith("GEMINI_API_KEY="):
            return line.split("=", 1)[1].strip().strip('"').strip("'") or None
    return None


def _check_key_source() -> None:
    file_key = _dotenv_key()
    if _SYSTEM_KEY and file_key and _SYSTEM_KEY != file_key:
        print("WARN  GEMINI_API_KEY is also set in your system environment and it OVERRIDES .env.")
        print("      Remove it (PowerShell): [Environment]::SetEnvironmentVariable('GEMINI_API_KEY', $null, 'User')")
        print("      then restart VS Code / your terminal.")
    elif _SYSTEM_KEY and not file_key:
        print("INFO  using GEMINI_API_KEY from the system environment (none in .env)")


def _generate(client, model: str) -> tuple[bool, str]:
    last = ""
    for attempt in range(3):
        t = time.time()
        try:
            r = client.models.generate_content(model=model, contents="Reply with the single word: ready")
            return True, f"{r.text.strip()[:20]!r} in {time.time() - t:.1f}s"
        except Exception as exc:
            last = f"{type(exc).__name__}: {str(exc)[:160]}"
            if getattr(exc, "code", None) not in (429, 500, 503, 504):
                break
            time.sleep(2 * (attempt + 1))
    return False, last


async def _live_session(token: str, model: str) -> str:
    from google import genai

    client = genai.Client(api_key=token, http_options={"api_version": "v1alpha"})
    async with client.aio.live.connect(model=model) as sess:
        await sess.send_realtime_input(text="Say hello in one short sentence.")
        async for msg in sess.receive():
            sc = msg.server_content
            if sc and (sc.model_turn or sc.turn_complete):
                return "agent replied"
    return "session closed without a reply"


def main() -> int:
    _check_key_source()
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
        listed = s.gemini_model in names
        print(f"{'OK  ' if listed else 'WARN'}  GEMINI_MODEL={s.gemini_model} {'listed' if listed else 'NOT listed: pick one below'}")
        if not listed:
            print("      flash models:", ", ".join(sorted(n for n in names if "flash" in n)[:12]))
    except Exception as exc:
        print(f"FAIL  listing models: {type(exc).__name__}: {str(exc)[:200]}")
        return 1

    good, detail = _generate(client, s.gemini_model)
    print(f"{'OK  ' if good else 'FAIL'}  generate_content on {s.gemini_model}: {detail}")
    if not good:
        ok = False
        if "503" in detail or "429" in detail:
            print("      Model is overloaded or rate limited right now; the app falls back for 60 s and retries.")

    # Live models are often not returned by models.list(), so open a real session instead.
    try:
        from app.voice import create_live_token

        tok = create_live_token(active_hazard())
        print(f"OK    Live ephemeral token minted for {tok['model']}")
        result = asyncio.run(asyncio.wait_for(_live_session(tok["token"], tok["model"]), 30))
        print(f"OK    Live session on {tok['model']}: {result}")
    except Exception as exc:
        ok = False
        print(f"FAIL  Live ({s.gemini_live_model}): {type(exc).__name__}: {str(exc)[:200]}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
