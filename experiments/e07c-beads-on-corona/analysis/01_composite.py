#!/usr/bin/env python3
"""Put e07b's beads onto e07a's corona.

    python3 analysis/01_composite.py                       one bead phase
    python3 analysis/01_composite.py --frame DSC07255
    python3 analysis/01_composite.py --corona nrgf_b50
    python3 analysis/01_composite.py --list

Writes out/<corona>_<frame>.fit and .jpg.

REGISTERED ON THE MOON, NOT THE CORONA

  29 s separate the two runs. The corona is unchanged over that -- it is why
  borrowing it is defensible at all -- but the Moon moved about 8 px. Only one
  of the two can be made to line up, and it must be the Moon: the beads are
  points on the lunar limb, and putting them anywhere else would place them
  over the disc or out in the corona.

  So the corona ends up displaced by the Moon's 29 s of motion. Invisible here,
  and recorded rather than hidden.

HOW THE TWO ARE JOINED

  Not an average and not a maximum over the whole frame. The corona is the
  base everywhere; the beads are pasted only where e07b actually has a bead,
  inside a mask that follows the bright arc and is feathered at its edge.

  A plain maximum would work at the beads and fail everywhere else: e07b's
  sky, which is noise at 0.36 sigma per pixel, would win against the corona's
  faint outer regions and print grain across the whole image.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import shift as ndshift, gaussian_filter, binary_dilation
from PIL import Image

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
sys.path.insert(0, str(EXP / "e07b" / "analysis"))
import constants                                                # noqa: E402
import fitsio                                                   # noqa: E402

E07A = EXP / "e07a" / "out"
E07B = EXP / "e07b" / "out"
OUT = EXP / "out"

# Fitted independently in each experiment; see the README.
A_C = (constants.DISC_CX, constants.DISC_CY)   # e07a's disc, via its constants.py
B_C = (3895.8, 2541.1)

DEFAULTS = dict(thr=0.55, grow=18.0, feather=26.0, gain=1.0,
                green=1.0, pad=3.5, preview_mid=0.06)

# A photometrically exact version was tried and dropped. The two experiments do
# cross-calibrate -- the corona they both see gives a ratio of 7406, against
# 8276 from exposure arithmetic alone, agreeing to 11% -- so putting them on one
# scale is sound. But the photosphere is ~2000x the brightest corona, so the
# beads clip to a flat white wedge under any stretch that shows the corona at
# all, and replacing rather than blending leaves a hard edge. Correct, and not
# a picture. The blend below is the picture.


def scnr(rgb, amount=1.0):
    """SCNR average neutral -- the e07a products still carry the flat's cast.

    The flats were shot on blue twilight sky, which leaves the corona green.
    e07b's frames were corrected in their own pipeline; e07a's were not, so
    combining them without this gives a green corona with neutral beads.
    """
    r, g, b = rgb
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    g2 = g + amount * (np.minimum(g, 0.5 * (r + b)) - g)
    out = np.stack([r, g2, b])
    lum2 = 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]
    return out * np.where(lum2 > 1e-9, lum / np.maximum(lum2, 1e-9), 1.0)


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        if "--" + k in argv:
            p[k] = float(argv[argv.index("--" + k) + 1])

    if "--list" in argv:
        for d in ("enhanced/all", "merged", "stacked", "single"):
            fs = sorted((E07A / d).glob("*.fit"))
            if fs:
                print(f"  {d}/")
                for f in fs:
                    print(f"    {f.stem if d == 'enhanced/all' else d + '/' + f.stem}")
        return 0

    cname = argv[argv.index("--corona") + 1] if "--corona" in argv else "pellett_a6_b50"
    fname = argv[argv.index("--frame") + 1] if "--frame" in argv else "DSC07255"
    # merged/x, stacked/x, single/x, or a bare name meaning enhanced/all/x
    cpath = (E07A / cname).with_suffix(".fit") if "/" in cname \
        else E07A / "enhanced" / "all" / f"{cname}.fit"
    bpath = E07B / "processed" / f"{fname}.fit"
    for q in (cpath, bpath):
        if not q.exists():
            raise SystemExit(f"  missing: {q}")

    corona = fitsio.read(cpath)[0].astype(np.float32)
    print(f"  corona {cpath.parent.name}/{cpath.name}  "
          f"{corona.shape[2]}x{corona.shape[1]}")
    # A rung stack is linear and unnormalised -- p99.99 around 0.03 against the
    # merges' 0.98 -- so it needs putting on the same footing before anything
    # is blended into it. Same rule the merge uses: p99.99 maps to 0.9.
    hi = float(np.percentile(corona[corona > 0], 99.99))
    if hi < 0.5:
        corona = np.clip(corona / hi * 0.9, 0, 1)
        print(f"  normalised: p99.99 {hi:.4f} -> 0.9 (was linear, unnormalised)")

    # e07b's processed frames are a crop; put them back into full-frame
    # coordinates before registering, so one shift does the whole job.
    pr = (E07B / "processed" / "params.txt").read_text()
    val = lambda k: int([l for l in pr.splitlines() if l.startswith(k)][0].split("=")[1])
    bx0, by0 = val("crop_x0"), val("crop_y0")
    beads_crop = fitsio.read(bpath)[0].astype(np.float32)
    _, bh, bw = beads_crop.shape
    beads = np.zeros_like(corona)
    beads[:, by0:by0 + bh, bx0:bx0 + bw] = beads_crop

    dy, dx = A_C[1] - B_C[1], A_C[0] - B_C[0]
    print(f"  registering e07b onto e07a's disc: dy {dy:+.1f}  dx {dx:+.1f}")
    beads = np.stack([ndshift(c, (dy, dx), order=1, mode="constant", cval=0.0)
                      for c in beads])

    lum = beads.mean(axis=0)
    mask = binary_dilation(lum > p["thr"], iterations=int(p["grow"]))
    soft = np.clip(gaussian_filter(mask.astype(np.float32), p["feather"]), 0, 1)
    print(f"  bead mask {int(mask.sum())} px, feathered {p['feather']:g} px")

    out = corona * (1 - soft)[None] + beads * p["gain"] * soft[None]
    if p["green"] > 0:
        out = scnr(out, p["green"])
    out = np.clip(out, 0, 1).astype(np.float32)

    OUT.mkdir(parents=True, exist_ok=True)
    stem = OUT / f"{cname.replace('/', '_')}_{fname}"
    fitsio.write(stem.with_suffix(".fit"), out)

    # The JPEG is a check, not a product: cropped to the corona and given a
    # display stretch, because the FITS is linear-ish and would otherwise look
    # black. The FITS is what goes to Siril and GIMP.
    rad = 508.12
    half = int(rad * p["pad"])
    cy, cx = int(A_C[1]), int(A_C[0])
    y0, y1 = max(0, cy - half), min(out.shape[1], cy + half)
    x0, x1 = max(0, cx - half), min(out.shape[2], cx + half)
    view = out[:, y0:y1, x0:x1]
    m = p["preview_mid"]
    view = np.where(view <= 0, 0, ((m - 1) * view) / ((2 * m - 1) * view - m))
    Image.fromarray((np.moveaxis(np.clip(view, 0, 1), 0, -1) * 255 + 0.5
                     ).astype(np.uint8)).save(
        stem.with_suffix(".jpg"), quality=94, subsampling=0)
    print(f"  -> {stem}.fit  and .jpg")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
