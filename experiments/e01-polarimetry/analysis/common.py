"""Paths, frames and calibration for the polarimeter run.

A Nikon D3200 behind a 600 mm lens at f/16, ISO 200, with a linear polariser
in front of the lens. Four sets, one per polariser position, each a seven-rung
ladder 1/2000 s to 1/30 s in 1 EV steps: 28 lights over 59 s of totality,
20:30:30-20:31:29 true time. The polariser was turned by 45 degrees between
sets; which way it was mounted, and so which way the turn went in the image,
was not recorded and is measured in 02_lobes.py.

28 darks, one per light at the same set and rung, were shot about fifty
minutes later. At 1/30 s and shorter they hold no dark current worth the name,
so they are bias frames in practice, and the four darks of a rung are combined
into one master for it.

There are no flats. A flat fixed to the camera multiplies all four polariser
positions alike, so it cancels from the polarisation degree and angle.

Raws go in through Siril and stay as the CFA mosaic. Each 2x2 Bayer cell is
then binned into one pixel -- R, the mean of the two G, B -- which keeps every
value a linear count with no interpolation between pixels: 3008 x 2000 at
2.66 arcsec per pixel.
"""
from pathlib import Path
import csv
from collections import defaultdict
import sys

import numpy as np
from scipy.ndimage import binary_fill_holes, gaussian_filter, label, map_coordinates

EXPERIMENT = Path(__file__).resolve().parent.parent
DATA       = EXPERIMENT / "data"
OUT        = EXPERIMENT / "out"
CFA        = OUT / "cfa"
MEASURE    = EXPERIMENT / "measurements"
E07A       = EXPERIMENT.parent / "e07a-corona-hdr"

sys.path.insert(0, str(E07A / "analysis"))
import fitsio  # noqa: E402

SKY_R = 2.6                  # lunar radii; beyond this the 1/30 s frames record sky, not corona
SATURATION = 3900.0          # 12-bit raw, clipped at 4095; leave margin for the nonlinearity below it


def rows(kind=None):
    with open(DATA / "MANIFEST.csv", newline="") as fh:
        r = list(csv.DictReader(fh))
    return [x for x in r if kind is None or x["frame_type"] == kind]


def lights():
    return rows("light")


def stem(row):
    return Path(row["file"]).stem


def cfa(row):
    """Raw mosaic as (H, W) float, in CAMERA orientation (Siril writes bottom-up)."""
    data, hdr = fitsio.read(CFA / f"{stem(row)}.fit")
    x = data[0]
    return np.flipud(x) if "BOTTOM-UP" in str(hdr.get("ROWORDER", "")) else x


def bayer(row):
    """Bayer pattern of the camera-orientation mosaic.

    Siril's BAYERPAT describes the image top-down even though it stores it
    bottom-up; with 4012 rows the flip changes row parity, so the stored array
    reads GBRG. Checked on DSC_0179: after the flip, the plane BAYERPAT calls R
    is the one where the prominence is brightest, and the two it calls G agree
    to within a few per cent on every frame with enough corona to compare.
    """
    _, hdr = fitsio.read(CFA / f"{stem(row)}.fit")
    return hdr.get("BAYERPAT", "").strip("' ")


def planes(x, pattern):
    """The four Bayer planes of a camera-orientation mosaic, keyed by colour."""
    out = {}
    for (dy, dx), c in zip(((0, 0), (0, 1), (1, 0), (1, 1)), pattern):
        out.setdefault(c, []).append(x[dy::2, dx::2])
    return out


def superpixel(x, pattern):
    """2x2 Bayer cells to (H/2, W/2, 3) linear RGB; G is the mean of the two."""
    p = planes(x, pattern)
    return np.stack([np.mean(p[c], axis=0) for c in "RGB"], axis=-1)


def masters():
    """Per-rung mean of the four darks, and a hot-pixel mask from all of them."""
    darks = defaultdict(list)
    for r in rows("dark"):
        darks[r["rung"]].append(cfa(r))
    m = {k: np.mean(v, axis=0) for k, v in darks.items()}
    allm = np.mean(list(m.values()), axis=0)
    hot = allm > 5.0                     # read noise is 0.75 DN; these are dead-certain outliers
    return m, hot


