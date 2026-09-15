"""The eclipse geometry every downstream script needs, as claims.

WHY THIS EXISTS

  `04_merge.py` fits the lunar disc and writes it to a `.params.txt` beside its
  output. That file lives in `out/`, which is not tracked, so anything wanting
  the number had to copy it -- and four scripts did, across three experiments:
  the ladder and Earth-scale figures, e07c's composite, e07d's landscape layer.
  Five literals of the same measurement, none of which would move if the disc
  fit changed.

  04_merge already warns against exactly this: an earlier version carried a
  hardcoded centre from an older set of stacks, the stacking changed, the disc
  moved 58 px, and the mask left a bright crescent along the limb. The number
  was right when it was written down and wrong afterwards.

  So the fit is committed to a small receipt and becomes claims here. The
  scripts import them from constants.py, which regenerates whenever the fit
  does, and `verify.py` fails if a copy drifts.

THE SCALE IS DERIVED, NOT MEASURED

  The disc is the MOON. Everything drawn to scale is against the SUN, and the
  two differ by this eclipse's magnitude -- the ratio of their apparent radii,
  1.0158, read from capture/settings.md rather than assumed to be 1.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DISC = ROOT / "experiments" / "e07a-corona-hdr" / "measurements" / "disc-geometry.json"
SETTINGS = ROOT / "experiments" / "e07a-corona-hdr" / "capture" / "settings.md"

SUN_KM, EARTH_KM = 696000.0, 12742.0


def claims():
    if not (DISC.exists() and SETTINGS.exists()):
        return {}
    d = json.loads(DISC.read_text())
    m = re.search(r"magnitude\s+([\d.]+)", SETTINGS.read_text())
    if not m:
        return {}
    mag = float(m.group(1))
    r_moon = d["r_px"]
    r_sun = r_moon / mag
    # eclipse.magnitude is read here to derive the scale but emitted by
    # circumstances.py, which owns the event's own facts. verify.py raises if two
    # extractors claim the same key, so this stays a read and not a claim.
    return {
        "disc.cx": round(d["cx"], 3),
        "disc.cy": round(d["cy"], 3),
        "disc.r_px": round(r_moon, 3),
        "disc.px_per_solar_radius": round(r_sun, 2),
        "disc.earth_px": round(EARTH_KM / SUN_KM * r_sun, 2),
    }
