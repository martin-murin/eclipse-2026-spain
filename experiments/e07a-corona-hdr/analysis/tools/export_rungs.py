#!/usr/bin/env python3
"""Render each rung stack to a JPEG with a consistent stretch.

    python3 analysis/tools/export_rungs.py
    python3 analysis/tools/export_rungs.py --target 0.30 --size 3000
    python3 analysis/tools/export_rungs.py --radius 1.2      match further out
    python3 analysis/tools/export_rungs.py --fit-only        print, write nothing

Writes out/rung-images/<rung>.jpg (+ .fit if --keep-fits).

WHAT "CONSISTENT" MEANS HERE

  The five rungs span 12 EV, so no single stretch can serve them all -- a
  common curve would leave 1/4000 black and 1 s white. Autostretch is the
  opposite problem: it adapts per image, so differences between rungs come out
  looking like differences in the data when they are differences in the
  stretch.

  What is held constant is the RULE, not the numbers:

    black point   sky median + `--sigma` x sky sigma, measured per rung
    midtone       chosen so the corona at 1.5 solar radii lands on `--target`

  Every rung is then rendered by the same recipe applied to its own
  statistics. The results are comparable to each other: the same feature at
  the same radius reaches the same screen brightness, and what differs between
  the images is what the exposure actually recorded.

  The radius is measured from the fitted lunar disc, not assumed.
"""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import numpy as np

import discfit
import fitsio
import frames
import siril

DEST = frames.OUT / "rung-images"
RADIUS = 1.05         # solar radii at which brightness is matched between rungs
# 1.05, not further out: the 1/4000 rung falls below its own noise floor beyond
# ~1.1 solar radii, so there is nothing there to match. Signal-to-floor at 1.05
# is 3.0 for ev-06 and 20-110 for the rest.


def midtone_for(x, target):
    """Invert Siril's MTF: which midtone maps x to target?"""
    return ((target - 1) * x) / ((2 * target - 1) * x - target)


def main(argv):
    def opt(f, d):
        return float(argv[argv.index(f) + 1]) if f in argv else d
    target = opt("--target", 0.25)
    radius = opt("--radius", RADIUS)
    sigma_k = opt("--sigma", 3.0)
    size = int(opt("--size", 2000))
    keep = "--keep-fits" in argv
    DEST.mkdir(parents=True, exist_ok=True)

    print(f"  matching brightness at {radius} solar radii to {target}\n")
    print(f"  {'rung':7} {'shutter':8} {'sky':>11} {'at 1.5 Rsun':>12} "
          f"{'lo':>11} {'mid':>9}")
    for ev, shutter in frames.RUNGS:
        rung = frames.rung_name(ev)
        src = frames.OUT / f"stack-{rung}" / f"{rung}_linear.fit"
        if not src.exists():
            print(f"  {rung:7} (no stack)"); continue
        data, hdr = fitsio.read(src)
        g = data.mean(axis=0).astype(np.float32)

        pts, angs = discfit.edge_points(g[::2, ::2], 2)
        cx, cy, rdisc, *_ = discfit.robust(pts, angs)
        yy, xx = np.mgrid[0:g.shape[0], 0:g.shape[1]]
        rad = np.hypot(yy - cy, xx - cx) / rdisc

        sky = float(np.median(g[100:1000, 100:1000]))
        sig = float(g[100:1000, 100:1000].std())
        lo = sky + sigma_k * sig
        ring = float(np.median(g[(rad > radius - 0.03) & (rad < radius + 0.03)]))
        x = max((ring - lo) / max(1.0 - lo, 1e-9), 1e-6)
        mid = float(np.clip(midtone_for(x, target), 1e-4, 0.9))

        print(f"  {rung:7} {shutter:8} {sky:11.6f} {ring:12.6f} "
              f"{lo:11.6f} {mid:9.5f}")
        if "--fit-only" in argv:
            continue
        cmds = [f"load {src}", f"mtf {lo:.8f} {mid:.6f} 1.0", "rmgreen"]
        if keep:
            cmds.append(f"save {DEST / rung}")
        cmds += [f"resample -width={size}", f"savejpg {DEST / rung} 92"]
        siril.run(cmds, cwd=DEST, quiet=True)

    if "--fit-only" not in argv:
        print(f"\n  -> {DEST}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
