"""Where the Sun is in each frame.

The frames are easy to centre on the Moon: its limb is fitted to 1-2 px in
every one. But the corona belongs to the Sun, and the Moon moves against it at
0.602 arcsec/s, 0.217 px/s -- about 11 px from the first set to the last. Left
uncorrected, that is a misregistration between polariser angles, and near the
limb, where the corona falls steeply, misregistration looks like polarisation.

The speed comes from the ephemeris. The direction in the image does not: no
frame records the camera's roll. It is measured here from the four-angle
redundancy (common.null_vector): the one combination of the four sets that no
polarisation can produce is minimised, over 1.04-1.6 lunar radii, as a function
of the direction the Moon is assumed to move. Everything that misaligns the
sets feeds that combination, so its minimum is the direction that aligns them.

The prominence would be the obvious marker, but the Moon's leading limb covers
more of it in each set, so its shape changes and is excluded instead.

What this cannot fix is the zero point. The e01 camera clock is known to only
+/-21 s (measurements/clock.json), so mid-eclipse is placed to that accuracy
and the whole set of Sun centres may share an offset of up to 4.5 px along the
motion. It is common to all four sets, so it does not misregister them; it
moves the centre the polarisation angles are measured around, by at most
0.7 degrees at 1.1 solar radii.

    python3 analysis/03_register.py

Writes measurements/registration.json.
"""
import datetime as dt
import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.ndimage import shift as nd_shift

sys.path.insert(0, str(Path(__file__).parent))
import common

RUNGS = ("7", "6")
FIT_R = (1.04, 1.6)
PROMINENCE_PA = (60, 130)            # excluded below 1.25 lunar radii


def load(rung, master, hot):
    fr = {}
    for r in common.lights():
        if r["rung"] != rung:
            continue
        L = common.luminance(r, master, hot)
        cx, cy, R, _ = common.moon(L)
        L, _ = common.desky(L, cx, R)
        fr[int(r["pol_set"])] = (gaussian_filter(np.nan_to_num(L), 1.5), cx, cy, R,
                                 dt.datetime.fromisoformat(r["timestamp_true"]))
    return fr


def scorer(fr, n):
    H, W = fr[1][0].shape
    C = np.array([W / 2, H / 2])
    Rm = np.mean([f[3] for f in fr.values()])
    tc = dt.datetime.fromisoformat(common.MID_ECLIPSE)
    yy, xx = np.mgrid[:H, :W]
    rad, pa = common.pa_map((H, W), *C)
    base = ((rad > FIT_R[0] * Rm) & (rad < FIT_R[1] * Rm)
            & ~((pa > PROMINENCE_PA[0]) & (pa < PROMINENCE_PA[1]) & (rad < 1.25 * Rm)))

    def score(beta_deg, speed):
        b = np.radians(beta_deg)
        u = np.array([-np.sin(b), -np.cos(b)])            # unit vector toward PA beta
        S, mask = [], base.copy()
        for k in (1, 2, 3, 4):
            L, cx, cy, R, t = fr[k]
            d = speed * (t - tc).total_seconds() * u      # Moon centre minus Sun centre
            sun = np.array([cx, cy]) - d
            S.append(nd_shift(L, (C[1] - sun[1], C[0] - sun[0]), order=1))
            moonc = C + d
            mask &= np.hypot(xx - moonc[0], yy - moonc[1]) > R + 4
        res = sum(nk * s for nk, s in zip(n, S))
        tot = sum(S) / 2
        return float(np.sum(res[mask] ** 2) / np.sum(tot[mask] ** 2))
    return score, Rm


def main():
    theta = common.axes()
    n, _ = common.null_vector([theta[k] for k in (1, 2, 3, 4)])
    master, hot = common.masters()
    out = {"speed_arcsec_s": common.MOON_SPEED_ARCSEC_S, "mid_eclipse": common.MID_ECLIPSE,
           "axes_deg": theta, "rungs": {}}
    best = []
    for rung in RUNGS:
        score, Rm = scorer(load(rung, master, hot), n)
        v = common.MOON_SPEED_ARCSEC_S / (common.MOON_RADIUS_ARCSEC / Rm)
        coarse = {b: score(b, v) for b in range(0, 360, 10)}
        b0 = min(coarse, key=coarse.get)
        fine = {float(b): score(b, v) for b in np.arange(b0 - 12, b0 + 12.5, 1.0)}
        bb = min(fine, key=fine.get)
        # half-width: where the score rises 5 per cent above its minimum
        within = [b for b, s in fine.items() if s < 1.05 * fine[bb]]
        speeds = {f: score(bb, f * v) for f in (0.0, 0.5, 0.75, 1.0, 1.1, 1.2, 1.3, 1.5, 2.0)}
        out["rungs"][rung] = {"motion_pa": bb, "within_5pc": [min(within), max(within)],
                              "score_no_motion": speeds[0.0], "score_best": fine[bb],
                              "speed_scan": speeds,
                              "moon_r_px": round(Rm, 2), "arcsec_per_px": round(common.MOON_RADIUS_ARCSEC / Rm, 4)}
        best.append(bb)
        print(f"  rung {rung}: Moon moves toward PA {bb:.0f} (5% band {min(within):.0f}-{max(within):.0f}); "
              f"null combination {out['rungs'][rung]['score_no_motion']:.5f} unmoved -> {fine[bb]:.5f}; "
              f"speed preferred x{min(speeds, key=speeds.get)} of ephemeris")
    out["motion_pa"] = round(float(np.mean(best)), 1)
    out["arcsec_per_px"] = float(np.mean([r["arcsec_per_px"] for r in out["rungs"].values()]))
    (common.MEASURE / "registration.json").write_text(json.dumps(out, indent=1) + "\n")
    print(f"  motion toward PA {out['motion_pa']} deg at {common.MOON_SPEED_ARCSEC_S} arcsec/s "
          f"-> measurements/registration.json")


if __name__ == "__main__":
    main()
