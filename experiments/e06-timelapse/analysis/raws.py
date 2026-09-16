"""Develop the CR2 files into displayable RGB, at full sensor resolution.

The composite is built from these, not from `data/*/jpeg/`. Those are previews
made by `method/lib/raw2preview.sh`, downscaled to 3000 px with subsampled
chroma, and that script says plainly that nothing downstream should read them.
They are still used to LOCATE the Sun in 01_suns.py, which is legitimate --
finding where a bright object sits does not depend on the value of a pixel --
but every pixel that ends up in a deliverable comes from here.

Siril does the demosaic, at native resolution. The earlier attempt at 2x2
binning halved the resolution of a disc only 43 px across; interpolating
properly keeps it.

Developing means choosing a rendering, because a raw file has none. Here the
choice is made by matching a patch of sky to the corresponding preview, which
carries the camera's own white balance as dcraw applied it. That fixes the
three channel gains and the overall exposure in one step, and avoids inventing
numbers for either.
"""
from pathlib import Path
import subprocess
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "e07a-corona-hdr" / "analysis"))
import common
import fitsio

RGB = common.OUT / "rgb"
GAMMA = 2.2
PREVIEW_W = 3000
SKY = (slice(250, 700), slice(1600, 2600))     # preview coords, clear sky


def develop(row):
    """Linear RGB, black subtracted, in preview orientation. (H, W, 3)."""
    RGB.mkdir(parents=True, exist_ok=True)
    src = common.raw_path(row)
    out = RGB / (src.stem + ".fit")
    if not out.exists():
        work = RGB / src.stem
        work.mkdir(exist_ok=True)
        (work / src.name).write_bytes(src.read_bytes())
        subprocess.run(common.SIRIL + ["-d", str(work), "-s", "-"],
                       input="requires 1.2.0\nconvert img -debayer -out=.\n",
                       capture_output=True, text=True, check=True)
        (work / "img_00001.fit").rename(out)
        for f in work.iterdir():
            f.unlink()
        work.rmdir()
    data, _ = fitsio.read(out)
    # Siril writes ROWORDER BOTTOM-UP, so the array is upside down relative to
    # the previews and to everything measured in them.
    return np.flipud(np.moveaxis(data, 0, -1)) - common.BLACK_LEVEL


def scale():
    """Preview pixels per developed pixel."""
    return PREVIEW_W


def gains(row, linear):
    """Per-channel factors that make this frame render like its preview.

    Solving (lin * k) ** (1/gamma) * 255 = preview for k, on a sky patch.
    """
    prev = np.asarray(Image.open(common.jpeg_path(row)).convert("RGB"), float)
    f = linear.shape[1] / prev.shape[1]
    ys, xs = SKY
    p = np.median(prev[ys, xs].reshape(-1, 3), axis=0)
    l = np.median(linear[int(ys.start * f):int(ys.stop * f),
                         int(xs.start * f):int(xs.stop * f)].reshape(-1, 3), axis=0)
    return (p / 255.0) ** GAMMA / np.maximum(l, 1e-6)


def render(linear, k):
    """Linear RGB to 8-bit display values."""
    v = np.clip(np.maximum(linear, 0) * k, 0, 1) ** (1 / GAMMA)
    return v * 255.0
