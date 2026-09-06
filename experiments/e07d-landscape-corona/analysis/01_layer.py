#!/usr/bin/env python3
"""Render e07a's corona as a layer aligned to the phone landscape.

    python3 analysis/01_layer.py                 all four scales
    python3 analysis/01_layer.py --scale 14
    python3 analysis/01_layer.py --rotate 265 --corona merged/all

Writes out/corona_x<N>.png -- full landscape size, transparent outside the
corona, ready to drop straight onto the phone frame in GIMP as a top layer.

THE SCALE IS A CHOICE, NOT A MEASUREMENT

  The phone is 23 mm equivalent, so the Moon subtends 11 px of radius on its
  3740 px frame -- measured on the image and confirmed by the arithmetic.
  e07a is 508 px. Geometrically true means shrinking the corona 46x, into a
  22-pixel blob with no structure left.

  Enlarging is the normal convention in eclipse landscape composites, and it is
  a departure from the geometry either way. Stating the factor is what keeps it
  honest, so it is in the filename.

THE LAYER IS FOR SCREEN OR ADDITION, NOT NORMAL

  Corona light adds to the twilight sky rather than replacing it -- the sky is
  in front of the corona, not behind it. Composited normally, the bright inner
  corona goes opaque and paints a pale disc over the sky, which is what a first
  attempt here did.

  So the PNG carries the corona on black with alpha fully opaque, and the blend
  mode does the work: set the layer to Screen or Addition in GIMP. Black
  contributes nothing under either, so the surrounding sky comes through
  untouched and only the corona lights it up.

THE ROTATION IS MEASURED

  The mount tracked, the phone was level, so e07a's corona sits at some
  arbitrary angle to the horizon. That angle is recoverable: the phone's own
  22-pixel corona still carries the azimuthal brightness pattern of the big
  streamers, and correlating it against e07a's gives a clear peak at 265
  degrees (correlation 0.60 against a median of 0.02 across all angles).

  Not eyeballed, and not the parallactic angle either -- that would only give
  celestial north against local vertical, which does not fix how the camera was
  clamped.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.ndimage import rotate as ndrotate, zoom

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP.parent / "e07a-corona-hdr" / "analysis"))
import constants                                                # noqa: E402
import fitsio                                                   # noqa: E402

E07A = EXP.parent / "e07a-corona-hdr" / "out"
# the landscape, wherever it sits: the experiment root or out/
# The phone frame is INPUT, not output. It sat in out/ for a while, which is
# why this used to search two locations for it; an input in an output directory
# is also a file that a "delete out/ and rebuild" would destroy for good.
PHONE = EXP / "data" / "20260812_203051.jpg"
OUT = EXP / "out"

SUN_XY = (1838.0, 1330.0)       # the eclipsed sun in the phone frame
SUN_R = 11.1                    # lunar radius there, from 23 mm equivalent
A_C = (constants.DISC_CX, constants.DISC_CY)   # e07a's disc, via its constants.py
A_R = constants.DISC_R
ROTATE = 265.0                  # measured, see the docstring
SCALES = (1, 2, 3, 5)

# The default is a STRETCHED corona, from final/, not the enhanced FITS. The
# enhanced files are near-linear -- 05_enhance leaves them for Siril -- so on a
# twilight sky they screen in almost invisibly. A first attempt here used them
# and produced a corona too dark to see.
DEFAULT = "final/04-corona-pellett/pellett_a6_b50_stretched.fit"


def main(argv):
    cname = argv[argv.index("--corona") + 1] if "--corona" in argv else DEFAULT
    rot = float(argv[argv.index("--rotate") + 1]) if "--rotate" in argv else ROTATE
    want = [float(argv[argv.index("--scale") + 1])] if "--scale" in argv else SCALES

    cpath = E07A / cname
    if not cpath.suffix:
        cpath = cpath.with_suffix(".fit")
    if not cpath.exists() and "/" not in cname:
        cpath = E07A / "enhanced" / "all" / f"{cname}.fit"
    if not cpath.exists():
        raise SystemExit(f"  no such corona: {cpath}")

    if cpath.suffix.lower() in (".jpg", ".jpeg", ".png", ".tif", ".tiff"):
        # a finished export -- already stretched, already colour-corrected
        src = np.moveaxis(np.asarray(Image.open(cpath).convert("RGB"),
                                     np.float32) / 255.0, -1, 0)
        edited = True
    else:
        src = fitsio.read(cpath)[0].astype(np.float32)
        edited = False
        hi = float(np.percentile(src[src > 0], 99.99))
        if hi < 0.5:
            src = np.clip(src / hi * 0.9, 0, 1)
    med = float(np.median(src))
    if med < 0.01:
        print(f"  WARNING: median {med:.5f} -- this looks unstretched, and will "
              f"screen in almost invisibly against a lit sky")
    # e07a's FITS still carry the cast from flats shot on blue twilight sky; an
    # exported edit has already been dealt with by hand.
    if not edited:
        r, g, b = src
        lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
        g2 = g + (np.minimum(g, 0.5 * (r + b)) - g)
        src = np.stack([r, g2, b])
        l2 = 0.2126 * src[0] + 0.7152 * src[1] + 0.0722 * src[2]
        src = np.clip(src * np.where(l2 > 1e-9, lum / np.maximum(l2, 1e-9), 1.0), 0, 1)
    W, H = Image.open(PHONE).size
    print(f"  corona {cpath.name}   landscape {W}x{H}   rotation {rot:g} deg")

    # crop e07a to a square about the disc first: rotating 7968x5320 is wasteful
    half = int(A_R * 4.6)
    y0, x0 = int(A_C[1] - half), int(A_C[0] - half)
    cut = src[:, max(0, y0):y0 + 2 * half, max(0, x0):x0 + 2 * half]
    cut = ndrotate(cut, rot, axes=(1, 2), reshape=False, order=1,
                   mode="constant", cval=0.0)
    ch, cw = cut.shape[1:]
    ccx, ccy = cw / 2, ch / 2

    # A stretched corona carries a lifted sky -- median 0.13, not 0 -- and
    # screening a square of that over the landscape prints the square. Subtract
    # the layer's own floor, measured in the corners of the crop where there is
    # no corona, so the background goes to black and only the corona survives.
    # Measured in an annulus at 3.6-4.0 disc radii: inside the crop, well
    # outside the corona, and NOT in the corners -- the rotation zeroes those,
    # so a corner sample reads 0 and subtracts nothing.
    hh2, ww2 = cut.shape[1:]
    yy0, xx0 = np.mgrid[0:hh2, 0:ww2]
    r0 = np.hypot(yy0 - hh2 / 2, xx0 - ww2 / 2) / A_R
    ring = (r0 > 3.6) & (r0 < 4.0)
    floor = np.percentile(cut[:, ring], 70, axis=1)
    print(f"  layer floor removed: {floor.round(4)}")
    cut = np.clip(cut - floor[:, None, None], 0, 1)
    # and taper the last few percent of the crop to zero, so the rotated square
    # cannot show a corner even after the subtraction
    ch2, cw2 = cut.shape[1:]
    yy, xx = np.mgrid[0:ch2, 0:cw2]
    rr = np.hypot(yy - ch2 / 2, xx - cw2 / 2) / (min(ch2, cw2) / 2)
    cut = cut * np.clip((1.0 - rr) / 0.12, 0, 1)[None]

    for s in want:
        f = (SUN_R * s) / A_R                       # e07a px -> phone px
        sm = np.stack([zoom(c, f, order=1) for c in cut])
        sh, sw = sm.shape[1:]
        canvas = np.zeros((H, W, 4), np.float32)
        px, py = int(round(SUN_XY[0] - ccx * f)), int(round(SUN_XY[1] - ccy * f))
        xs, ys = max(0, px), max(0, py)
        sx, sy = max(0, -px), max(0, -py)
        ww, hh = min(sw - sx, W - xs), min(sh - sy, H - ys)
        if ww <= 0 or hh <= 0:
            print(f"    x{s:g}: falls outside the frame, skipped"); continue
        patch = np.moveaxis(sm[:, sy:sy + hh, sx:sx + ww], 0, -1)
        canvas[ys:ys + hh, xs:xs + ww, :3] = patch
        canvas[..., 3] = 1.0        # opaque black elsewhere; Screen ignores it
        OUT.mkdir(parents=True, exist_ok=True)
        dst = OUT / f"corona_x{s:g}.png"
        Image.fromarray((np.clip(canvas, 0, 1) * 255 + 0.5).astype(np.uint8),
                        "RGBA").save(dst)
        print(f"    x{s:g}  disc radius {SUN_R * s:5.0f} px  "
              f"layer {sw}x{sh}  -> {dst.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
