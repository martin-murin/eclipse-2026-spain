#!/usr/bin/env python3
"""One frame: the eclipsed Sun at centre, the beads marching outward from it.

    python3 analysis/renders/radial.py                    8 phases, default spacing
    python3 analysis/renders/radial.py --n 6 --step 260
    python3 analysis/renders/radial.py --patch 560 --centre-gain 1.4
    python3 analysis/renders/radial.py --src processed/default

The arrangement in Petr Horalek's C2/C3 composites, reduced to the half this
data has: a central image of the eclipse, and the successive bead phases laid
out along the direction they actually occupy on the limb -- here 65 degrees up
and to the right, taken from the disc fit rather than chosen by eye.

WHAT IS COMPOSITED, AND WHAT IS NOT

  Only a patch around the bead arc is taken from each phase, not the whole
  frame. Offsetting whole frames would march eight copies of the lunar disc
  across the canvas; offsetting the arc alone leaves one disc at the centre
  with the phases radiating from it.

  Patches are combined with a maximum, not added: where two overlap the
  brighter wins, so a later, larger arc is not diluted by an earlier faint one.
  Each patch is feathered so its box does not print an edge.

THE CENTRE IS A PLACEHOLDER

  Right now it is one of these frames -- a dark limb with the chromosphere on
  it, and no corona, because a 1/4000 s exposure did not record one. The
  eventual centre is e07a's merged corona, which is 29 s earlier and would need
  its own registration. This version is for judging the layout.
"""
import json
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import numpy as np
from PIL import Image
from scipy.ndimage import rotate as ndrotate

import fitsio
import frames

DEFAULTS = dict(n=8, step=300.0, patch=520.0, feather=0.35, centre_gain=1.0,
                horizontal=1.0)


def load_rgb(p):
    return np.clip(np.moveaxis(fitsio.read(p)[0].astype(np.float32), 0, -1), 0, 1)


def upright(img, dcx, dcy, deg, side):
    """Pad so the disc sits at the array centre, then rotate about it.

    Laying the phases out horizontally means rotating the scene, since the beads
    sit 65 degrees up from the disc centre. Rotating each frame about the DISC
    rather than about the frame keeps the disc a disc and puts the beads due
    right of it; padding to a square first is what makes a plain rotation
    rotate about the point we want.

    The sky's true orientation is lost, which is what a composite of this kind
    always trades for legibility.
    """
    h, w = img.shape[:2]
    can = np.zeros((side, side, 3), np.float32)
    x0, y0 = int(side / 2 - dcx), int(side / 2 - dcy)
    xs, ys = max(0, x0), max(0, y0)
    sx, sy = max(0, -x0), max(0, -y0)
    ww, hh = min(w - sx, side - xs), min(h - sy, side - ys)
    can[ys:ys + hh, xs:xs + ww] = img[sy:sy + hh, sx:sx + ww]
    return ndrotate(can, deg, reshape=False, order=1, mode="constant", cval=0.0)


