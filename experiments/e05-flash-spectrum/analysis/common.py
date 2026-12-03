"""Paths, windows and frame access for the flash-spectrum pipeline.

The video is 704 s of 1920x1080 h264 at 50 fps. Only ~12 s of it matters: the
few seconds either side of second and third contact, where the photospheric
continuum gives way to chromospheric emission lines and back.

Two properties of the recording govern everything downstream:

  * The camera ran on auto-exposure. Frame brightness is therefore not a
    measure of the sky -- see gain.py. Relative intensities within one frame
    are usable; intensities compared across frames are not, until divided by
    the gain curve.

  * Chroma is subsampled 2x2 (yuv420p) while luma is full resolution. Colour
    is measured at half the detail of brightness, so every measurement is made
    on luma and colour is used only for display.
"""
from pathlib import Path
import subprocess
import numpy as np

EXPERIMENT = Path(__file__).resolve().parent.parent
DATA       = EXPERIMENT / "data"
VIDEO      = DATA / "raw" / "video" / "S1120002.MP4"
MEASURE    = EXPERIMENT / "measurements"
OUT        = EXPERIMENT / "out"

W, H, FPS = 1920, 1080, 50

# Contact times in video seconds, from the continuum fit in 05_lightcurve.py
# (measurements/chromosphere.json). The first values, 353 and 457 s, were read
# off the saturated continuum's peak and were 2.1 s and 0.6 s out.
C2, C3 = 354.92, 456.38

# Windows wide enough to hold the whole transition, not just the emission
# phase: continuum before, emission during, corona after. `ref` is a frame of
# pure continuum, where the spectrum is one unbroken streak and the geometry
# can be fitted; during the emission phase it is a row of disconnected blobs
# and no line can be fitted through it.
WINDOWS = {
    "c2": {"start": 351.0, "end": 357.0, "ref": 352.0},
    "c3": {"start": 453.0, "end": 459.0, "ref": 458.0},
}

# A patch of clear sky, above the spectrum and clear of every other order and
# of the lens flare that appears after C3. Its brightness tracks the camera's
# gain, not the sky -- that is the whole point of it.
SKY = (slice(120, 450), slice(100, 600))

# Where the spectrum is looked for. Generous: the fit finds the edges itself.
SEARCH = (slice(540, 760), slice(500, 1700))


def frames(start, end, gray=True):
    """Decode [start, end) as an array of frames.

    Seeking before -i is keyframe-accurate and fast; the small error that
    introduces is absorbed by taking timestamps from the frame index rather
    than from the container.
    """
    fmt = "gray" if gray else "rgb24"
    n = 1 if gray else 3
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{start}",
           "-i", str(VIDEO), "-t", f"{end - start}",
           "-vf", f"format={fmt}", "-f", "rawvideo", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    a = np.frombuffer(raw, np.uint8)
    a = a[: (len(a) // (W * H * n)) * W * H * n]
    return a.reshape(-1, H, W, n).squeeze() if n > 1 else a.reshape(-1, H, W)


def times(window, count):
    """Video-seconds for each frame index in a window."""
    return WINDOWS[window]["start"] + np.arange(count) / FPS


def sky_level(frame):
    """Median of the gain-tracer patch."""
    return float(np.median(frame[SKY]))
