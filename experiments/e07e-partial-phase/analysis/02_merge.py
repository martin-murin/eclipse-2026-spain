"""Register the three rungs and merge them into one linear image.

Alignment is by cross-correlation on luminance, reusing e07a's `align`, and is
then checked independently: a circle is fitted to the solar limb in each
registered frame and the centres compared. The Sun's apparent radius does not
change over the ten seconds the bracket spans, so disagreement between those
centres is alignment error and nothing else.

Each frame is divided by its own exposure time, which puts all three on one
radiance scale. They are then combined with weights proportional to exposure,
which is the right weighting when nothing is saturated: a longer exposure
collected more photons and its value is correspondingly better determined.

    python3 analysis/02_merge.py

Writes out/merged.fit -- linear, radiance units, arbitrary scale.
"""
import json
import sys
import numpy as np
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common
import fitsio
import align
import discfit

WIN = 900          # half-size of the window the correlation and fits work in


def load(row):
    rung = common.rung_name(int(row["ev_offset"]))
    return rung, common.load(f"calibrated/{rung}.fit"), float(row["shutter_s"])


def limb_centre(lum, cy, cx):
    """Fit a circle to the OUTER edge of the crescent -- the solar limb.

    The inner edge is the Moon and moves between frames; the outer edge is the
    Sun and does not. Rays are cast from a rough centre and the furthest pixel
    carrying signal on each is taken as a limb point.
    """
    g = gaussian_filter(lum, 3)
    thr = np.percentile(g[cy - WIN:cy + WIN, cx - WIN:cx + WIN], 99.9) * 0.25
    pts = []
    for a in np.linspace(0, 2 * np.pi, 720, endpoint=False):
        rr = np.arange(WIN, 40, -2)
        ys = (cy + rr * np.sin(a)).astype(int)
        xs = (cx + rr * np.cos(a)).astype(int)
        ok = (ys >= 0) & (ys < lum.shape[0]) & (xs >= 0) & (xs < lum.shape[1])
        vals = np.where(ok, g[np.clip(ys, 0, lum.shape[0] - 1),
                              np.clip(xs, 0, lum.shape[1] - 1)], 0)
        hit = np.nonzero(vals > thr)[0]
        if len(hit):
            pts.append((xs[hit[0]], ys[hit[0]]))
    if len(pts) < 30:
        return None
    p = np.array(pts, float)
    return discfit.fit_circle(p[:, 0], p[:, 1])


def main():
    rows = [r for r in common.rows() if r["burst"] == "1"]
    frames = [load(r) for r in rows]

    ref = frames[len(frames) // 2]
    lum_ref = ref[1].mean(axis=2)
    cy, cx = np.unravel_index(gaussian_filter(lum_ref, 6).argmax(), lum_ref.shape)
    sl = (slice(cy - WIN, cy + WIN), slice(cx - WIN, cx + WIN))

    num = den = None
    record = []
    print(f"  reference {ref[0]}, window centred ({cx}, {cy})")
    for rung, rgb, t in frames:
        lum = rgb.mean(axis=2)
        dy, dx = (0, 0) if rung == ref[0] else align.xcorr_shift(
            align.prep(lum_ref, sl), align.prep(lum, sl))
        moved = np.stack([align.move(rgb[..., c], dy, dx) for c in range(3)], axis=-1)

        fit = limb_centre(moved.mean(axis=2), cy, cx)
        note = f"limb centre ({fit[0]:7.2f}, {fit[1]:7.2f})  r {fit[2]:7.2f}" if fit else "limb fit failed"
        print(f"  {rung}  shift ({dy:+4d}, {dx:+4d})   {note}")
        record.append({"rung": rung, "shutter_s": t, "shift_dy": int(dy), "shift_dx": int(dx),
                       "limb_cx": round(float(fit[0]), 2) if fit else None,
                       "limb_cy": round(float(fit[1]), 2) if fit else None,
                       "limb_r_px": round(float(fit[2]), 2) if fit else None})

        w = t
        num = moved * (w / t) if num is None else num + moved * (w / t)
        den = w / t * 0 + w if den is None else den + w
    # radiance = sum(w * value/t) / sum(w), with w = t, so this is sum(value)/sum(t)
    merged = num / den

    cxs = [r["limb_cx"] for r in record if r["limb_cx"]]
    cys = [r["limb_cy"] for r in record if r["limb_cy"]]
    rs  = [r["limb_r_px"] for r in record if r["limb_r_px"]]
    meas = common.EXPERIMENT / "measurements"
    meas.mkdir(exist_ok=True)
    (meas / "registration.json").write_text(json.dumps({
        "reference_rung": ref[0],
        "method": "cross-correlation on luminance (e07a align), checked by fitting "
                  "a circle to the solar limb in each registered frame",
        "why_the_check_is_independent":
            "the shift was chosen to maximise correlation, so correlation cannot "
            "grade itself. The Sun's apparent radius is fixed over the ten "
            "seconds the bracket spans, so residual disagreement between fitted "
            "limb centres is alignment error and nothing else.",
        "frames": record,
        "limb_centre_spread_px": {"x": round(max(cxs) - min(cxs), 2),
                                  "y": round(max(cys) - min(cys), 2)},
        "limb_radius_px": {"min": min(rs), "max": max(rs),
                           "spread_pct": round((max(rs) - min(rs)) / np.mean(rs) * 100, 2)},
    }, indent=1) + "\n")
    print(f"  limb centres agree to {max(cxs)-min(cxs):.2f} px in x, "
          f"{max(cys)-min(cys):.2f} px in y; radii to "
          f"{(max(rs)-min(rs))/np.mean(rs)*100:.2f}%")

    out = common.OUT / "merged.fit"
    fitsio.write(out, np.moveaxis(merged, -1, 0).astype(np.float32))
    print(f"  -> {out.relative_to(common.EXPERIMENT)}   "
          f"range {merged.min():.3g} .. {merged.max():.3g}")


if __name__ == "__main__":
    main()
