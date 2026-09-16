"""Locate the spectrum: where it lies in the frame and at what angle.

Fitted on a continuum frame. During the emission phase the spectrum is a row
of disconnected blobs and no line can be fitted through it; a few seconds
either side it is one unbroken streak, and the grating does not move in
between.

Columns are selected by PEAK residual, not by integrated flux. The search band
is ~200 rows tall and the spectrum is 1-4 rows thick, so a column's sum is
dominated by noise from the 196 empty rows and selects the whole frame.

Precision matters more than it looks. The spectrum is a few pixels thick and
several hundred long, so an error of 0.5 degrees displaces one end by more
than the spectrum's own width, and every line is smeared when the band is
later collapsed. The fit therefore reports its own residual, and the caller is
expected to look at it.

    python3 analysis/01_geometry.py

Writes measurements/spectrum-geometry.json.
"""
import json
import sys
import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common

STACK      = 10     # frames averaged at the reference time, for signal to noise
PEAK_SIGMA = 6.0    # a column counts as signal at this multiple of the noise
HALF       = 6      # rows either side of the peak used for the centroid


def fit(window):
    w = common.WINDOWS[window]
    fr = common.frames(w["ref"], w["ref"] + STACK / common.FPS)
    img = fr.astype(float).mean(0)

    ys, xs = common.SEARCH
    roi = img[ys, xs]
    r = roi - np.median(roi, axis=0)       # the sky gradient, column by column

    peak = r.max(axis=0)
    row = r.argmax(axis=0)

    # Most columns contain no spectrum, so the median column peak IS the noise.
    noise = float(np.median(peak))
    good = np.nonzero(peak > noise * PEAK_SIGMA)[0]
    if len(good) < 50:
        raise SystemExit(f"{window}: only {len(good)} columns above threshold")

    # Centroid within a few rows of each peak -- away from the peak the column
    # is background, and including it drags the centroid toward the mid-band.
    cen, wgt = [], []
    for c in good:
        lo, hi = max(0, row[c] - HALF), min(r.shape[0], row[c] + HALF + 1)
        seg = r[lo:hi, c].clip(0)
        if seg.sum() <= 0:
            continue
        cen.append((seg * np.arange(lo, hi)).sum() / seg.sum())
        wgt.append(seg.sum())
    good = good[: len(cen)]
    cen, wgt = np.array(cen), np.array(wgt)

    keep = np.ones(len(cen), bool)
    for _ in range(3):
        m, b = np.polyfit(good[keep], cen[keep], 1, w=wgt[keep])
        d = np.abs(cen - (m * good + b))
        s = np.average(d[keep], weights=wgt[keep])
        keep = d < 3 * max(s, 0.3)
    resid = float(np.average(np.abs(cen[keep] - (m * good[keep] + b)),
                             weights=wgt[keep]))

    x0, x1 = int(good[keep].min()), int(good[keep].max())
    thick = float(np.median([(r[:, c] > peak[c] * 0.5).sum() for c in good[keep]]))

    return {
        "window": window,
        "ref_time_s": w["ref"],
        "frames_stacked": STACK,
        "tilt_deg": round(float(np.degrees(np.arctan(m))), 3),
        "x0": x0 + xs.start,
        "x1": x1 + xs.start,
        "length_px": x1 - x0,
        "y_at_x0": round(float(m * x0 + b + ys.start), 2),
        "y_at_x1": round(float(m * x1 + b + ys.start), 2),
        "thickness_px": thick,
        "columns_used": int(keep.sum()),
        "fit_residual_px": round(resid, 3),
        "noise_level": round(noise, 2),
    }


if __name__ == "__main__":
    common.MEASURE.mkdir(parents=True, exist_ok=True)
    out = {w: fit(w) for w in common.WINDOWS}
    path = common.MEASURE / "spectrum-geometry.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    for w, g in out.items():
        print(f"  {w}  tilt {g['tilt_deg']:+.3f} deg   x {g['x0']}-{g['x1']}"
              f" ({g['length_px']} px)   y {g['y_at_x0']:.1f}->{g['y_at_x1']:.1f}")
        print(f"      thickness {g['thickness_px']:.1f} px   "
              f"{g['columns_used']} columns   residual {g['fit_residual_px']:.2f} px")
    print(f"  -> {path.relative_to(common.EXPERIMENT)}")
