#!/usr/bin/env python3
"""Measure where the Moon sits in each frame. No images out.

    python3 analysis/02_align.py            measure, write out/shifts.json
    python3 analysis/02_align.py --check    measure and report, write nothing
    python3 analysis/02_align.py --blur 12  a different smoothing radius

The camera moved a lot: the disc centre wanders over roughly 140 px during the
8 s run, with steps up to 130 px between frames 0.22 s apart. At 500 mm that is
about 4 arcminutes -- a small nudge of a long lens, and entirely expected from
a thumb on the shutter button.

WHY THE DISC AND NOT CROSS-CORRELATION

  Correlating the corona does not work here. Its peak stands only 5-7% above
  the correlation surface 10 px away, so the fit has nothing to lock onto and
  returns a trajectory that jumps 40 px back and forth between consecutive
  frames -- physically impossible, and a warning that the number is noise.

  The disc is a different kind of feature: a hard edge with a known shape, fitted
  from 720 rays at once. It gives an ABSOLUTE position per frame, so nothing
  accumulates, and it comes with its own check -- the fitted radius must stay
  constant. It does, to 0.3 px across the sequence.

WHY THE FRAME IS BLURRED FIRST, AND WHY IT MATTERS SO MUCH

  Per pixel the corona is far below the noise. Fitting the disc on a raw frame
  fails completely (median deviation 256 px against a true radius of 505). An
  8 px blur is enough to bring the limb out and the same fit lands at 2.6 px.

  The corona is not faint in aggregate -- averaged over a radial bin it sits
  hundreds of standard errors above sky. It is faint per pixel, which is why the
  eye sees the disc immediately while a per-pixel statistic says there is
  nothing there. The blur is what lets the fit integrate the way the eye does.
"""
import json
import sys
import importlib.util as _u
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter

import fitsio
import frames

# discfit is e07a's, and it is generic: fit a circle to a limb. Loaded by path
# rather than sys.path because e07a's analysis directory also holds a frames.py,
# which would shadow this experiment's.
_s = _u.spec_from_file_location(
    "discfit", Path(__file__).resolve().parents[2]
    / "e07a-corona-hdr" / "analysis" / "discfit.py")
discfit = _u.module_from_spec(_s); _s.loader.exec_module(discfit)

BLUR = 8
MAX_DEV = 20.0          # median|dev| above this means the fit did not find a limb


def fit(path, blur):
    g = gaussian_filter(fitsio.read(path)[0].astype(np.float32).mean(axis=0), blur)
    pts, angs = discfit.edge_points(g[::2, ::2], 2)
    cx, cy, r, _, _, dev, _ = discfit.robust(pts, angs)
    return float(cx), float(cy), float(r), float(np.median(np.abs(dev)))


def main(argv):
    blur = float(argv[argv.index("--blur") + 1]) if "--blur" in argv else BLUR
    fs = sorted(frames.CALIBRATED.glob("*.fit"))
    if not fs:
        raise SystemExit(f"  nothing in {frames.CALIBRATED} -- run 01_calibrate.py")

    print(f"  fitting the lunar disc on {len(fs)} frames, blurred {blur:g} px\n")
    print(f"  {'frame':11} {'cx':>9} {'cy':>9} {'r':>7} {'dev':>6} {'step':>7}")
    fits, prev, bad = {}, None, []
    for f in fs:
        cx, cy, r, dev = fit(f, blur)
        step = float(np.hypot(cx - prev[0], cy - prev[1])) if prev else 0.0
        fits[f.stem] = dict(cx=cx, cy=cy, r=r, dev=dev)
        flag = ""
        if dev > MAX_DEV:
            bad.append(f.stem); flag = "   UNRELIABLE"
        print(f"  {f.stem:11} {cx:9.1f} {cy:9.1f} {r:7.1f} {dev:6.1f} {step:7.1f}{flag}")
        prev = (cx, cy)

    a = np.array([[v["cx"], v["cy"], v["r"]] for v in fits.values()])
    print(f"\n  {len(fs) - len(bad)}/{len(fs)} fits reliable")
    print(f"  centre wanders  cx {np.ptp(a[:,0]):.0f} px   cy {np.ptp(a[:,1]):.0f} px")
    # The radius is the check on the fit, not a result: it is physically fixed,
    # so scatter in it is scatter in the fit.
    print(f"  radius {a[:,2].mean():.1f} +/- {a[:,2].std():.2f} px "
          f"-- constant radius means the fit tracked the limb, not noise")
    if bad:
        raise SystemExit(f"\n  {len(bad)} frames did not fit: {', '.join(bad)}\n"
                         f"  try --blur {blur * 2:g}")

    # Shifts are relative to the mean centre rather than to frame 1: it keeps the
    # sequence centred in the crop instead of pushing it toward whichever
    # position the first frame happened to have.
    mx, my = float(a[:, 0].mean()), float(a[:, 1].mean())
    shifts = {k: [my - v["cy"], mx - v["cx"]] for k, v in fits.items()}
    d = np.array(list(shifts.values()))
    print(f"  shifts to apply: dy {d[:,0].min():+.0f}..{d[:,0].max():+.0f}   "
          f"dx {d[:,1].min():+.0f}..{d[:,1].max():+.0f}")

    if "--check" in argv:
        print("  --check: nothing written")
        return 0
    frames.SHIFTS.write_text(json.dumps(
        {"method": "lunar disc fit on a blurred copy", "blur_px": blur,
         "centre_mean": [mx, my], "radius_mean": float(a[:, 2].mean()),
         "note": "dy,dx to ADD to each frame to bring it to centre_mean",
         "fits": fits, "shifts_dy_dx": shifts}, indent=1))
    print(f"  -> {frames.SHIFTS}")

    # shifts.json is per-frame working data and lives in out/, which is not
    # tracked. The four numbers anyone quotes from it -- the wander, the disc
    # radius, the fit quality -- go somewhere that is, so a claim can re-derive
    # them without re-fitting 37 discs. See record/extract/alignment.py.
    dy = [v[0] for v in shifts.values()]; dx = [v[1] for v in shifts.values()]
    devs = sorted(f["dev"] for f in fits.values())
    meas = frames.EXPERIMENT / "measurements"
    meas.mkdir(exist_ok=True)
    (meas / "alignment.json").write_text(json.dumps({
        "source": "lunar disc fit per frame, 02_align.py",
        "frames": len(fits), "blur_px": blur,
        "wander_x_px": round(max(dx) - min(dx), 1),
        "wander_y_px": round(max(dy) - min(dy), 1),
        "disc_r_px": round(float(a[:, 2].mean()), 2),
        "fit_dev_median_px": round(devs[len(devs) // 2], 2),
    }, indent=1) + "\n")
    print(f"  -> {(meas / 'alignment.json').relative_to(frames.EXPERIMENT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
