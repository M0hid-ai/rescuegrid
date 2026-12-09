"""Uploaded media storage (local disk; ephemeral on Cloud Run, fine for the demo)."""

from __future__ import annotations

import re
from pathlib import Path

from app.config import get_settings

SAFE = re.compile(r"^[a-zA-Z0-9._-]+$")
EXT = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp", "audio/webm": ".webm", "audio/ogg": ".ogg", "audio/wav": ".wav", "audio/mpeg": ".mp3", "audio/mp4": ".m4a"}


def media_dir() -> Path:
    d = get_settings().root / "services" / "api" / ".cache" / "media"
    d.mkdir(parents=True, exist_ok=True)
    return d


def save_media(name_stem: str, data: bytes, mime: str) -> str:
    ext = EXT.get(mime.split(";")[0].strip(), ".bin")
    name = f"{name_stem}{ext}"
    (media_dir() / name).write_bytes(data)
    return f"/media/{name}"


def media_path(name: str) -> Path | None:
    if not SAFE.match(name):
        return None
    p = media_dir() / name
    if p.is_file():
        return p
    demo = get_settings().root / "demo" / "photos" / name
    return demo if demo.is_file() else None
