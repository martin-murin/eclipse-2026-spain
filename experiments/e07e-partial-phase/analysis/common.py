"""Paths and frame access for the partial-phase bracket.

Three frames, one bracket, 20:29:43 true time -- twenty-six seconds before
second contact. The Sun is a hairline arc: the last sliver of photosphere
before totality, still behind the solar filter.

The bracket steps 1/4000, 1/500, 1/60 at f/8 ISO 400, which are e07a's ev-06,
ev-03 and ev+00 rungs exactly. That is what makes this set calibratable: every
master it needs already exists in e07a, shot on the same body, same lens, same
aperture, same session.

The filter is still on, so there is no corona here and no attempt to find one.
What the bracket buys is the arc's own dynamic range -- the crescent is bright
at its middle and fades to nothing at the cusps, and no single exposure holds
both ends.
"""
from pathlib import Path
import csv
import sys

EXPERIMENT = Path(__file__).resolve().parent.parent
DATA       = EXPERIMENT / "data"
OUT        = EXPERIMENT / "out"
E07A       = EXPERIMENT.parent / "e07a-corona-hdr"
MASTERS    = E07A / "out" / "masters"
E07B       = EXPERIMENT.parent / "e07b-beads-a7r3"
E07B_MASTERS = E07B / "out" / "masters"

sys.path.insert(0, str(E07A / "analysis"))


def rows():
    with open(DATA / "MANIFEST.csv", newline="") as fh:
        return list(csv.DictReader(fh))


def rung_name(ev):
    return f"ev{int(ev):+03d}"


def light(row):
    return (DATA / row["file"]).resolve()


def load(name):
    """A calibrated or merged frame, as (H, W, 3) in CAMERA orientation.

    Siril writes FITS bottom-up, so its arrays are upside down relative to the
    frame as shot. Flipping here, at the one point where Siril's output enters
    the pipeline, keeps every step and every render the right way up; doing it
    per-render invites exactly one of them to be forgotten.
    """
    import numpy as np
    sys.path.insert(0, str(E07A / "analysis"))
    import fitsio
    data, _ = fitsio.read(OUT / name)
    return np.flipud(np.moveaxis(data, 0, -1))
