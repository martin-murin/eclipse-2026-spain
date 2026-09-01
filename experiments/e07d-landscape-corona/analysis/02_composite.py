#!/usr/bin/env python3
"""Build the finished landscape composite, or the layers to do it by hand.

    python3 analysis/02_composite.py                    all scales, gain 2.5
    python3 analysis/02_composite.py --scale 3 --gain 4
    python3 analysis/02_composite.py --layers           write GIMP layers too

Writes out/composite_x<N>.jpg, and with --layers also out/moon_x<N>.png and
out/corona_x<N>.png for assembling by hand.

THE MOON IS OPAQUE

  It blocks the sky behind it. A first version left the disc black and screened
  the whole layer, and black does nothing under Screen -- so the twilight sky
  showed straight through the Moon, which is the one part of the frame that
  must be darker than the sky rather than the same as it.

  So the composite is two operations, not one: the Moon is painted in as an
  opaque dark disc, and only then is the corona added on top.

BRIGHTNESS IS GAIN, NOT OPACITY

  Against a lit twilight sky the corona needs to be brighter than its
  surroundings to read at all. Lowering opacity or masking pushes the wrong
  way -- it blends the corona further into the sky. --gain multiplies the
  corona before it is added, which is the control that actually helps.

  Screen compresses hard at the top, so the brighter the sky the less a screen
  blend can lift it. --add uses straight addition instead, which keeps its
  contrast where Screen would flatten it.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
OUT = EXP / "out"
sys.path.insert(0, str(HERE))
import importlib
L = importlib.import_module("01_layer") if False else None       # noqa: F841

# gain 3.5 / gamma 0.65 chosen by sweeping both against the twilight sky. Gain
# alone tops out around 4 -- past that the inner ring clips to a white blob while
# the streamers are still lost in the sky. Gamma buys the streamers back. Past
# about 0.6 it starts lifting the layer's own noise floor instead of its signal.
SUN_XY = (1838.0, 1330.0)
SUN_R = 11.1
MOON_LEVEL = 0.035          # earthshine is faint but the Moon is not a hole
DEFAULTS = dict(gain=3.5, gamma=0.65, moon=MOON_LEVEL, feather=1.5, patch=90.0,
                fade0=3.0, fade1=4.2)
SCALES = (1, 2, 3, 5)


def inpaint_sun(img, cx, cy, rad):
    """Replace the phone's own sun with the sky that would be behind it.

    The sky here is a smooth gradient, banded horizontally, so each row across
    the patch is interpolated from the clean pixels either side of it. Cheaper
    and more even than cloning by hand, and it leaves no repeated texture.
    """
    out = img.copy()
    r = int(rad)
    y0, y1 = int(cy - r), int(cy + r)
    x0, x1 = int(cx - r), int(cx + r)
    left = img[y0:y1, x0 - 12:x0].mean(axis=1)
    right = img[y0:y1, x1:x1 + 12].mean(axis=1)
    w = np.linspace(0, 1, x1 - x0)[None, :, None]
    out[y0:y1, x0:x1] = left[:, None, :] * (1 - w) + right[:, None, :] * w
    # feather the seam
    m = np.zeros(img.shape[:2], np.float32)
    m[y0:y1, x0:x1] = 1.0
    m = gaussian_filter(m, r * 0.12)[..., None]
    return img * (1 - m) + out * m


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        if "--" + k in argv:
            p[k] = float(argv[argv.index("--" + k) + 1])
    want = [float(argv[argv.index("--scale") + 1])] if "--scale" in argv else SCALES
    add = "--add" in argv

    Image.MAX_IMAGE_PIXELS = None
    phone = next(q for q in (EXP / "20260812_203051.jpg",
                             OUT / "20260812_203051.jpg") if q.exists())
    base0 = np.asarray(Image.open(phone).convert("RGB"), np.float32) / 255.0
    H, W = base0.shape[:2]

    for s in want:
        lay = OUT / f"corona_x{s:g}.png"
        if not lay.exists():
            print(f"    x{s:g}: {lay.name} missing -- run 01_layer.py"); continue
        cor = np.asarray(Image.open(lay).convert("RGB"), np.float32) / 255.0

        # 1. take the phone's sun out
        img = inpaint_sun(base0, *SUN_XY, p["patch"])

        # 2. paint the Moon in, opaque
        rad = SUN_R * s
        yy, xx = np.mgrid[0:H, 0:W]
        d = np.hypot(yy - SUN_XY[1], xx - SUN_XY[0])
        edge = max(1.0, rad * 0.04)
        disc = np.clip((rad - d) / edge, 0, 1)[..., None]
        img = img * (1 - disc) + p["moon"] * disc

        # 3. add the corona
        #
        # Gain alone cannot win here. The inner corona reaches white long before
        # the outer streamers climb above a lit twilight sky, so turning gain up
        # clips the ring and still loses the streamers. A gamma below 1 lifts the
        # faint end far harder than the bright end, which is where the structure
        # that is being lost actually lives.
        g = cor ** p["gamma"] if p["gamma"] != 1.0 else cor

        # The corona layer is a finite square of a finite exposure, so it has an
        # edge and a noise floor. At gamma 1 both sit below the sky and never
        # show. Gamma lifts the faint end -- which is the point -- and lifts them
        # with it, printing a hard disc where the data stops. So the taper has to
        # be applied AFTER the gamma, over a wide enough span to hide the edge.
        rr = d / rad
        taper = np.clip((p["fade1"] - rr) / (p["fade1"] - p["fade0"]), 0, 1)
        g = g * taper[..., None]
        g = np.clip(g * p["gain"], 0, 1)
        img = np.clip(img + g, 0, 1) if add else 1 - (1 - img) * (1 - g)

        dst = OUT / f"composite_x{s:g}{'_add' if add else ''}.jpg"
        Image.fromarray((np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)).save(
            dst, quality=94, subsampling=0)
        print(f"    x{s:g}  moon r={rad:.0f} px  gain {p['gain']:g}"
              f"  gamma {p['gamma']:g}{' (add)' if add else ''}  -> {dst.name}")

        if "--layers" in argv:
            m = np.zeros((H, W, 4), np.float32)
            m[..., :3] = p["moon"]; m[..., 3] = disc[..., 0]
            Image.fromarray((m * 255 + 0.5).astype(np.uint8), "RGBA").save(
                OUT / f"moon_x{s:g}.png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
