"""The merged crescent, rendered.

The merge is linear and its scale is arbitrary, so a rendering has to be
chosen. Two are produced: neutral, which keeps the channel ratios the
calibration produced, and warm, which is the convention for a filtered solar
image and is a choice rather than a measurement.

    python3 analysis/renders/crescent.py
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common
import fitsio

PAD = 620          # half-size of the crop around the solar centre
WARM = np.array([1.00, 0.72, 0.36])


def main():
    rgb = common.load("merged.fit")      # already camera-orientation
    lum = rgb.mean(axis=2)

    cy, cx = np.unravel_index(gaussian_filter(lum, 6).argmax(), lum.shape)
    crop = rgb[cy - PAD:cy + PAD, cx - PAD:cx + PAD]

    sky = np.median(rgb[cy - 3 * PAD:cy - 2 * PAD, cx - PAD:cx + PAD]
                    .reshape(-1, 3), axis=0)
    crop = np.clip(crop - sky, 0, None)

    hi = np.percentile(crop, 99.97)
    out = common.OUT / "figures"
    out.mkdir(parents=True, exist_ok=True)

    for name, tint in (("neutral", None), ("warm", WARM)):
        v = np.clip(crop / hi, 0, 1) ** (1 / 2.2)
        if tint is not None:
            v = np.clip(v.mean(axis=2, keepdims=True) * tint, 0, 1)
        path = out / f"crescent-{name}.png"
        Image.fromarray((v * 255).astype(np.uint8)).save(path)
        print(f"  {name:8} -> {path.relative_to(common.EXPERIMENT)}")

    print(f"  crop {crop.shape[1]}x{crop.shape[0]} centred ({cx}, {cy}), "
          f"sky {sky.mean():.3g}, scale {hi:.3g}")


if __name__ == "__main__":
    main()
