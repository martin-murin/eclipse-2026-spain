"""Two photometric curves through the eclipse, from the raw files.

Pixel value divided by exposure gives scene luminance up to one constant, so a
sequence shot at ten different exposures can still be placed on one scale. That
only works on linear data, which is why this reads the CR2 files through Siril
rather than the JPEGs: a JPEG has a gamma and a tone curve applied and its
pixel values are not proportional to light.

Two corrections matter. The black level is a pedestal the sensor adds and must
come off before any ratio means anything. The exposure is taken from EXIF as
shutter, aperture and ISO combined into EV at ISO 100.

Measurements are made on the green pixels of the undebayered mosaic. Green is
half of the array, is the closest channel to visual luminance, and avoids the
colour shift that reddens the sky near sunset from biasing a whole-mosaic mean.

Two quantities, because the solar filter splits the sequence in half.

SKY brightness can only be measured with the filter off. Through a filter the
sky reads zero above the black level -- that is what the filter is for -- so
the sky curve exists in three separate islands: before the filter went on,
during totality, and after it came off for the sunset.

SOLAR flux can only be measured with the filter ON, where the disc is not
blown out. It is continuous across the whole partial phase and tracks the
uncovered fraction of the photosphere, so it is the curve that actually shows
the eclipse happening.

    python3 analysis/03_brightness.py

Writes measurements/sky-brightness.json.
"""
import json
import subprocess
import sys
import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve()
                       .parent.parent.parent / "e07a-corona-hdr" / "analysis"))
import common
import fitsio

# Everything below is stated in JPEG pixel coordinates, the system the Sun was
# tracked in, and converted on use. Siril writes FITS bottom-up, so a sensor
# row is not a JPEG row: without the flip a patch chosen in the sky lands on
# the ground, and the Sun is looked for where it is not.
SKY_JPEG = (slice(200, 600), slice(1800, 2600))     # upper right, clear of the arc

# The JPEGs are 3000 px wide; the sensor is 5202.
SCALE = 5202 / 3000

# Measured white level of this sensor: the brightest value any frame reaches.
# Above it the response is flat and a brightness means nothing.
WHITE_LEVEL = 13585.0

APERTURE = 70          # radius summed for solar flux, sensor px
ANNULUS = (90, 130)    # background annulus around it


def to_sensor(x, y, shape):
    """JPEG pixel coordinates to sensor coordinates, including the row flip."""
    return x * SCALE, (shape[0] - 1) - y * SCALE

decode = common.decode


def green(mosaic):
    """The green pixels of a GBRG mosaic, as a flat array."""
    return np.concatenate([mosaic[0::2, 0::2].ravel(), mosaic[1::2, 1::2].ravel()])


def solar_flux(mosaic, cx, cy):
    """Total flux in the disc, above a local background annulus."""
    cx, cy = to_sensor(cx, cy, mosaic.shape)
    y0, y1 = int(cy - ANNULUS[1]), int(cy + ANNULUS[1])
    x0, x1 = int(cx - ANNULUS[1]), int(cx + ANNULUS[1])
    if y0 < 0 or x0 < 0 or y1 > mosaic.shape[0] or x1 > mosaic.shape[1]:
        return None
    sub = mosaic[y0:y1, x0:x1] - common.BLACK_LEVEL
    yy, xx = np.mgrid[y0:y1, x0:x1]
    r = np.hypot(xx - cx, yy - cy)
    ring = (r > ANNULUS[0]) & (r < ANNULUS[1])
    bg = float(np.median(sub[ring]))
    disc = r < APERTURE
    return float((sub[disc] - bg).sum())


def main():
    rows = common.rows()
    track = json.loads((common.MEASURE / "sun-track.json").read_text())
    pos = {d["index"]: (d["path_x"], d["path_y"])
           for d in track["detections"] if d["on_arc"]}
    ref = common.true_time(rows[0])
    out = []
    for i, row in enumerate(rows):
        m = decode(row)
        ys, xs = SKY_JPEG
        _, ytop = to_sensor(0, ys.stop, m.shape)      # stop maps to the lower y
        _, ybot = to_sensor(0, ys.start, m.shape)
        patch = m[int(ytop):int(ybot),
                  int(xs.start * SCALE):int(xs.stop * SCALE)]
        g = green(patch)
        level = float(np.median(g)) - common.BLACK_LEVEL
        sky_clipped = bool(np.percentile(g, 95) >= WHITE_LEVEL - 50)
        ev = common.ev100(row)
        # Scene luminance, relative: signal corrected for how much light the
        # exposure admitted. In magnitudes, so a step of 1 is a factor 2.512.
        rel = level * (2.0 ** ev) if level > 0 and not sky_clipped else np.nan

        flux = None
        if i in pos:
            f = solar_flux(m, *pos[i])
            if f and f > 0:
                flux = round(f * (2.0 ** ev), 1)

        out.append({
            "index": i, "time": common.true_time(row).strftime("%H:%M:%S"),
            "t": round((common.true_time(row) - ref).total_seconds(), 1),
            "ev100": round(ev, 2), "sky_adu": round(level, 1),
            "sky_clipped": sky_clipped,
            "relative_luminance": None if np.isnan(rel) else round(rel, 1),
            "solar_flux": flux,
        })
        print(f"  {i:3d} {out[-1]['time']}  EV {ev:5.1f}  sky {level:7.1f}"
              f"{' CLIP' if sky_clipped else '    '}   solar {flux}")

    good = [o for o in out if o["relative_luminance"]]
    peak = max(o["relative_luminance"] for o in good)
    for o in out:
        r = o["relative_luminance"]
        o["mag_below_peak"] = None if not r else round(-2.5 * np.log10(r / peak), 2)

    path = common.MEASURE / "sky-brightness.json"
    path.write_text(json.dumps({
        "sky_patch_jpeg_px": {"y": [SKY_JPEG[0].start, SKY_JPEG[0].stop],
                              "x": [SKY_JPEG[1].start, SKY_JPEG[1].stop]},
        "black_level": common.BLACK_LEVEL,
        "channel": "green pixels of the GBRG mosaic",
        "aperture_px": APERTURE, "annulus_px": list(ANNULUS),
        "note": "relative_luminance and solar_flux are signal x 2^EV100; the "
                "scale is arbitrary but consistent across frames. Sky is "
                "measurable only with the filter off, solar flux only with it "
                "on, so the two curves cover different parts of the sequence. "
                "Solar flux after totality is additionally suppressed by "
                "atmospheric extinction as the Sun approaches the horizon, and "
                "is not a measure of obscuration alone.",
        "white_level": WHITE_LEVEL,
        "frames": out}, indent=1) + "\n")
    print(f"  -> {path.relative_to(common.EXPERIMENT)}")


if __name__ == "__main__":
    main()
