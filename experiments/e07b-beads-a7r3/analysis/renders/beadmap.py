#!/usr/bin/env python3
"""Where the beads appeared on the limb, and when -- the Moon's edge, measured.

    python3 analysis/renders/beadmap.py
    python3 analysis/renders/beadmap.py --bins 720 --rin 0.96 --rout 1.06

Writes out/renders/figures/bead-map.png, and the numbers behind it to
measurements/c3-timing.json -- which is TRACKED while the figure is not.

  The figure needs 18 GB of calibrated frames and a few minutes to make. A
  claim cannot depend on that being re-run, so the measurement is reduced to
  its numbers and committed, exactly as the camera probes commit their logs.
  record/extract/analysis.py reads it; record/verify.py checks it re-derives.

WHAT THIS MEASURES

  Baily's beads are sunlight coming through valleys on the Moon's edge. At C3
  the Moon is uncovering the Sun, so the first light at any point of the limb
  arrives where the lunar edge is lowest. Time of first light, as a function of
  position angle, is therefore a profile of the lunar limb -- measured from
  these frames, not looked up.

  Each frame is resampled onto a polar grid about its OWN fitted disc centre,
  so this uses the per-frame fits from 02_align.py rather than the mean centre.
  Camera drift is then irrelevant by construction: the limb is always at r=1.

WHAT IT DOES NOT MEASURE

  The broad V in the arrival curve is not topography -- it is the Moon moving
  off the Sun, so light arrives first where the two limbs part first and later
  to either side. Subtracting a smooth fit to that V leaves the residual, and
  the residual IS the topography: a valley reveals the Sun early, a peak holds
  it back. The residual is what the polar figure draws.

  Not a limb profile in kilometres. Converting time to depth needs the rate at
  which the Moon uncovers the Sun at each position angle, which needs the
  ephemeris and the observer's exact position relative to the shadow axis.
  What is here is relative: which valleys are deeper, and by how much in time.

  Position angle is measured in the IMAGE, counterclockwise from up. It is not
  celestial PA -- nothing here calibrates the camera's rotation on the sky.

TIME IS RELATIVE TO THE FIRST FRAME, AND HAS TO BE

  Every panel uses one clock: seconds after the first frame. Absolute time to
  better than a second is not available -- the camera stamps whole seconds --
  so a curve labelled in UTC milliseconds would be inventing precision. What
  IS good to a fraction of a frame is the spacing between frames, which is why
  every quantity here is a relative one.

  "First light" is a different quantity on that same clock: not when the run
  started, but when light first appeared AT THAT POSITION ANGLE.

WHICH WAY THE RESIDUAL POINTS

  Negative is early, and early is a valley. At C3 the Moon is receding, so a
  depression in its edge has a locally smaller radius, uncovers the
  photosphere sooner, and shows up as first light arriving before the smooth
  fit expects. A peak holds the Sun back and arrives late.

  No axis in this figure is inverted. Time runs upward in all three panels,
  which is the only way the two statements above stay consistent with each
  other when read off the plot.

  The camera clock records whole seconds only, and 37 frames span 9 recorded
  seconds. Sub-second position is interpolated assuming a constant interval,
  which is exactly what the Lo drive rate was chosen to guarantee: a rate the
  buffer sustains for the whole burst rather than one that throttles partway.
  So the interval is even by design, and the spacing is 8/36 = 0.222 s.
"""
import json
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import numpy as np
from scipy.ndimage import map_coordinates

import fitsio
import frames

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DEFAULTS = dict(bins=720, rin=0.96, rout=1.06, nrad=48, thresh=0.06)
DT = 8.0 / 36.0            # even by design -- see the docstring
C3_OFFSET = 5.0            # C3 20:31:51 vs first frame 20:31:46, +/- 1 s


