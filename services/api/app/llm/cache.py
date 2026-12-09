"""Demo cache: known demo photos (by SHA-256) return cached Gemini JSON from demo/cache/."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from app.config import get_settings


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def cache_dir() -> Path:
    return get_settings().root / "demo" / "cache"


def get_cached(kind: str, digest: str) -> dict | None:
    if not get_settings().demo_cache:
        return None
    p = cache_dir() / f"{digest}.json"
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except ValueError:
        return None
    return data.get(kind)


def put_cached(kind: str, digest: str, value: dict, meta: dict | None = None) -> Path:
    d = cache_dir()
    d.mkdir(parents=True, exist_ok=True)
    p = d / f"{digest}.json"
    data = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    data[kind] = value
    if meta:
        data.setdefault("_meta", {}).update(meta)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return p
