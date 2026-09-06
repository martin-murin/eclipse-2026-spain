#!/usr/bin/env python3
"""Corona and prominence with Earth drawn to scale.

    python3 analysis/renders/earth_scale.py                       the corona, from the blend
    python3 analysis/renders/earth_scale.py --preset prominence   the prominence, from 01-diamond-ring
    python3 analysis/renders/earth_scale.py --src <file> --half 0.6 --centre prominence

Writes out/figures/corona-earth-scale.png and prominence-earth-scale.png.

WHERE THE SCALE COMES FROM

  The lunar disc is 508.12 px in the frames as shot, and this eclipse had
  magnitude 1.0158 -- the Moon's apparent radius over the Sun's -- so the Sun's
  radius is 508.12 / 1.0158 = 500.2 px. Earth is 12742 km against a solar
  radius of 696000 km, which is 9.2 px.

  That is the point of the figure. "The streamers reach two solar radii" means
  little to most readers; a planet drawn 9 px wide beside them means something
  at once.

TWO WAYS TO GET THE SCALE, AND WHEN EACH APPLIES

  Fit the disc in the file. Correct when the file still shows a clean limb,
  and it survives a uniform resize, which is why the corona figure re-fits
  rather than trusting the recorded radius -- the blend turned out to be
  shifted 169 px vertically by its GIMP edit.

  Give the scale explicitly. Needed when the file cannot be fitted. The
  diamond-ring edit is one: it is stretched so dark that the disc interior and
  the sky sit at the same level, so neither a threshold nor an edge-ray fit
  finds the limb -- a free three-parameter fit to the visible chromosphere arc
  returned radii from 412 to 514 px depending only on the threshold chosen.

  For that file the limb was measured a third way instead, by taking the
  radius of peak arc brightness around the disc: 496 px, interquartile range
  494-505 over the 288 angles where the arc is bright enough to locate. That
  is 2.4% under the 508.1 px of the frames as shot, so the edit is very
  slightly reduced. The figure uses the measured 496.

  An earlier version asserted the file was a crop at native resolution, from
  correlating it against its source FITS. That was wrong: a zero-padded patch
  correlation is biased toward bright regions, its peak-to-median ratio is not
  a significance test, and the origin it returned puts the disc 480 px from
  where the disc plainly is. The scale now rests on a measurement of the file
  rather than on an assumption about its provenance.

  At this size the distinction barely matters -- 2.4% moves Earth from 9.2 px
  to 9.0 px -- but a scale bar that is not measured is not a scale bar.
"""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

import constants
import discfit
import frames

Image.MAX_IMAGE_PIXELS = None

# From constants.py, which is generated from the claim registry, which reads
# the fit 04_merge.py wrote. Copying these was how five literals of one
# measurement ended up across four experiments.
DISC_R = constants.DISC_R
DISC_C = (constants.DISC_CX, constants.DISC_CY)
MAGNITUDE = constants.MAGNITUDE      # Moon radius / Sun radius, this eclipse
SUN_KM, EARTH_KM = 696000.0, 12742.0
NATIVE_RSUN = DISC_R / MAGNITUDE     # px per solar radius, frames as shot
DIAMOND_RSUN = 496.0 / MAGNITUDE     # measured in the diamond-ring edit itself

PRESETS = {
    "corona": dict(src="final/07-blend/blend.png", half=2.85, centre="disc",
                   px_per_rsun=0.0, out="corona-earth-scale.png", width=1500),
    "prominence": dict(src="final/01-diamond-ring/alt_ev-03_stretched_green_edit.jpg",
                       half=0.62, centre="prominence", px_per_rsun=DIAMOND_RSUN,
                       out="prominence-earth-scale.png", width=1400),
}


def fit_disc(lum, step=4):
    pts, angs = discfit.edge_points(lum[::step, ::step], step)
    cx, cy, r, *_ = discfit.robust(pts, angs)
    return cx, cy, r


def find_prominence(rgb):
    """Brightest red excess. Prominences are chromospheric and the only strongly
    red thing in frame; the corona is neutral and the sky is not red at all."""
    exc = gaussian_filter(rgb[..., 0] - (rgb[..., 1] + rgb[..., 2]) / 2, 4.0)
    y, x = np.unravel_index(np.argmax(exc), exc.shape)
    return float(x), float(y)


