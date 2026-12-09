"""Runtime settings for RescueGrid by InitialCommitSiri (read from env / .env)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path


def _find_root() -> Path:
    """Repo root locally, /app in the container. Holds shared/, geo/, demo/."""
    env = os.getenv("RESCUEGRID_ROOT")
    if env:
        return Path(env).resolve()
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "shared" / "hazards").is_dir():
            return parent
    return here.parents[1]


ROOT = _find_root()


def _load_dotenv() -> None:
    """Minimal .env loader (no extra dependency). Existing env vars win."""
    for candidate in (ROOT / ".env", ROOT / "services" / "api" / ".env"):
        if not candidate.is_file():
            continue
        for raw in candidate.read_text(encoding="utf-8").splitlines():
            line = raw.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, _, value = line.partition("=")
            key, value = key.strip(), value.strip().strip('"').strip("'")
            if key and key not in os.environ and value != "":
                os.environ[key] = value


def _flag(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None or value == "":
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True)
class Settings:
    root: Path
    gemini_api_key: str | None
    gemini_model: str
    gemini_live_model: str
    demo_cache: bool
    mock_gemini: bool
    hazard: str
    routes_api_key: str | None
    gcp_project_id: str | None
    use_firestore: bool
    cors_origins: list[str] = field(default_factory=list)

    @property
    def gemini_enabled(self) -> bool:
        return bool(self.gemini_api_key) and not self.mock_gemini


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    _load_dotenv()
    return Settings(
        root=ROOT,
        gemini_api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or None,
        gemini_model=os.getenv("GEMINI_MODEL") or "gemini-2.5-flash",
        gemini_live_model=os.getenv("GEMINI_LIVE_MODEL") or "gemini-live-2.5-flash-preview",
        demo_cache=_flag("DEMO_CACHE", True),
        mock_gemini=_flag("MOCK_GEMINI", False),
        hazard=os.getenv("HAZARD") or "flood",
        routes_api_key=os.getenv("GOOGLE_ROUTES_API_KEY") or None,
        gcp_project_id=os.getenv("GCP_PROJECT_ID") or None,
        use_firestore=_flag("USE_FIRESTORE", False),
        cors_origins=[o.strip() for o in (os.getenv("CORS_ORIGINS") or "*").split(",") if o.strip()],
    )
