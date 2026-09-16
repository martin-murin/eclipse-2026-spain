"""Paths, times and exposures for the e06 sequence.

54 frames over two hours, from a Canon EOS 1200D at 18 mm. The set has three
parts, which the intervals make obvious:

    19:34 - 20:27   every ~305 s, solar filter, constant EV 16
    20:30 - 20:32   every 4-25 s, filter off, EV 16 down to 6
    21:02 - 21:16   irregular, filter off, camera repointed

For the first two parts the camera did not move, which is the fact the
composite rests on: the Sun's position in one frame is directly comparable to
its position in another, with no registration and no projection. The third
part is a separate sunset sequence and is excluded from the arc.
"""
from pathlib import Path
import csv
import datetime
import math
import subprocess
import sys

EXPERIMENT = Path(__file__).resolve().parent.parent
DATA       = EXPERIMENT / "data"
MANIFEST   = DATA / "MANIFEST.csv"
JPEG       = DATA / "jpeg"
RAW        = DATA / "raw" / "lights"
MEASURE    = EXPERIMENT / "measurements"
OUT        = EXPERIMENT / "out"

# Contact times for the site, from e07a's capture/settings.md.
C2 = datetime.time(20, 30, 9)
C3 = datetime.time(20, 31, 51)
SUNSET = datetime.time(21, 8, 19)

# Canon black level. Raw values sit on this pedestal and it must come off
# before any ratio of brightnesses means anything.
BLACK_LEVEL = 2048.0


def rows():
    with open(MANIFEST, newline="") as fh:
        return list(csv.DictReader(fh))


def true_time(row):
    """Camera timestamp plus the measured clock offset."""
    t = datetime.datetime.fromisoformat(row["timestamp_camera"])
    return t + datetime.timedelta(seconds=int(row["clock_offset_s"]))


def ev100(row):
    """Exposure value at ISO 100 -- how much light the camera was let in.

    Larger means less light reached the sensor. Combined with a pixel value it
    gives scene luminance up to one constant, which is all a relative curve
    needs.
    """
    s = float(row["shutter_s"])
    return math.log2(float(row["aperture"]) ** 2 / s) - math.log2(float(row["iso"]) / 100)


def jpeg_path(row):
    return JPEG / Path(row["file"]).name.replace(".CR2", ".jpg")


def raw_path(row):
    return RAW / Path(row["file"]).name


def seconds_from(rows_, ref):
    return [(true_time(r) - ref).total_seconds() for r in rows_]


SIRIL = ["flatpak", "run", "--command=siril-cli", "org.siril.Siril"]
LINEAR = OUT / "linear"


def decode(row):
    """CR2 to a linear FITS mosaic, via Siril. Cached in out/linear.

    Siril must run with its working directory inside the repository: the
    flatpak sandbox cannot see /tmp.
    """
    sys.path.insert(0, str(EXPERIMENT.parent / "e07a-corona-hdr" / "analysis"))
    import fitsio

    LINEAR.mkdir(parents=True, exist_ok=True)
    src = raw_path(row)
    out = LINEAR / (src.stem + ".fit")
    if not out.exists():
        tmp = LINEAR / src.name
        tmp.write_bytes(src.read_bytes())
        subprocess.run(SIRIL + ["-d", str(LINEAR), "-s", "-"],
                       input=f"requires 1.2.0\nload {src.name}\nsave {out.stem}\n",
                       capture_output=True, text=True, check=True)
        tmp.unlink()
    return fitsio.read(out)[0][0]      # (data, header) -> first channel