def font(sz):
    try:
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", sz)
    except OSError:
        return ImageFont.load_default()


def bar_choice(half_r, px_rsun):
    """A bar that spans a sensible fraction of the crop, labelled in whichever
    unit reads naturally at this zoom."""
    for frac, lab in ((1.0, "1 solar radius"), (0.5, "½ solar radius"),
                      (0.25, "¼ solar radius"), (0.1, "0.1 solar radius")):
        if frac < 0.9 * half_r:
            return frac * px_rsun, lab
    n = 10
    return n * EARTH_KM / SUN_KM * px_rsun, f"{n} Earth diameters"


def main(argv):
    preset = "corona"
    if "--preset" in argv:
        preset = argv[argv.index("--preset") + 1]
        if preset not in PRESETS:
            raise SystemExit(f"  preset must be one of {list(PRESETS)}")
    p = dict(PRESETS[preset])
    for k in p:
        if "--" + k.replace("_", "-") in argv:
            v = argv[argv.index("--" + k.replace("_", "-")) + 1]
            p[k] = v if isinstance(p[k], str) else type(p[k])(v)

    src = frames.OUT / p["src"]
    if not src.exists():
        raise SystemExit(f"  {src} not found")
    im = Image.open(src).convert("RGB")
    print(f"  {src.name}  {im.size[0]}x{im.size[1]}")
    arr = np.asarray(im, np.float32) / 255

    if p["px_per_rsun"] > 0:
        px_rsun = float(p["px_per_rsun"])
        print(f"  scale given explicitly: {px_rsun:.1f} px per solar radius "
              f"(disc not fittable in this file -- see docstring)")
        cx, cy, r = *DISC_C, DISC_R
    else:
        cx, cy, r = fit_disc(arr.mean(axis=2))
        px_rsun = r / MAGNITUDE
        print(f"  disc fitted r={r:.1f} px at ({cx:.0f},{cy:.0f})  "
              f"({100*(r/DISC_R-1):+.1f}% vs recorded)")
        if abs(r / DISC_R - 1) > 0.03:
            raise SystemExit("  refusing to draw: fitted radius disagrees with the "
                             "recorded one, so this file was resized and --px-per-rsun "
                             "should be given explicitly")
        print(f"  {px_rsun:.1f} px per solar radius")

    if p["centre"] == "prominence":
        ccx, ccy = find_prominence(arr)
        print(f"  prominence at ({ccx:.0f},{ccy:.0f})")
    else:
        ccx, ccy = cx, cy

    earth_px = EARTH_KM / SUN_KM * px_rsun
    print(f"  Earth = {earth_px:.1f} px in the source")

    half = p["half"] * px_rsun
    N = int(p["width"])
    box = (int(ccx - half), int(ccy - half), int(ccx + half), int(ccy + half))
    cut = im.crop(box).resize((N, N), Image.LANCZOS)
    k = N / (2 * half)
    dr = ImageDraw.Draw(cut)
    f = font(max(14, N // 52))

    er = max(1.2, earth_px * k / 2)
    ex, ey = N * 0.075, N * 0.925
    dr.ellipse([ex - er, ey - er, ex + er, ey + er], fill=(70, 130, 200),
               outline=(205, 228, 255), width=max(1, N // 700))
    dr.text((ex + er + N * 0.016, ey - f.size * 0.62), "Earth, to scale",
            fill=(205, 228, 255), font=f)

    bl_px, lab = bar_choice(p["half"], px_rsun)
    bl = bl_px * k
    bx, by = N * 0.955, N * 0.930
    lw = max(2, N // 500)
    dr.line([bx - bl, by, bx, by], fill=(255, 255, 255), width=lw)
    for e in (bx - bl, bx):
        dr.line([e, by - N * 0.011, e, by + N * 0.011], fill=(255, 255, 255), width=lw)
    dr.text((bx - bl / 2 - dr.textlength(lab, font=f) / 2, by - N * 0.038),
            lab, fill=(255, 255, 255), font=f)

    frames.FIGURES.mkdir(parents=True, exist_ok=True)
    dst = frames.FIGURES / p["out"]
    cut.save(dst)
    print(f"  -> {dst}  ({N}x{N}, {p['half']:.2f} solar radii half-width)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
