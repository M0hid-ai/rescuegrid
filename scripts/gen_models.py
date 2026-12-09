"""Generate Pydantic v2 models and TypeScript types from shared/schemas/*.schema.json.

RescueGrid by InitialCommitSiri.

Usage (from repo root):
    services/api/.venv/Scripts/python scripts/gen_models.py      # Windows
    services/api/.venv/bin/python scripts/gen_models.py          # macOS/Linux
TypeScript types are produced by apps/web: `npm run gen:types`.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCHEMAS = ROOT / "shared" / "schemas"
OUT = ROOT / "services" / "api" / "app" / "models"

HEADER = '"""Generated from shared/schemas by scripts/gen_models.py. Do not edit by hand."""\n'


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    names = []
    for schema in sorted(SCHEMAS.glob("*.schema.json")):
        stem = schema.name.replace(".schema.json", "")
        target = OUT / f"{stem}.py"
        cmd = [
            sys.executable, "-m", "datamodel_code_generator",
            "--input", str(schema),
            "--input-file-type", "jsonschema",
            "--output", str(target),
            "--output-model-type", "pydantic_v2.BaseModel",
            "--target-python-version", "3.11",
            "--use-title-as-name",
            "--field-constraints",
            "--use-union-operator",
            "--use-standard-collections",
            "--use-schema-description",
            "--use-double-quotes",
            "--disable-timestamp",
            "--formatters", "builtin",
        ]
        subprocess.run(cmd, check=True)
        names.append(stem)
        print(f"generated {target.relative_to(ROOT)}")
    exports = {
        "incident": ["Incident", "IncidentLocation", "Triage", "Verification", "Priority"],
        "team": ["Team", "TeamLocation"],
        "assignment": ["Assignment", "Stop", "PathPoint"],
        "sitrep": ["Sitrep", "SitrepStats"],
        "plan": ["PlanMeta"],
        "hazard": ["HazardConfig", "TeamType", "SatelliteLayer", "PriorityWeights", "AccessRule"],
    }
    lines = [HEADER]
    all_names = []
    for mod, syms in exports.items():
        if mod in names:
            lines.append(f"from .{mod} import {', '.join(syms)}\n")
            all_names += syms
    lines.append(f"\n__all__ = {all_names!r}\n")
    (OUT / "__init__.py").write_text("".join(lines), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
