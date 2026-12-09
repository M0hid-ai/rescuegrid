"""Write GPS EXIF into the demo photos from demo/seed.json.

RescueGrid by InitialCommitSiri.
Usage:  python scripts/write_exif.py            # all demo photos in seed.json
        python scripts/write_exif.py PHOTO LAT LNG
"""

from __future__ import annotations

import sys
from fractions import Fraction

import piexif

from _common import ROOT, load_seed


def _dms(value: float) -> tuple:
    value = abs(value)
    d = int(value)
    m_full = (value - d) * 60
    m = int(m_full)
    s = Fraction((m_full - m) * 60).limit_denominator(10000)
    return ((d, 1), (m, 1), (s.numerator, s.denominator))


def write_gps(path: str, lat: float, lng: float) -> None:
    try:
        exif = piexif.load(path)
    except Exception:
        exif = {"0th": {}, "Exif": {}, "GPS": {}, "1st": {}, "thumbnail": None}
    exif["GPS"] = {
        piexif.GPSIFD.GPSVersionID: (2, 3, 0, 0),
        piexif.GPSIFD.GPSLatitudeRef: b"N" if lat >= 0 else b"S",
        piexif.GPSIFD.GPSLatitude: _dms(lat),
        piexif.GPSIFD.GPSLongitudeRef: b"E" if lng >= 0 else b"W",
        piexif.GPSIFD.GPSLongitude: _dms(lng),
    }
    piexif.insert(piexif.dump(exif), path)


def main(argv: list[str]) -> int:
    if len(argv) == 4:
        write_gps(argv[1], float(argv[2]), float(argv[3]))
        print(f"wrote GPS to {argv[1]}")
        return 0
    for inc in load_seed()["demo_incidents"]:
        p = ROOT / inc["photo"]
        if not p.is_file():
            print(f"missing {p}, skipped")
            continue
        write_gps(str(p), inc["location"]["lat"], inc["location"]["lng"])
        print(f"wrote GPS {inc['location']} -> {inc['photo']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