def geometry(src):
    S = json.loads(frames.SHIFTS.read_text())
    cxm, cym = S["centre_mean"]
    rad = S["radius_mean"]
    pr = (src / "params.txt").read_text()
    val = lambda k: int([l for l in pr.splitlines()
                         if l.startswith(k)][0].split("=")[1])
    return cxm - val("crop_x0"), cym - val("crop_y0"), rad


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        f = "--" + k
        if f in argv:
            p[k] = float(argv[argv.index(f) + 1])
    n, step, ps = int(p["n"]), p["step"], int(p["patch"])

    src = frames.OUT / (argv[argv.index("--src") + 1] if "--src" in argv
                        else "processed/wide")
    fs = sorted(src.glob("*.fit"))
    if not fs:
        raise SystemExit(f"  nothing in {src} -- run 03_process.py --name {src.name}")
    dcx, dcy, rad = geometry(src)

    # the bead arc in the last frame fixes the outward direction
    last = load_rgb(fs[-1]).mean(axis=2)
    yy, xx = np.nonzero(last > 0.9)
    bx, by = xx.mean(), yy.mean()
    v = np.array([bx - dcx, by - dcy]); u = v / np.hypot(*v)
    print(f"  disc centre ({dcx:.0f},{dcy:.0f})  bead at ({bx:.0f},{by:.0f})  "
          f"outward ({u[0]:+.2f},{u[1]:+.2f})")

    # Phases: frames with a real bead. Thresholding on the maximum picks up the
    # chromosphere, which is bright in every frame and is not a bead -- so this
    # counts near-white pixels instead, of which a chromosphere arc has almost
    # none and a bead has hundreds.
    lit = [f for f in fs if int((load_rgb(f).mean(axis=2) > 0.97).sum()) > 80]
    pick = [lit[i] for i in np.round(np.linspace(0, len(lit) - 1, n)).astype(int)]
    print(f"  {len(lit)} frames with a bead, using {n}: "
          f"{pick[0].stem} .. {pick[-1].stem}")

    if p["horizontal"]:
        deg = -np.degrees(np.arctan2(-u[1], u[0]))     # bring the beads to +x
        side = int(2 * (np.hypot(dcx, dcy) + rad + ps))
        print(f"  rotating {deg:+.1f} deg about the disc so the phases run "
              f"left to right")
        rot = {}
        for f in set(pick) | {fs[0]}:
            rot[f] = upright(load_rgb(f), dcx, dcy, deg, side)
        dcx = dcy = side / 2
        probe = rot[pick[-1]].mean(axis=2)
        yy, xx = np.nonzero(probe > 0.9)
        bx, by = xx.mean(), yy.mean()
        u = np.array([1.0, 0.0])
        print(f"    disc now at ({dcx:.0f},{dcy:.0f}), bead at ({bx:.0f},{by:.0f})")
        getf = lambda f: rot[f]
    else:
        getf = load_rgb

    base = getf(fs[0]) * p["centre_gain"]
    H, W = base.shape[:2]
    # The phases travel one way only, so the canvas grows only that way. Sizing
    # it symmetrically left half of it empty. A margin keeps the whole disc in
    # frame -- the crop was made for the beads, so the disc runs off its left.
    reach = step * n + ps / 2
    gx, gy = abs(u[0]) * reach, abs(u[1]) * reach
    mx = max(0, int(rad - dcx) + 40)
    my = max(0, int(rad - (H - dcy)) + 40)
    CW, CH = int(W + gx + mx), int(H + gy + my)
    canvas = np.zeros((CH, CW, 3), np.float32)
    ox = int(gx) + mx if u[0] < 0 else mx
    oy = int(gy) if u[1] < 0 else 0
    canvas[oy:oy + H, ox:ox + W] = base
    print(f"  canvas {CW}x{CH}")

    # a raised-cosine window so each patch fades out instead of ending in a box
    t = np.linspace(-1, 1, ps)
    g1 = np.clip((1 - np.abs(t)) / max(p["feather"], 1e-3), 0, 1)
    win = (0.5 - 0.5 * np.cos(np.pi * g1))[:, None] * \
          (0.5 - 0.5 * np.cos(np.pi * g1))[None, :]

    for k, f in enumerate(pick):
        img = getf(f)
        px, py = int(round(bx - ps / 2)), int(round(by - ps / 2))
        px, py = max(0, min(W - ps, px)), max(0, min(H - ps, py))
        patch = img[py:py + ps, px:px + ps].copy()
        # Each patch carries its own sky, a little above zero. Laid on a black
        # canvas with a maximum, that prints the patch's rectangle as a faintly
        # lighter box. Subtracting the patch's own floor -- measured in its
        # corners, away from the arc -- takes the background to black so only
        # the arc survives the blend.
        corners = np.concatenate([patch[:60, :60].reshape(-1, 3),
                                  patch[:60, -60:].reshape(-1, 3),
                                  patch[-60:, :60].reshape(-1, 3),
                                  patch[-60:, -60:].reshape(-1, 3)])
        patch = np.clip(patch - np.percentile(corners, 75, axis=0), 0, 1)
        patch *= win[..., None]
        dx, dy = u * step * (k + 1)
        qx = int(round(ox + px + dx)); qy = int(round(oy + py + dy))
        if qx < 0 or qy < 0 or qx + ps > CW or qy + ps > CH:
            print(f"    {f.stem}: outside the canvas, skipped"); continue
        sl = (slice(qy, qy + ps), slice(qx, qx + ps))
        canvas[sl] = np.maximum(canvas[sl], patch)

    # Padding to a square for the rotation leaves a lot of empty canvas above
    # and below; trim back to what actually has light in it, plus a margin.
    lum = canvas.mean(axis=2)
    ys, xs = np.nonzero(lum > 0.012)
    if len(ys):
        m = 60
        y1, y2 = max(0, ys.min() - m), min(canvas.shape[0], ys.max() + m)
        x1, x2 = max(0, xs.min() - m), min(canvas.shape[1], xs.max() + m)
        canvas = canvas[y1:y2, x1:x2]
        print(f"  trimmed to {canvas.shape[1]}x{canvas.shape[0]}")

    out = frames.MONTAGE
    out.mkdir(parents=True, exist_ok=True)
    stem = out / (f"beads_row_{n}_s{int(step)}" if p["horizontal"]
                  else f"beads_radial_{n}")
    im = Image.fromarray((np.clip(canvas, 0, 1) * 255 + 0.5).astype(np.uint8))
    im.save(stem.with_suffix(".jpg"), quality=94, subsampling=0)
    im.save(stem.with_suffix(".png"))
    print(f"  -> {stem}.jpg  ({im.size[0]}x{im.size[1]})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
