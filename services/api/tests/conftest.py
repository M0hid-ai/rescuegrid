"""Test config: force offline, deterministic mode before the app is imported."""

import os
import sys
from pathlib import Path

os.environ["MOCK_GEMINI"] = "1"
os.environ["DEMO_CACHE"] = "1"
os.environ["USE_FIRESTORE"] = "0"
os.environ["GOOGLE_ROUTES_API_KEY"] = ""
os.environ["SOLVER_TIME_LIMIT_S"] = "0.5"
os.environ["HAZARD"] = "flood"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
