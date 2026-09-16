"""Deskew and crop each window down to the spectrum itself.

One resampling step, and only one. The spectrum is rotated to horizontal and
cut to a narrow band, so that everything downstream is a straight column sum
with no geometry in it. Rotating again later would cost sharpness the data
cannot spare -- the spectrum is four pixels thick.

Two outputs per window, from the same rotation:

    <window>/*.png     colour, for looking at, and the source of the videos
    <window>-luma.npy  luma, for measuring

Luma is carried separately rather than recovered from the PNGs because the
recording is yuv420p: luma is full resolution and chroma is not. Decoding to
RGB and converting back would fold half-resolution colour into a quantity that
was full resolution to begin with.

    python3 analysis/02_crop.py

The fit is re-run on the result and the residual tilt reported. It should be a
few hundredths of a degree; anything larger means the rotation went the wrong
way and the collapse downstream would smear every line.
"""
import json
import subprocess
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common

# Margins along the spectrum, in pixels beyond the fitted axis. These are
# asymmetric on purpose, and they are NOT set by where the continuum fades.
#
# 01_geometry finds the axis by selecting columns whose peak clears six times
# the noise, which is a statement about the CONTINUUM's brightness, not about
# how far the spectrum extends in wavelength. Sizing the crop from it silently
# made the continuum's edge the limit of everything downstream: the first crop
# stopped at 1206 px and threw away H-gamma at 1242 and Ca II at 1316, all of
# which are on the sensor -- the frame is 1920 wide and has room for a second
# order besides.
#
# Dispersion is negative, so +x is toward the violet. PAD_BLUE reaches past
# Ca II K with margin; PAD_RED is just enough to hold a background sample on
# the red side of H-alpha.
PAD_RED, PAD_BLUE = 60, 200
HALF_Y = 24                     # half-height of the band


def band(window, geom):
    """Rotate about the spectrum's midpoint and return the crop box."""
    g = geom[window]
    cx = (g["x0"] + g["x1"]) / 2.0
    cy = (g["y_at_x0"] + g["y_at_x1"]) / 2.0
    x0, x1 = g["x0"] - PAD_RED, g["x1"] + PAD_BLUE
    return (cx, cy), g["tilt_deg"], (x0, int(cy - HALF_Y), x1, int(cy + HALF_Y))


def run(window, geom):
    w = common.WINDOWS[window]
    centre, tilt, box = band(window, geom)
    dest = common.OUT / "cropped" / window
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("*.png"):
        old.unlink()

    rgb = common.frames(w["start"], w["end"], gray=False)
    gray = common.frames(w["start"], w["end"])
    n = min(len(rgb), len(gray))

    # PIL rotates counter-clockwise; the spectrum descends to the right, so a
    # positive tilt needs a positive angle to bring it level.
    luma = []
    for i in range(n):
        im = Image.fromarray(rgb[i]).rotate(tilt, Image.BICUBIC, center=centre)
        im.crop(box).save(dest / f"frame_{i:04d}.png")
        gi = Image.fromarray(gray[i].astype(np.float32))
        gi = gi.rotate(tilt, Image.BICUBIC, center=centre)
        luma.append(np.asarray(gi.crop(box), dtype=np.float32))

    luma = np.stack(luma)
    np.save(common.OUT / "cropped" / f"{window}-luma.npy", luma)

    mkv = common.OUT / "cropped" / f"{window}.mkv"
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-framerate", str(common.FPS), "-i", str(dest / "frame_%04d.png"),
                    "-c:v", "ffv1", str(mkv)], check=True)

    # A 400x48 video is unwatchable at native size and speed.
    prev = common.OUT / "cropped" / f"{window}-preview.mp4"
    pw = (luma.shape[2] * 3) // 2 * 2          # h264 requires even dimensions
    ph = (luma.shape[1] * 6) // 2 * 2
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y",
                    "-framerate", str(common.FPS // 4), "-i", str(dest / "frame_%04d.png"),
                    "-vf", f"scale={pw}:{ph}:flags=neighbor", "-c:v", "libx264",
                    "-crf", "16", "-pix_fmt", "yuv420p", str(prev)], check=True)

    return luma, residual_tilt(luma), mkv, prev


def residual_tilt(luma):
    """Re-fit the axis on the deskewed band -- the check that this step worked.

    Noise is taken from the outer rows of the band rather than from the median
    column, because after cropping most columns DO contain spectrum and the
    median is no longer a background estimate.
    """
    img = luma.max(0)
    r = img - np.median(img, axis=0)
    edge = np.concatenate([r[:5], r[-5:]])
    noise = max(float(edge.std()), 1e-6)
    peak, row = r.max(axis=0), r.argmax(axis=0)
    good = np.nonzero(peak > noise * 6)[0]
    if len(good) < 20:
        return float("nan")
    m, _ = np.polyfit(good, row[good], 1, w=peak[good])
    return float(np.degrees(np.arctan(m)))


if __name__ == "__main__":
    geom = json.loads((common.MEASURE / "spectrum-geometry.json").read_text())
    for window in common.WINDOWS:
        luma, res, mkv, prev = run(window, geom)
        print(f"  {window}  {luma.shape[0]} frames  band {luma.shape[2]}x{luma.shape[1]} px"
              f"   residual tilt {res:+.3f} deg")
        print(f"       -> {mkv.relative_to(common.EXPERIMENT)}, "
              f"{prev.relative_to(common.EXPERIMENT)}, {window}-luma.npy")
