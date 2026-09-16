"""Draw the whole eclipse onto one frame, from the raw files.

The base plate is the mid-totality exposure: one second at ISO 100, filter off,
taken at the same pointing the camera held for the previous hour. It carries
the corona, the landscape and the twilight in their true places, so nothing has
to be assembled into it. Everything else is added around it.

It is one frame and not a merge of the totality ladder. Merging was built,
measured against this frame, and found worse; the reasoning is in README.md.

Each partial phase is cut from its own filtered frame and drawn at the position
the fitted path gives for its time. Cutting AND placing at the path position,
rather than at the frame's own centroid, is what keeps the geometry honest: a
crescent's centroid sits off the disc centre by up to a radius, so centring on
it would scatter the discs along the arc by that much.

Pixels come from `raws.py`, never from the previews in `data/*/jpeg/`. The
previews are used only to locate the Sun, in 01_suns.py, which does not depend
on what any pixel is worth.

Blending is a maximum, after each cut has its own background removed, measured
from the border of the cut where there is no Sun.

    python3 analysis/02_composite.py
"""
import json
import subprocess
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common
import raws

BASE_FILE = "IMG_0611.CR2"      # mid-totality, 1 s, filter off, same pointing

# Preview-space measurements, scaled to the sensor on use. The Sun is about
# 43 px across at native resolution.
CUT_PREVIEW = 46
MIN_SEPARATION_PREVIEW = 45

TINT = {"coloured": np.array([1.00, 0.84, 0.42]),   # a chosen warm solar colour
        "plain":    np.array([1.00, 1.00, 1.00])}   # neutral

# Discs are scaled to this peak. Their cores are clipped in every frame -- the
# filter passes enough that a 1/1000 s exposure still saturates the photosphere
# -- so peak brightness carries nothing to preserve, and background removal has
# already pulled it down. Photometry is done in 03_brightness.py, never here.
PEAK_TARGET = 248.0

# Each cut is smoothed before its background is estimated and removed. The disc
# is about 43 px across, so a 1.5 px blur costs no shape worth having, and it
# lowers the noise the three-sigma cut has to clear by roughly a factor of
# three.
#
# This is what keeps the faintest frame usable. At 20:52:30 the Sun was low,
# extinction heavy, and it was still being exposed at EV 16: peak 44 ADU
# against a border sigma of 5.8. Unsmoothed, the cut eats most of the crescent
# and leaves speckle. Smoothed, it survives as a soft but real shape, which is
# better than the ten-minute hole dropping it would leave in the arc.
SMOOTH_PX = 1.5


def partials(track, rows):
    """Arc frames outside totality, in time order.

    Totality is excluded because the base plate already holds it, in the same
    place and correctly exposed.
    """
    out = []
    for d in track["detections"]:
        if not d["on_arc"]:
            continue
        t = common.true_time(rows[d["index"]]).time()
        if common.C2 <= t <= common.C3:
            continue
        out.append(d)
    return out


def thin(discs, min_sep):
    kept = []
    for d in discs:
        if not kept or np.hypot(d["path_x"] - kept[-1]["path_x"],
                                d["path_y"] - kept[-1]["path_y"]) >= min_sep:
            kept.append(d)
    return kept


def disc(row, cx, cy, cut, tint):
    """One partial phase, rendered for display, ready to blend.

    Returns None if the frame is out of bounds or too faint to cut cleanly.
    """
    lin = raws.develop(row)
    lum = lin.mean(axis=2)
    x0, y0 = int(round(cx)) - cut, int(round(cy)) - cut
    if x0 < 0 or y0 < 0 or y0 + 2 * cut > lum.shape[0] or x0 + 2 * cut > lum.shape[1]:
        return None, 0.0
    p = lum[y0:y0 + 2 * cut, x0:x0 + 2 * cut]

    # Background from the border of the cut, where there is no Sun. Taken three
    # standard deviations above the median rather than at it, because the gamma
    # encoding below is very steep near zero -- a residual at 1 per cent of the
    # peak becomes 12 per cent of full scale -- and leftover sky noise would
    # show as a grey square around every disc.
    border = np.concatenate([p[:6].ravel(), p[-6:].ravel(),
                             p[:, :6].ravel(), p[:, -6:].ravel()])
    sd = float(np.std(border))
    snr = (p.max() - np.median(border)) / max(sd, 1e-9)

    from scipy.ndimage import gaussian_filter
    p = gaussian_filter(p, SMOOTH_PX)
    border = np.concatenate([p[:6].ravel(), p[-6:].ravel(),
                             p[:, :6].ravel(), p[:, -6:].ravel()])
    p = np.clip(p - (np.median(border) + 3 * np.std(border)), 0, None)
    if p.max() <= 0:
        return None, snr
    # Gamma encode before display, so the falloff matches the base plate's.
    p = (p / p.max()) ** (1 / raws.GAMMA) * PEAK_TARGET
    return p[..., None] * tint, snr


def write_png16(canvas, path):
    """16-bit PNG, for editing.

    The canvas is float in 0-255; scaling by 257 before quantising spreads it
    across the full 16-bit range and keeps the precision the float carried, so
    curves and levels in an editor have real headroom instead of 256 steps to
    work with.

    Written through ImageMagick, already a dependency of
    method/lib/raw2preview.sh, because PIL writes 16-bit PNG only for
    greyscale.
    """
    a = np.clip(canvas * 257.0, 0, 65535).astype(">u2")
    h, w, _ = a.shape
    subprocess.run(["convert", "-size", f"{w}x{h}", "-depth", "16",
                    "-endian", "MSB", "rgb:-", str(path)],
                   input=a.tobytes(), check=True)


def main():
    track = json.loads((common.MEASURE / "sun-track.json").read_text())
    rows = common.rows()
    base_row = next(r for r in rows if common.raw_path(r).name == BASE_FILE)

    lin = raws.develop(base_row)
    base = raws.render(lin, raws.gains(base_row, lin))
    h, w, _ = base.shape
    scale = w / raws.PREVIEW_W
    cut = int(round(CUT_PREVIEW * scale))

    sel = thin(partials(track, rows), MIN_SEPARATION_PREVIEW)
    print(f"  base plate {BASE_FILE}   {w}x{h}   (previews are {raws.PREVIEW_W} wide)")
    print(f"  {len(sel)} phases, {sel[0]['time']} -> {sel[-1]['time']}, cut {2*cut} px")


    common.OUT.mkdir(parents=True, exist_ok=True)
    for kind, tint in TINT.items():
        canvas = base.copy()
        drawn, skipped = 0, []
        for d in sel:
            cx, cy = d["path_x"] * scale, d["path_y"] * scale
            patch, snr = disc(rows[d["index"]], cx, cy, cut, tint)
            if patch is None:
                skipped.append(f"{d['time']} (SNR {snr:.1f})")
                continue
            px, py = int(round(cx)) - cut, int(round(cy)) - cut
            view = canvas[py:py + 2 * cut, px:px + 2 * cut]
            np.maximum(view, patch, out=view)
            drawn += 1
        jpg = common.OUT / f"composite-{kind}.jpg"
        Image.fromarray(np.clip(canvas, 0, 255).astype(np.uint8)).save(
            jpg, quality=94, subsampling=0)
        png = common.OUT / f"composite-{kind}.png"
        write_png16(canvas, png)
        print(f"  {kind:9} {drawn} discs   -> {jpg.name}, {png.name}")
        if skipped:
            print(f"            skipped: {', '.join(skipped)}")


if __name__ == "__main__":
    main()
