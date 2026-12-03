"""Where the polarisation map sits on e07a's corona.

e07a is the expedition's deep image: a different camera (Sony A7R III, 500 mm),
on an equatorial tracker rather than an alt-az mount, so the two frames differ
in scale, centre and roll. Nothing records either camera's roll.

  * centre -- the Moon's centre, found in the exported e07a image itself. It
    agrees with e07a's disc fit flipped top to bottom: the fit is in the merged
    FITS array's row order, the export in the camera's.
  * scale -- each camera's lunar radius in its own pixels: e07a's disc fit,
    and this experiment's limb fits.
  * roll -- the corona's brightness pattern around the Sun, relative to the
    median at each radius, unwrapped in position angle over 1.15-2.0 lunar
    radii and correlated over all rotations, mirrored and not.

The roll is measured on the exported image, so the result applies to the
export's pixel grid directly.

    python3 analysis/06_e07a.py

Writes measurements/e07a-match.json.
"""
import json
import sys
import warnings
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes, gaussian_filter, label, map_coordinates

sys.path.insert(0, str(Path(__file__).parent))
import common

warnings.filterwarnings("ignore", category=RuntimeWarning)
Image.MAX_IMAGE_PIXELS = None
EXPORT = common.EXPERIMENT.parents[1] / "export" / "corona-plain.jpg"
DOWN = 4
R_MATCH = (1.15, 2.0)                    # lunar radii


def unwrap(img, cx, cy, R, r, pa):
    """log10 brightness on (r, PA), minus its median at each r. PA 0 = up, 90 = left."""
    P, RR = np.meshgrid(np.radians(pa), r)
    v = map_coordinates(np.nan_to_num(img), [cy - RR * R * np.cos(P), cx - RR * R * np.sin(P)], order=1)
    v = np.log10(np.clip(v, 1e-6, None))
    return v - np.median(v, axis=1, keepdims=True)


def main():
    geo = json.loads((common.E07A / "measurements" / "disc-geometry.json").read_text())
    im = Image.open(EXPORT).convert("L")
    W, H = im.size
    L = (np.asarray(im.resize((W // DOWN, H // DOWN), Image.LANCZOS), float) / 255) ** 2.2   # sRGB-ish to linear
    S = gaussian_filter(L, 2)
    ring = S > 0.3 * np.percentile(S, 99.5)
    hole = binary_fill_holes(ring) & ~ring
    lab, _ = label(hole)
    disc = lab == np.argmax(np.bincount(lab.ravel())[1:]) + 1
    yy, xx = np.nonzero(disc)
    found = (xx.mean() * DOWN, yy.mean() * DOWN)
    fit = (geo["cx"], H - 1 - geo["cy"])
    if np.hypot(found[0] - fit[0], found[1] - fit[1]) > 15:
        raise SystemExit(f"  Moon in export at {found}, disc fit flipped gives {fit}: they should agree")
    cx, cy, R = fit[0] / DOWN, fit[1] / DOWN, geo["r_px"] / DOWN

    D = np.load(common.OUT / "stokes.npz")
    rs = D["rs"]
    c = np.unravel_index(np.nanargmin(rs), rs.shape)
    Rb = float(D["sun_radius_px"]) / int(D["bin"]) * common.MOON_RADIUS_ARCSEC / common.SUN_RADIUS_ARCSEC
    r = np.linspace(*R_MATCH, 40)
    pa = np.arange(0, 360, 1.0)
    d = unwrap(D["I"], c[1] + 0.5, c[0] + 0.5, Rb, r, pa)
    d[~np.isfinite(d)] = 0

    def corr(rot, mirror=False):
        p = (-pa if mirror else pa) + rot
        return np.corrcoef(d.ravel(), unwrap(L, cx, cy, R, r, p % 360).ravel())[0, 1]

    coarse = {m: np.array([corr(s, m) for s in range(360)]) for m in (False, True)}
    best = {m: int(np.argmax(v)) for m, v in coarse.items()}
    s0 = best[False]
    fine = np.arange(s0 - 2, s0 + 2.01, 0.1)
    cf = np.array([corr(f) for f in fine])
    rot = float(fine[np.argmax(cf)])
    away = max(coarse[False][s] for s in range(360) if min(abs(s - s0), 360 - abs(s - s0)) > 30)
    halves = {}
    for lo, hi in ((1.15, 1.5), (1.5, 2.0)):
        rr = np.linspace(lo, hi, 20)
        dd = unwrap(D["I"], c[1] + 0.5, c[0] + 0.5, Rb, rr, pa)
        dd[~np.isfinite(dd)] = 0
        v = [np.corrcoef(dd.ravel(), unwrap(L, cx, cy, R, rr, (pa + f) % 360).ravel())[0, 1] for f in fine]
        halves[f"{lo}-{hi}"] = {"rotation_deg": round(float(fine[int(np.argmax(v))]), 1), "corr": round(float(max(v)), 3)}

    out = {"export": str(EXPORT.relative_to(common.EXPERIMENT.parents[1])),
           "moon_centre_export_px": [round(fit[0], 2), round(fit[1], 2)],
           "moon_centre_found_px": [round(found[0], 1), round(found[1], 1)],
           "moon_r_export_px": round(geo["r_px"], 2),
           "rotation_deg": round(rot, 1), "rotation_meaning": "e07a PA = e01 PA + rotation",
           "corr": round(float(cf.max()), 3), "corr_mirrored": round(float(coarse[True].max()), 3),
           "corr_best_beyond_30deg": round(float(away), 3), "by_radius": halves}
    (common.MEASURE / "e07a-match.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"  Moon in export ({found[0]:.0f}, {found[1]:.0f}); disc fit, flipped ({fit[0]:.0f}, {fit[1]:.0f})")
    print(f"  rotation {rot:.1f} deg (corr {cf.max():.3f}); mirrored best {coarse[True].max():.3f}; "
          f"best beyond 30 deg {away:.3f}; by radius {halves}")
    print("  -> measurements/e07a-match.json")


if __name__ == "__main__":
    main()
