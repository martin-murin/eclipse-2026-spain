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

    Siril writes FITS bottom-up and says so in ROWORDER; files this pipeline
    writes itself (merged.fit) are already in camera orientation and carry no
    ROWORDER. The flip is therefore decided by the header, not assumed. The
    first version flipped unconditionally, which turned merged.fit upside down
    a second time -- every crescent render came out inverted, and a limb fit
    against it put the solar edge at 453 px instead of 481.
    """
    import numpy as np
    sys.path.insert(0, str(E07A / "analysis"))
    import fitsio
    data, hdr = fitsio.read(OUT / name)
    rgb = np.moveaxis(data, 0, -1)
    return np.flipud(rgb) if "BOTTOM-UP" in str(hdr.get("ROWORDER", "")) else rgb