def polar_max(img, cx, cy, rad, bins, rin, rout, nrad):
    """Brightest pixel in the limb annulus, per position-angle bin.

    A maximum, not a mean: a bead is a small bright spot inside the bin, and
    averaging it against the dark limb around it would bury exactly the thing
    being measured.
    """
    pa = np.radians(np.arange(bins) * 360.0 / bins)
    rr = np.linspace(rin, rout, nrad) * rad
    P, R = np.meshgrid(pa, rr, indexing="ij")
    xs = cx - R * np.sin(P)          # PA 0 = up, increasing counterclockwise
    ys = cy - R * np.cos(P)
    v = map_coordinates(img, [ys.ravel(), xs.ravel()], order=1, mode="constant")
    return v.reshape(bins, nrad).max(axis=1)


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        if "--" + k in argv:
            p[k] = type(p[k])(argv[argv.index("--" + k) + 1])
    bins, nrad = int(p["bins"]), int(p["nrad"])

    sh = json.loads((frames.OUT / "shifts.json").read_text())
    fits_ = sh["fits"]
    names = [f.stem for f in sorted(frames.CALIBRATED.glob("*.fit"))]
    names = [n for n in names if n in fits_]
    print(f"  {len(names)} frames, {bins} PA bins, r {p['rin']}-{p['rout']}")

    M = np.zeros((len(names), bins), np.float32)
    for i, n in enumerate(names):
        d, _ = fitsio.read(frames.CALIBRATED / f"{n}.fit")
        img = np.asarray(d, np.float32).mean(axis=0)
        f = fits_[n]
        M[i] = polar_max(img, f["cx"], f["cy"], f["r"], bins, p["rin"], p["rout"], nrad)
        del d, img
        if i % 6 == 0:
            print(f"    {n}  peak {M[i].max():.5f}")

    t = np.arange(len(names)) * DT
    pa_deg = np.arange(bins) * 360.0 / bins
    Mn = M / M.max()

    # first light: earliest frame in which this PA bin crosses the threshold
    first = np.full(bins, np.nan)
    for j in range(bins):
        w = np.where(Mn[:, j] > p["thresh"])[0]
        if len(w):
            first[j] = t[w[0]]
    active = np.isfinite(first)
    print(f"  beads over {active.sum()*360.0/bins:.0f} deg of limb, "
          f"PA {pa_deg[active].min():.0f}-{pa_deg[active].max():.0f}")

    # crop the plot to the active arc plus a margin -- the other 300 deg is dark
    lo = max(0, pa_deg[active].min() - 8); hi = min(360, pa_deg[active].max() + 8)
    sel = (pa_deg >= lo) & (pa_deg <= hi)

    frames.FIGURES.mkdir(parents=True, exist_ok=True)

    # the geometric V, removed -- what is left is the lunar edge
    pf = np.polyfit(pa_deg[active], first[active], 3)
    trend = np.polyval(pf, pa_deg)
    resid = first - trend
    rms = np.nanstd(resid[active])
    print(f"  limb relief: rms {rms*1000:.0f} ms, "
          f"range {np.nanmin(resid[active])*1000:.0f} to "
          f"{np.nanmax(resid[active])*1000:.0f} ms")

    # geometric C3: the smooth-limb tangency, not the first bead. Light through
    # a deep valley arrives BEFORE contact -- 0.8 s before, here -- so the
    # earliest bead is the wrong quantity to compare against a predicted C3,
    # which refers to a mean limb. The cubic has the topography removed already.
    grid = np.linspace(pa_deg[active].min(), pa_deg[active].max(), 4000)
    tr = np.polyval(pf, grid)
    kmin = int(np.argmin(tr))
    t_c3, pa_c3 = float(tr[kmin]), float(grid[kmin])
    i_first = int(np.nanargmin(first[active]))
    t_bead = float(np.nanmin(first[active]))
    pa_bead = float(pa_deg[active][i_first])
    print(f"  first bead   t+{t_bead:.2f} s at PA {pa_bead:.0f}")
    print(f"  geometric C3 t+{t_c3:.2f} s at PA {pa_c3:.0f}  (smooth limb)")

    import csv as _csv
    rows = [r for r in _csv.DictReader(open(frames.MANIFEST))
            if r["frame_type"] == "light"]
    meas = frames.EXPERIMENT / "measurements"
    meas.mkdir(exist_ok=True)
    (meas / "c3-timing.json").write_text(json.dumps({
        "source": "e07b bead map -- limb brightness by position angle",
        "frames": len(names),
        "frame_interval_s": round(DT, 4),
        "first_frame_camera_clock": rows[0]["timestamp_camera"],
        "first_bead_s": round(t_bead, 2),
        "first_bead_pa_deg": round(pa_bead, 1),
        "c3_smooth_limb_s": round(t_c3, 2),
        "c3_pa_deg": round(pa_c3, 1),
        "limb_relief_rms_ms": round(float(rms) * 1000, 0),
        "limb_arc_deg": round(float(active.sum() * 360.0 / bins), 1),
    }, indent=1) + "\n")
    print(f"  -> {(meas / 'c3-timing.json').relative_to(frames.EXPERIMENT)}")

    fig, ax = plt.subplots(3, 1, figsize=(11, 11), height_ratios=[3, 2, 2], sharex=True)
    ax[0].imshow(Mn[:, sel] ** 0.5, aspect="auto", origin="lower", cmap="inferno",
                 extent=[lo, hi, t[0] - DT / 2, t[-1] + DT / 2])
    ax[0].axhline(C3_OFFSET, color="#66ccff", lw=1.2, ls="--")
    ax[0].text(hi - 1, C3_OFFSET + 0.12, "C3", color="#66ccff",
               ha="right", fontsize=9)
    ax[0].set_ylabel("time after first frame (s)")
    ax[0].set_title("Baily's beads at C3 — limb brightness by position angle\n"
                    f"{len(names)} frames, {DT*1000:.0f} ms apart, "
                    "sampled on each frame's own fitted disc",
                    fontsize=11)

    # only where there is data -- a cubic extrapolated past the arc is nonsense
    show = active & sel
    ax[1].plot(pa_deg[show], first[show], color="#cc3311", lw=1.6,
               label="first light at this position angle")
    ax[1].plot(pa_deg[show], trend[show], color="#888", lw=1.2, ls="--",
               label="geometry (cubic fit)")
    ax[1].set_ylabel("time after first frame (s)")
    ax[1].set_ylim(np.nanmin(first[active]) - 0.4, np.nanmax(first[active]) + 0.4)
    ax[1].legend(fontsize=9, loc="lower right")
    ax[1].grid(alpha=.3)

    ax[2].axhline(0, color="#888", lw=1)
    ax[2].plot(pa_deg[show], resid[show] * 1000, color="#116611", lw=1.6)
    ax[2].fill_between(pa_deg[show], 0, resid[show] * 1000, color="#116611", alpha=.20)
    ax[2].set_xlabel("position angle in image, degrees CCW from up")
    ax[2].set_ylabel("residual (ms)")
    ax[2].text(0.012, 0.08, "early — valley", transform=ax[2].transAxes,
               fontsize=9, color="#116611")
    ax[2].text(0.012, 0.88, "late — peak", transform=ax[2].transAxes,
               fontsize=9, color="#884400")
    ax[2].grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(frames.FIGURES / "bead-map.png", dpi=140)
    print(f"  -> {frames.FIGURES / 'bead-map.png'}")

    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
