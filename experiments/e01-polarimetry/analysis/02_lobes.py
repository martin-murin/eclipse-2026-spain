"""Did the polariser work, and at what angle was each set taken?

The K-corona is light scattered by free electrons, and that light is polarised
tangentially -- perpendicular to the radius from the Sun. Seen through a linear
polariser with its axis at angle theta, a corona with polarisation degree p
transmits

    I_theta(phi) = I(phi)/2 * [1 + p cos 2(phi - theta - 90)]

at position angle phi: brightest in the two directions where the tangent lies
along the polariser axis, faintest where the radius does. Two bright lobes, and
they turn with the polariser.

The corona's own structure -- streamers, the darker regions between them -- is
far stronger than that modulation, so each set is divided by the mean of all
four. For angles 45 degrees apart the mean is I/2 exactly, whatever the
polarisation, so the ratio is 1 + p cos 2(phi - theta - 90) and the structure
is gone. What is left is fitted, sector by sector, with

    a0 + b1 cos phi + c1 sin phi + A cos 2(phi - psi)

The first harmonic absorbs centring: the frames are centred on the Moon, which
moves against the Sun by ~6 px either side of mid-eclipse over the run, and a
steep profile turns that into a one-sided brightening. The second harmonic is
the test. psi is where the bright lobe sits; the polariser axis is psi - 90.

Position angles are image angles, counterclockwise from up, as in e07a. Nothing
calibrates the camera against solar north, and nothing here needs it: the
tangential direction is defined by the image itself.

Sky is removed row by row, using the frame's outer columns, beyond 2.6 lunar
radii, where this shallow exposure records no corona. That also takes out the
sensor's horizontal banding, and the sky's own polarisation with it, since each
frame's sky is measured through its own polariser angle. The Moon's disc, which
is sky seen in front of the Moon, is the check: it should come out at zero.

    python3 analysis/02_lobes.py

Writes measurements/lobes.json and out/figures/lobes.png.
"""
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.ndimage import shift as nd_shift

sys.path.insert(0, str(Path(__file__).parent))
import common

RUNGS = ("7", "6")                       # 1/30 s and 1/60 s; shorter rungs hold no corona
ANNULI = ((1.12, 1.3), (1.3, 1.6), (1.6, 2.0))     # lunar radii from the Moon's centre
SECTOR_DEG = 10


