"""Find the Sun in every frame, and decide which frames share one pointing.

The composite works because the camera did not move: a Sun measured in one
frame can be drawn onto another at the same pixel coordinates. That claim has
to be established rather than assumed, so it is tested here.

Every frame is searched for a compact bright source. The detections are then
fitted with a smooth path in time -- quadratic in each axis, which is ample for
two hours of a body moving along a great circle -- and frames whose position
disagrees with that path are rejected. What survives is one continuous arc; the
frames that fall off it are the ones taken after the camera was repointed for
the sunset sequence.

Positions are measured on the JPEGs because that is the coordinate system the
composite is built in. Sub-pixel centroids, not the brightest pixel: the disc
is about 25 px across and its peak wanders with noise.

    python3 analysis/01_suns.py

Writes measurements/sun-track.json.
"""
import json
import sys
import numpy as np
from PIL import Image

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common

WIN = 60        # half-width of the centroid window, px

# A frame leaves the arc at this distance from the fitted path. The threshold
# is absolute rather than a multiple of the scatter, because the scatter is
# dominated by a real effect: the centroid of a crescent is not the centre of
# the Sun, and it shifts by up to a disc radius as the crescent thins. Frames
# taken after the camera was repointed miss by hundreds of pixels, so the two
# populations are separated by a wide margin and the exact value does not
# matter.
CLIP_PX = 60.0


def detect(path):
    """Sub-pixel centroid of the brightest compact source, and its size."""
    a = np.asarray(Image.open(path).convert("L"), dtype=float)
    bg = np.percentile(a, 60)
    r = a - bg
    y0, x0 = np.unravel_index(r.argmax(), r.shape)

    ys = slice(max(0, y0 - WIN), min(r.shape[0], y0 + WIN))
    xs = slice(max(0, x0 - WIN), min(r.shape[1], x0 + WIN))
    patch = r[ys, xs].clip(0)
    if patch.sum() <= 0:
        return None

    yy, xx = np.mgrid[ys, xs]
    cx = float((patch * xx).sum() / patch.sum())
    cy = float((patch * yy).sum() / patch.sum())
    # Area above half the peak: a compact disc is a small fraction of the
    # frame, a sunlit landscape is not.
    frac = float((r > r.max() * 0.5).mean())
    return cx, cy, float(r.max()), frac


def main():
    rows = common.rows()
    ref = common.true_time(rows[0])

    found = []
    for i, row in enumerate(rows):
        d = detect(common.jpeg_path(row))
        if d is None:
            continue
        cx, cy, peak, frac = d
        if frac > 0.002 or peak < 40:      # not a compact source
            continue
        found.append({"index": i, "file": common.jpeg_path(row).name,
                      "t": (common.true_time(row) - ref).total_seconds(),
                      "x": cx, "y": cy, "peak": peak,
                      "ev100": common.ev100(row),
                      "time": common.true_time(row).strftime("%H:%M:%S")})

    t = np.array([f["t"] for f in found])
    x = np.array([f["x"] for f in found])
    y = np.array([f["y"] for f in found])

    keep = np.ones(len(found), bool)
    for _ in range(8):
        px = np.polyfit(t[keep], x[keep], 2)
        py = np.polyfit(t[keep], y[keep], 2)
        res = np.hypot(x - np.polyval(px, t), y - np.polyval(py, t))
        new = res < CLIP_PX
        if (new == keep).all():
            break
        keep = new

    for f, k, rr in zip(found, keep, np.hypot(x - np.polyval(px, t),
                                              y - np.polyval(py, t))):
        f["on_arc"] = bool(k)
        f["residual_px"] = round(float(rr), 2)

    # The placement position is taken from the fitted path, not from each
    # frame's own centroid, precisely because of the crescent bias above. The
    # camera is fixed and the Sun moves smoothly, so the path is the better
    # estimate of where the disc centre actually was.
    for f in found:
        f["path_x"] = round(float(np.polyval(px, f["t"])), 2)
        f["path_y"] = round(float(np.polyval(py, f["t"])), 2)

    arc = [f for f in found if f["on_arc"]]
    out = {
        # The fitted path itself, so frames with no detection of their own --
        # totality, where the corona is diffuse and no compact source exists --
        # can still be placed.
        "path_fit": {"x": [float(v) for v in px], "y": [float(v) for v in py],
                     "t_origin": common.true_time(rows[0]).strftime("%H:%M:%S"),
                     "form": "numpy.polyval coefficients, t in seconds from t_origin"},
        "frames_detected": len(found),
        "frames_on_arc": len(arc),
        "arc_first": arc[0]["time"], "arc_last": arc[-1]["time"],
        "arc_x_range": [round(min(f["x"] for f in arc), 1),
                        round(max(f["x"] for f in arc), 1)],
        "arc_y_range": [round(min(f["y"] for f in arc), 1),
                        round(max(f["y"] for f in arc), 1)],
        "placement": "fitted path, not per-frame centroid",
        "fit_residual_px": round(float(np.std(np.hypot(
            x[keep] - np.polyval(px, t[keep]),
            y[keep] - np.polyval(py, t[keep])))), 2),
        "detections": found,
    }
    common.MEASURE.mkdir(parents=True, exist_ok=True)
    path = common.MEASURE / "sun-track.json"
    path.write_text(json.dumps(out, indent=1) + "\n")

    print(f"  detected {len(found)} compact sources")
    print(f"  on the arc: {len(arc)}   {out['arc_first']} -> {out['arc_last']}")
    print(f"  x {out['arc_x_range']}  y {out['arc_y_range']}"
          f"   path residual {out['fit_residual_px']} px")
    off = [f for f in found if not f["on_arc"]]
    if off:
        print(f"  rejected (camera repointed): "
              f"{', '.join(f['time'] for f in off)}")
    print(f"  -> {path.relative_to(common.EXPERIMENT)}")


if __name__ == "__main__":
    main()
