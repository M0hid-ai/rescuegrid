"""Read GPS coordinates from photo EXIF (second choice after device GPS)."""

from __future__ import annotations

import io

import piexif
from PIL import Image


def _to_deg(dms) -> float:
    d, m, s = (n / den if den else 0.0 for n, den in dms)
    return d + m / 60.0 + s / 3600.0


def gps_from_exif(data: bytes) -> tuple[float, float] | None:
    try:
        img = Image.open(io.BytesIO(data))
        raw = img.info.get("exif")
        if not raw:
            return None
        gps = piexif.load(raw).get("GPS") or {}
        lat = gps.get(piexif.GPSIFD.GPSLatitude)
        lng = gps.get(piexif.GPSIFD.GPSLongitude)
        if not lat or not lng:
            return None
        la = _to_deg(lat) * (-1 if gps.get(piexif.GPSIFD.GPSLatitudeRef) in (b"S", "S") else 1)
        ln = _to_deg(lng) * (-1 if gps.get(piexif.GPSIFD.GPSLongitudeRef) in (b"W", "W") else 1)
        if -90 <= la <= 90 and -180 <= ln <= 180 and not (la == 0 and ln == 0):
            return round(la, 6), round(ln, 6)
    except Exception:
        return None
    return None
