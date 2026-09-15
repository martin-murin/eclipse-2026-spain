"""Claims about exposure: what the corona needed, and what the ladder reached.

Computed, not measured -- but computed from a published table rather than from
first principles, so what is re-derived here is the arithmetic, not the
photometry. `method/exposure/corona_exposure.py` holds both; this file only
turns them into claims.

The coverage claims compare the table against the ladder ACTUALLY SHOT, read
from the manifest's EXIF columns rather than from an assumed bracket. That is
the comparison worth recording: not "what should we have shot", which is now
unanswerable, but "what did the frames we have reach".

A previous version of this file computed a base exposure from transcribed Q
values and got 1/4 s, four stops from the 1/60 that was shot. The frames refute
it: a 1/4 s base puts the long rung at 16 s, and the 1 s rung already saturates
the inner corona (F04). Deriving a number the data contradicts is worse than
quoting a table, which is why it now quotes the table.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "method" / "exposure"))

import corona_exposure as ce          # noqa: E402

MANIFEST = ROOT / "data" / "e07a-corona-hdr" / "MANIFEST.csv"

# The rig, and the one guess in it.
APERTURE, ISO = 8.0, 400
EXTINCTION_STOPS = 3.0        # ~6 deg altitude, airmass ~9. Assumed, not measured.


def shot_ladder():
    """The distinct shutter times actually recorded, fastest first."""
    with open(MANIFEST, newline="") as fh:
        rows = [r for r in csv.DictReader(fh) if r["frame_type"] == "light"]
    return sorted({float(r["shutter_s"]) for r in rows})


def claims():
    rungs = shot_ladder()
    cov = ce.coverage(base=None, fnum=APERTURE, iso=ISO,
                      extinction=EXTINCTION_STOPS, rungs=rungs)
    out = {
        "exposure.table": "Espenak corona guide, f/8 ISO 100",
        "exposure.extinction_stops": EXTINCTION_STOPS,
        "exposure.base_aperture": APERTURE,
        "exposure.base_iso": ISO,
        "exposure.rig_scale": round(ce.scale(APERTURE, ISO, EXTINCTION_STOPS), 4),
    }
    for name, c in cov.items():
        out[f"exposure.needed.{name}_s"] = round(c["needs_s"], 6)
        out[f"exposure.covered.{name}_stops"] = round(c["stops_off"], 2)
    out["exposure.uncovered"] = [n for n, c in cov.items() if not c["covered"]]
    return out
