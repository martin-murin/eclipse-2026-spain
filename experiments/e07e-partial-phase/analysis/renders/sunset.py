"""The eclipsed Sun setting behind the ridge -- an aesthetic render.

No measurement is taken from this frame and none is intended. What it is for
is the picture, and the picture is better from the raw than from a direct
conversion for one concrete reason: the conversion clips. About 0.3 per cent of
its pixels are at full scale, all of them in the Sun, so the crescent arrives
as a flat magenta shape. The raw reaches only 0.27 of full scale in red and
clips nowhere, so the whole gradient across the disc still exists.

Three things are done with that.

  White balance. The raw carries none, and every region of this frame has less
  red than green -- that is the sensor's colour filter array, not the scene.
  The camera's daylight calibration is applied, which is the right reference: a
  sunset should come out warm because the light genuinely is warm. Neutralising
  something in the frame instead is what goes wrong, and it was tried first --
  forcing a patch of distant land to grey threw the entire sky green, because
  that land is lit by red light and making it neutral subtracts the sunset.

  Tone. The scene runs from a dark foreground to the solar disc, and a single
  gamma either crushes the land or flattens the Sun. An asinh curve is close to
  linear in the shadows and compressive at the top, so the land opens up while
  the disc keeps its shading.

  Local contrast. The landscape is genuinely hazy and a global curve cannot
  fix that -- it occupies a narrow band of tone, and steepening the whole range
  only drives it darker. Subtracting a large-radius blur restores contrast
  inside that band, which is what haze removed.

  Saturation. Pulled up gently, because the tone curve compresses the bright
  end and colour goes with it.

    python3 analysis/renders/sunset.py
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common
import fitsio

# The A7R III's daylight multipliers, with blue pulled back. Daylight is the
# right starting point -- it corrects the colour filter array rather than the
# scene -- but 5500 K over-corrects blue for light that has crossed this many
# airmasses, and the frame renders purple. 1.05 was chosen by eye against 1.55,
# 1.25 and 0.90: the first two stay purple, the last loses the sky's pink.
WHITE_BALANCE = np.array([1.45, 1.00, 1.35])

SOFT = 0.09        # asinh knee, as a fraction of the white point
SAT = 1.05
GAMMA = 2.2

# Local contrast, against haze. A global curve cannot do this job: the
# landscape sits in a narrow band of tone and steepening the whole range only
# pushes it darker. What is missing is contrast WITHIN that band, which is what
# subtracting a large-radius blur restores.
CLARITY = 0.8
CLARITY_SIGMA = 50      # px, at full resolution
CLARITY_CAP_PCT = 85    # luminance percentile the blur is capped at


def main():
    rgb = common.load("calibrated/DSC07362.fit").astype(np.float64)

    rgb = rgb * WHITE_BALANCE
    print(f"  white balance {WHITE_BALANCE}")

    black = np.percentile(rgb, 0.05)
    white = np.percentile(rgb, 99.995)
    x = np.clip((rgb - black) / (white - black), 0, 1)
    print(f"  black {black:.5f}  white {white:.5f}  (sensor ceiling 1.0, "
          f"so the frame used {white * 100:.1f}% of the range)")

    v = np.arcsinh(x / SOFT) / np.arcsinh(1.0 / SOFT)

    # The Sun is kept out of the local mean by capping luminance before the
    # blur. Uncapped, the disc drags that mean up across a wide radius and the
    # sky beside it is pushed dark -- a black halo tracing the crescent, which
    # is the first thing this produced and the reason for the cap.
    l = v.mean(axis=2)
    lc = np.minimum(l, np.percentile(l, CLARITY_CAP_PCT))
    v = np.clip(v + CLARITY * (lc - gaussian_filter(lc, CLARITY_SIGMA))[..., None], 0, 1)

    lum = v.mean(axis=2, keepdims=True)
    v = np.clip(lum + (v - lum) * SAT, 0, 1)
    v = v ** (1 / GAMMA)

    out = common.OUT / "figures"
    out.mkdir(parents=True, exist_ok=True)
    img = Image.fromarray((v * 255).astype(np.uint8))
    img.save(out / "sunset.png")
    # Quality 92 with 4:2:0, measured rather than guessed. The frame's own
    # grain is 2.80 of 255, taken from adjacent-pixel differences in the sky so
    # the gradient does not inflate it. JPEG error at these settings is 1.05x
    # that, so the compression sits at parity with the noise already present.
    # Quality 95 without subsampling is 0.80x but costs 17.7 MB against 9.9.
    img.save(out / "sunset.jpg", quality=92, subsampling=2)
    print(f"  {img.width}x{img.height}  -> sunset.png, sunset.jpg")


if __name__ == "__main__":
    main()