def sectors(L, rad, pa, R, lo, hi):
    """Mean of L in SECTOR_DEG sectors of the annulus lo..hi lunar radii."""
    m = (rad >= lo * R) & (rad < hi * R) & np.isfinite(L)
    idx = (pa[m] // SECTOR_DEG).astype(int)
    n = 360 // SECTOR_DEG
    s = np.bincount(idx, L[m], n)
    c = np.bincount(idx, None, n)
    return s / np.maximum(c, 1), c


def fit(phi_deg, y):
    """a0 + first harmonic + A cos 2(phi - psi). Returns A, psi, and 1-sigma errors."""
    ph = np.radians(phi_deg)
    X = np.c_[np.ones_like(ph), np.cos(ph), np.sin(ph), np.cos(2 * ph), np.sin(2 * ph)]
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = y - X @ beta
    cov = np.linalg.inv(X.T @ X) * res.var(ddof=X.shape[1])
    b2, c2 = beta[3], beta[4]
    A = float(np.hypot(b2, c2))
    psi = float(np.degrees(0.5 * np.arctan2(c2, b2)) % 180)
    sA = float(np.sqrt((b2 ** 2 * cov[3, 3] + c2 ** 2 * cov[4, 4]) / A ** 2))
    spsi = float(np.degrees(0.5 * sA / A))
    return {"A": A, "A_err": sA, "psi": psi, "psi_err": spsi, "a0": float(beta[0]),
            "first_harmonic": float(np.hypot(beta[1], beta[2])), "model": X @ beta}


def main():
    master, hot = common.masters()
    by = defaultdict(dict)
    for r in common.lights():
        if r["rung"] in RUNGS:
            by[r["rung"]][int(r["pol_set"])] = r

    out = {"rungs": {}, "annuli_lunar_radii": ANNULI, "sector_deg": SECTOR_DEG,
           "position_angle": "image, counterclockwise from up"}
    figdata = {}
    for rung in RUNGS:
        frames = {}
        for k, r in sorted(by[rung].items()):
            L = common.luminance(r, master, hot)
            cx, cy, R, rms = common.moon(L)
            L, sky = common.desky(L, cx, R)
            rad, pa = common.pa_map(L.shape, cx, cy)
            disc = float(np.nanmean(L[rad < 0.85 * R]))
            ring = float(np.nanmean(L[(rad >= 1.12 * R) & (rad < 1.3 * R)]))
            frames[k] = dict(row=r, L=L, cx=cx, cy=cy, R=R, rms=rms, sky=sky, disc=disc,
                             ring=ring, rad=rad, pa=pa)
            print(f"  {common.stem(r)} set {k} {r['shutter']:>5}: moon ({cx:7.1f},{cy:7.1f}) R {R:5.1f} "
                  f"edge rms {rms:.1f} px | sky {sky:5.2f} | disc after sky {disc:+.2f} "
                  f"vs corona {ring:5.1f} DN")

        res = {"frames": {}, "annuli": []}
        for k, f in frames.items():
            res["frames"][k] = {"file": common.stem(f["row"]), "moon_px": [round(f["cx"], 2), round(f["cy"], 2)],
                                "moon_r_px": round(f["R"], 2), "sky_dn": round(f["sky"], 3),
                                "disc_after_sky_dn": round(f["disc"], 3), "corona_1.12-1.3_dn": round(f["ring"], 2)}
        for lo, hi in ANNULI:
            prof = {k: sectors(f["L"], f["rad"], f["pa"], f["R"], lo, hi)[0] for k, f in frames.items()}
            mean = np.mean(list(prof.values()), axis=0)
            phi = (np.arange(360 // SECTOR_DEG) + 0.5) * SECTOR_DEG
            good = mean > 0.5
            fits = {}
            for k in prof:
                ratio = prof[k][good] / mean[good]
                fr = fit(phi[good], ratio)
                fits[k] = fr
                figdata[(rung, lo, k)] = (phi[good], ratio, fr["model"])
            ann = {"lunar_radii": [lo, hi], "corona_dn": round(float(np.mean(mean)), 2), "sets": {}}
            for k, fr in fits.items():
                ann["sets"][k] = {"modulation": round(fr["A"], 4), "modulation_err": round(fr["A_err"], 4),
                                  "lobe_pa": round(fr["psi"], 1), "lobe_pa_err": round(fr["psi_err"], 1),
                                  "axis_pa": round((fr["psi"] - 90) % 180, 1),
                                  "first_harmonic": round(fr["first_harmonic"], 4)}
            steps = [((fits[k + 1]["psi"] - fits[k]["psi"] + 90) % 180) - 90 for k in (1, 2, 3)]
            ann["step_deg"] = [round(s, 1) for s in steps]
            res["annuli"].append(ann)
            print(f"    {lo:.2f}-{hi:.2f} R  corona {ann['corona_dn']:5.1f} DN  " +
                  "  ".join(f"set{k}: A {fits[k]['A']:.3f}±{fits[k]['A_err']:.3f} lobe {fits[k]['psi']:5.1f}±{fits[k]['psi_err']:.1f}"
                            for k in sorted(fits)) + f"   steps {ann['step_deg']}")
        out["rungs"][rung] = res
        if rung == RUNGS[0]:
            figdata["frames"] = frames

    common.MEASURE.mkdir(parents=True, exist_ok=True)
    (common.MEASURE / "lobes.json").write_text(json.dumps(out, indent=1) + "\n")
    figure(figdata)
    print(f"  -> measurements/lobes.json, out/figures/lobes.png")


def figure(fd):
    frames = fd["frames"]
    # ratio images: each set over the mean of four, all centred on the Moon
    H, W = frames[1]["L"].shape
    C = (W / 2, H / 2)
    R = np.mean([f["R"] for f in frames.values()])
    imgs = {k: nd_shift(np.nan_to_num(gaussian_filter(np.nan_to_num(f["L"]), 6)),
                        (C[1] - f["cy"], C[0] - f["cx"]), order=1) for k, f in frames.items()}
    mean = np.mean(list(imgs.values()), axis=0)
    rad, _ = common.pa_map((H, W), *C)
    show = (rad > 1.1 * R) & (rad < 2.2 * R)
    half = int(2.3 * R)
    crop = (slice(int(C[1]) - half, int(C[1]) + half), slice(int(C[0]) - half, int(C[0]) + half))

    fig = plt.figure(figsize=(13, 8.6))
    gs = fig.add_gridspec(2, 4, height_ratios=[1, 0.9], hspace=0.32, wspace=0.25)
    for i, k in enumerate(sorted(frames)):
        a = fig.add_subplot(gs[0, i])
        ratio = np.where(show & (mean > 1.0), imgs[k] / np.maximum(mean, 1e-3), np.nan)
        im = a.imshow(ratio[crop], cmap="RdBu_r", vmin=0.6, vmax=1.4)
        a.set_title(f"set {k}  ({frames[k]['row']['timestamp_true'][11:]})", fontsize=9)
        a.set_xticks([]); a.set_yticks([])
    cb = fig.colorbar(im, ax=fig.axes[:4], fraction=0.02, pad=0.01)
    cb.set_label("set / mean of the four sets", fontsize=8)

    a = fig.add_subplot(gs[1, :2])
    cols = {1: "#1b1b1b", 2: "#c0392b", 3: "#2874a6", 4: "#d4a017"}
    for k in sorted(frames):
        phi, y, m = fd[("7", 1.3, k)]
        a.plot(phi, y, "o", ms=3, color=cols[k])
        a.plot(phi, m, "-", lw=1, color=cols[k], label=f"set {k}")
    a.axhline(1, color="#999", lw=0.6)
    a.set_xlabel("position angle (deg, image, counterclockwise from up)", fontsize=8)
    a.set_ylabel("set / mean of four, 1.3-1.6 lunar radii", fontsize=8)
    a.set_xlim(0, 360); a.set_xticks(range(0, 361, 45))
    a.legend(frameon=False, fontsize=8, ncol=4, loc="upper center")
    a.spines[["top", "right"]].set_visible(False)

    a = fig.add_subplot(gs[1, 2:])
    data = json.loads((common.MEASURE / "lobes.json").read_text())
    mk = {"7": "o", "6": "s"}
    for rung, res in data["rungs"].items():
        for j, ann in enumerate(res["annuli"]):
            ks = sorted(ann["sets"], key=int)
            psi = np.unwrap(np.radians([2 * ann["sets"][k]["lobe_pa"] for k in ks])) / 2
            err = [ann["sets"][k]["lobe_pa_err"] for k in ks]
            a.errorbar(np.arange(1, 5) + (j - 1) * 0.08 + (0.03 if rung == "6" else 0), np.degrees(psi),
                       yerr=err, fmt=mk[rung], ms=4, lw=0.8, capsize=0,
                       color=["#1b1b1b", "#c0392b", "#2874a6"][j],
                       label=f"{'1/30' if rung == '7' else '1/60'} s, {ann['lunar_radii'][0]}-{ann['lunar_radii'][1]} R")
    a.set_xticks([1, 2, 3, 4]); a.set_xlabel("set", fontsize=8)
    a.set_ylabel("bright-lobe position angle (deg)", fontsize=8)
    a.legend(frameon=False, fontsize=7, ncol=2)
    a.spines[["top", "right"]].set_visible(False)

    fig.suptitle("e01 polarimetry: polariser lobe test", fontsize=11)
    (common.OUT / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(common.OUT / "figures" / "lobes.png", dpi=130, bbox_inches="tight", facecolor="white")


if __name__ == "__main__":
    main()
