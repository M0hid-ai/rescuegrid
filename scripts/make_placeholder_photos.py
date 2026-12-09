"""Generate clearly labelled PLACEHOLDER demo photos until real CC-licensed photos arrive.

RescueGrid by InitialCommitSiri. Overwrites only files that are missing unless --force.
Usage:  python scripts/make_placeholder_photos.py [--force]
"""

from __future__ import annotations

import sys

from PIL import Image, ImageDraw

from _common import ROOT, load_seed
from write_exif import write_gps

SCENES = {
    "rooftop": ((70, 110, 150), "Family on a rooftop, water at roof level"),
    "village_street": ((90, 120, 120), "Waist-deep water in a village street"),
    "injured_roadside": ((120, 110, 90), "People by the roadside, one injured"),
}


def make(path, key: str) -> None:
    color, caption = SCENES.get(key, ((100, 100, 100), key))
    img = Image.new("RGB", (960, 640), color)
    d = ImageDraw.Draw(img)
    # stylised water band + house so it isn't a flat card
    d.rectangle([0, 420, 960, 640], fill=(40, 80, 140))
    d.polygon([(380, 260), (580, 260), (620, 330), (340, 330)], fill=(150, 80, 60))
    d.rectangle([370, 330, 590, 430], fill=(200, 190, 170))
    for i in range(0, 960, 40):
        d.arc([i, 410, i + 40, 440], 180, 360, fill=(180, 210, 240), width=3)
    d.rectangle([0, 0, 960, 70], fill=(200, 30, 30))
    d.text((24, 22), "PLACEHOLDER IMAGE - replace with a real CC-licensed photo (see tasks/SUPPORT.md)", fill="white")
    d.text((24, 590), f"RescueGrid demo: {caption}", fill="white")
    img.save(path, "JPEG", quality=85)


def main() -> int:
    force = "--force" in sys.argv
    for inc in load_seed()["demo_incidents"]:
        p = ROOT / inc["photo"]
        p.parent.mkdir(parents=True, exist_ok=True)
        if p.exists() and not force:
            print(f"exists, kept: {inc['photo']}")
            continue
        make(p, inc["key"])
        write_gps(str(p), inc["location"]["lat"], inc["location"]["lng"])
        print(f"placeholder -> {inc['photo']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