def luminance(row, master, hot):
    """Dark-subtracted superpixel R+G+B, hot cells set to NaN. (H/2, W/2)."""
    x = cfa(row) - master[row["rung"]]
    L = superpixel(x, bayer(row)).sum(-1)
    h = hot[0::2, 0::2] | hot[0::2, 1::2] | hot[1::2, 0::2] | hot[1::2, 1::2]
    L[h] = np.nan
    return L


def circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    c, *_ = np.linalg.lstsq(A, x ** 2 + y ** 2, rcond=None)
    return c[0], c[1], float(np.sqrt(c[2] + c[0] ** 2 + c[1] ** 2))


def moon(L):
    """Centre and radius of the Moon's limb.

    Seeded from the dark disc -- the hole inside the bright ring -- then refined
    on the steepest outward rise along 720 rays, with robust rejection. The
    image is clipped at its 99th percentile first, so the prominence, ten times
    brighter than the corona beside it, cannot claim the edge.
    """
    S = gaussian_filter(np.nan_to_num(L), 3)
    ring = S > 0.3 * np.percentile(S, 99)
    hole = binary_fill_holes(ring) & ~ring
    lab, _ = label(hole)
    disc = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
    yy, xx = np.nonzero(disc)
    cx, cy, R = xx.mean(), yy.mean(), float(np.sqrt(disc.sum() / np.pi))
    Sc = np.minimum(S, np.percentile(S, 99))
    th = np.linspace(0, 2 * np.pi, 720, endpoint=False)
    for _ in range(4):
        rr = np.arange(R - 40, R + 40, 0.25)
        X = cx + rr[None] * np.cos(th[:, None])
        Y = cy + rr[None] * np.sin(th[:, None])
        k = np.gradient(map_coordinates(Sc, [Y, X], order=1), axis=1).argmax(1)
        ex, ey = X[np.arange(720), k], Y[np.arange(720), k]
        ok = np.ones(720, bool)
        for _ in range(6):
            cx, cy, R = circle(ex[ok], ey[ok])
            res = np.hypot(ex - cx, ey - cy) - R
            s = 1.4826 * np.median(np.abs(res[ok] - np.median(res[ok])))
            ok = np.abs(res) < 3 * max(s, 0.3)
    return float(cx), float(cy), R, float(np.std(res[ok]))


def desky(L, cx, R):
    """Subtract each row's median over the columns beyond SKY_R lunar radii."""
    cols = np.abs(np.arange(L.shape[1]) - cx) > SKY_R * R
    sky = np.nanmedian(L[:, cols], axis=1)
    return L - sky[:, None], float(np.nanmedian(sky))


def pa_map(shape, cx, cy):
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    dx, dy = xx - cx, yy - cy
    return np.hypot(dx, dy), np.degrees(np.arctan2(-dx, -dy)) % 360


# The Moon against the Sun, from JPL DE440s at the site (Skyfield, topocentric;
# computed for e05's limb speed). Radii are the apparent ones at 20:31 CEST.
MOON_RADIUS_ARCSEC = 978.54
SUN_RADIUS_ARCSEC  = 947.07
MOON_SPEED_ARCSEC_S = 0.602          # relative to the Sun, 0.6015 at C2 to 0.6026 at C3
MID_ECLIPSE = "2026-08-12T20:31:00"  # true time (CEST) of closest approach, 1.0 arcsec apart


def axes():
    """Measured polariser axis of each set, degrees PA, from 02_lobes.py.

    The weighted mean over both rungs and all three annuli, by the fit errors.
    """
    import json
    d = json.loads((MEASURE / "lobes.json").read_text())
    out = {}
    for k in ("1", "2", "3", "4"):
        v = [(a["sets"][k]["axis_pa"], a["sets"][k]["lobe_pa_err"])
             for r in d["rungs"].values() for a in r["annuli"]]
        x = np.unwrap(np.radians([2 * a for a, _ in v])) / 2
        w = 1 / np.array([e for _, e in v]) ** 2
        out[int(k)] = float(np.degrees((w * x).sum() / w.sum()) % 180)
    return out


def null_vector(theta_deg):
    """The combination of the four sets that no (I, Q, U) can produce.

    Four angles measure three Stokes parameters, so one combination of the
    frames must vanish for any polarisation at all. Whatever it contains is
    noise, misregistration, or a change between sets that is not polarisation.
    """
    t = np.radians(theta_deg)
    M = 0.5 * np.c_[np.ones(len(t)), np.cos(2 * t), np.sin(2 * t)]
    return np.linalg.svd(M.T)[2][-1], M
