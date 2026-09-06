#!/usr/bin/env python3
"""The five-rung bracket, and why five were needed.

    python3 analysis/renders/ladder.py
    python3 analysis/renders/ladder.py --half 2.8 --px 460

Writes out/figures/exposure-ladder.png.

TWO ROWS, BECAUSE ONE ROW CANNOT SAY IT

  Top row: every rung on ONE display scale. This is the honest comparison --
  1/4000 s is nearly black and 1 s is blown out, and the gap between them is
  the reason a single exposure cannot record this subject.

  Bottom row: every rung stretched to its own range. This is what each rung
  actually holds, and it is where the ladder justifies itself -- the shortest
  carries the chromosphere and prominences, the longest carries the outer
  corona, and no rung carries both.

  The per-rung stretch takes a black point at the median and a white point at
  the 99.99th percentile, not the 99.8th. At 1/4000 s the prominences occupy a
  few thousand pixels out of two million, so a 99.8th-percentile white point
  sits inside the noise and renders the tile as static -- the label would say
  "prominences" over a picture of nothing.

  Colour is neutralised for display (SCNR average neutral). The green is in the
  stacks themselves, upstream of any enhancement, so it comes from calibration
  rather than from 05_enhance.py -- worth knowing before chasing it there.

  Shown together the two rows make the argument: the subject spans more
  dynamic range than the sensor does, so it has to be taken in pieces.
"""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import constants
import fitsio
import frames

DEFAULTS = dict(half=2.7, px=440, gamma=0.45, pad=14, label=34)
CX, CY, R = constants.DISC_CX, constants.DISC_CY, constants.DISC_R

WHAT = {
    "ev-06": "chromosphere,\nprominences",
    "ev-03": "inner corona,\nlimb detail",
    "ev+00": "mid corona",
    "ev+03": "outer streamers",
    "ev+06": "faintest corona,\nlimb blown",
}


def font(sz):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(p, sz)
        except OSError:
            pass
    return ImageFont.load_default()


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        if "--" + k in argv:
            p[k] = type(p[k])(argv[argv.index("--" + k) + 1])
    N = int(p["px"]); half = p["half"] * R

    cuts = {}
    for rung in constants.RUNGS:
        d, _ = fitsio.read(frames.STACKS / f"{rung}.fit")
        a = np.asarray(d, np.float32)
        y0, x0 = int(CY - half), int(CX - half)
        c = a[:, y0:y0 + int(2 * half), x0:x0 + int(2 * half)]
        # decimate to display size before anything else -- these are 500 MB each
        step = max(1, c.shape[1] // N)
        cuts[rung] = c[:, ::step, ::step][:, :N, :N]
        print(f"    {rung}  {constants.SHUTTER[rung]:>6}  "
              f"median {np.median(cuts[rung]):.5f}  p999 {np.percentile(cuts[rung], 99.9):.5f}")

    # one scale for the top row, taken from the middle rung so both ends show
    ref = cuts["ev+00"]
    hi_common = np.percentile(ref, 99.9)

    def to_img(a, hi, lo=0.0):
        b = a.copy()
        b[1] = np.minimum(b[1], (b[0] + b[2]) / 2)      # SCNR average neutral
        s = np.clip((b - lo) / max(hi - lo, 1e-9), 0, 1) ** p["gamma"]
        return Image.fromarray((np.moveaxis(s, 0, -1) * 255 + .5).astype(np.uint8))

    pad, lab = int(p["pad"]), int(p["label"])
    W = len(constants.RUNGS) * (N + pad) + pad
    H = lab + 2 * (N + pad) + lab + pad + 26
    sheet = Image.new("RGB", (W, H), (16, 16, 18))
    dr = ImageDraw.Draw(sheet)
    f1, f2 = font(19), font(15)

    for i, rung in enumerate(constants.RUNGS):
        x = pad + i * (N + pad)
        dr.text((x, 6), f"{constants.EV_OFFSET[rung]:+d} EV   {constants.SHUTTER[rung]}",
                fill=(235, 235, 235), font=f1)
        sheet.paste(to_img(cuts[rung], hi_common), (x, lab))
        own = np.percentile(cuts[rung], 99.99)
        blk = np.median(cuts[rung])
        sheet.paste(to_img(cuts[rung], own, blk), (x, lab + N + pad))
        dr.multiline_text((x, lab + 2 * (N + pad) + 4), WHAT[rung],
                          fill=(170, 190, 210), font=f2, spacing=3)

    # capture settings come from constants.py, which is generated from the
    # frames' own EXIF. A hand-typed caption said ISO 100 here; the lights are
    # ISO 400. e07b is the ISO 100 run.
    shot = (f"f/{constants.APERTURE:g}, ISO {constants.ISO}, "
            f"{constants.FOCAL_MM:g} mm")
    dr.text((pad, H - 22), "top: one common display scale   |   "
                           "bottom: each rung stretched to its own range   |   "
                           f"{shot}, stacked per rung, SCNR for display",
            fill=(130, 130, 140), font=f2)

    frames.FIGURES.mkdir(parents=True, exist_ok=True)
    dst = frames.FIGURES / "exposure-ladder.png"
    sheet.save(dst)
    print(f"  -> {dst}  ({W}x{H})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
