"""Where each line is emitted: its flux against the height of the Moon's limb.

Top row: the red continuum around each contact, normalised, with the fitted
|t - C|^n model whose zero is the contact time. That time is the zero of the
height axis below.

Other rows: one line per row, contacts side by side. Each frame's time t becomes
a height h = v_r |t - C|. Points are means over bins of 0.58 s (250 km), longer
than one group of pictures, since the codec correlates frames within a group.
The error bar is measured, not assumed: the scatter of bin means in the floor
region (8000-11500 km), where there is no chromospheric signal, at the same
binning -- so it carries the frame correlation with it. The floor itself is
shown, and should scatter about zero.

The axis is linear. On a log axis, bins that noise pushes below zero cannot be
drawn, and the surviving positive half of the noise made every tail look high.

The curve is the exponential fitted to the individual frames between 600 and
6000 km, not to these points; dotted beyond that range. H is its e-folding
height: over H km the emission falls by a factor of e. The +/- is the bootstrap
error; "windows" is the range of H when the floor and fit windows are moved
(05_lightcurve.py, FLOOR_ALT and FIT_ALT). Where the two disagree -- the C2
hydrogen lines, whose floor wanders -- the window range is the honest error.

    python3 analysis/renders/heights.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import shared

M = json.loads((shared.common.MEASURE / "chromosphere.json").read_text())
LINES = {"H-alpha": ("H_alpha", "#c0392b"), "H-beta": ("H_beta", "#2874a6"),
         "He D3": ("He_D3", "#d4a017")}
SIDE = {"c2": +1, "c3": -1}
BIN_KM = 250.0
H_MAX = 11500.0
RELIEF_KM = 735.0                    # +/-1 arcsec of lunar limb relief, at the Sun


def binned(h, y):
    edges = np.arange(0.0, H_MAX + BIN_KM, BIN_KM)
    idx = np.digitize(h, edges) - 1
    mid = (edges[:-1] + edges[1:]) / 2
    mean = np.array([y[idx == i].mean() if (idx == i).sum() > 5 else np.nan
                     for i in range(len(mid))])
    return mid, mean


fig, ax = plt.subplots(4, 2, figsize=(12.5, 13.5),
                       gridspec_kw={"height_ratios": [0.8, 1, 1, 1]})
for j, w in enumerate(("c2", "c3")):
    d = np.load(shared.common.OUT / f"lightcurve-{w}.npz")
    t, h = d["t"], d["h"]
    c = M["contacts"][w]
    C = c["video_s"]

    # --- the contact -------------------------------------------------------
    a = ax[0, j]
    x = SIDE[w] * (C - t)                                  # >0 on the photospheric side
    model = lambda x_: c["amplitude"] * np.clip(x_, 0, None) ** c["exponent"] + c["background"]
    ref = model(np.array([4.0]))[0]                         # level 4 s before C2 / after C3
    near = np.abs(t - C) < 7
    cont = np.convolve(d["continuum"], np.ones(5) / 5, "same")
    clip = d["continuum_clipped"]
    a.plot(t[near & ~clip], cont[near & ~clip] / ref, ".", ms=1.5, color="#555555",
           label="red continuum, 665–690 nm")
    if (near & clip).any():
        a.plot(t[near & clip], cont[near & clip] / ref, ".", ms=1.5, color="#e0a0a0",
               label="clipped, excluded from fit")
    tt = np.linspace(C - 7, C + 7, 400)
    a.plot(tt, model(SIDE[w] * (C - tt)) / ref, color="#1b1b1b", lw=1,
           label=f"fit  |t − C|^{c['exponent']:.2f}")
    a.axvline(C, color="#c0392b", lw=0.9, ls="--")
    a.set_title(f"{w.upper()}   contact {C:.2f} ± {c['err_s']:.2f} s", fontsize=10, loc="left")
    a.set_ylabel("continuum, relative\n(1 = level 4 s from contact)", fontsize=8)
    a.set_xlabel("video time (s)", fontsize=8)
    a.set_xlim(C - 6, C + 6)
    a.set_ylim(-0.15, 1.9)
    a.legend(frameon=False, fontsize=7, loc="upper right" if w == "c2" else "upper left")
    a.spines[["top", "right"]].set_visible(False)

    # --- one row per line --------------------------------------------------
    for i, (name, (key, col)) in enumerate(LINES.items()):
        a = ax[i + 1, j]
        r = M["lines"][name][w]
        norm = r["amplitude"] * np.exp(-M["fit_km"][0] / r["H_km"])     # fit value at 600 km
        y = (d[key] - r["floor"]) / norm
        mid, mean = binned(h, y)
        fl = (mid >= M["floor_km"][0]) & (mid <= M["floor_km"][1])
        err = np.nanstd(mean[fl])

        a.axvspan(0, RELIEF_KM, color="#000000", alpha=0.05, lw=0)
        a.axvspan(*M["floor_km"], color="#2874a6", alpha=0.05, lw=0)
        a.axhline(0, color="#999999", lw=0.6)
        a.errorbar(mid, mean, yerr=err, fmt="o", ms=3, color=col, ecolor=col,
                   elinewidth=0.8, capsize=0, alpha=0.9)
        xs = np.linspace(*M["fit_km"], 200)
        a.plot(xs, np.exp(-(xs - M["fit_km"][0]) / r["H_km"]), color="#1b1b1b", lw=1.3)
        xd = np.linspace(M["fit_km"][1], H_MAX, 100)
        a.plot(xd, np.exp(-(xd - M["fit_km"][0]) / r["H_km"]), color="#1b1b1b", lw=1, ls=":")
        lo, hi = r["H_range_km"]
        a.set_title(f"{name}    H = {r['H_km']:.0f} ± {r['H_err_km']:.0f} km    (windows {lo}–{hi} km)",
                    fontsize=10, loc="left", color=col)
        a.set_ylabel("emission above floor\n(1 = fit at 600 km)", fontsize=8)
        a.set_ylim(-1.0, 1.9)
        a.set_xlim(0, H_MAX)
        a.spines[["top", "right"]].set_visible(False)
        if i == 0:
            a.text(RELIEF_KM / 2, 1.78, "limb\nrelief", fontsize=7, ha="center", va="top", color="#666")
            a.text(sum(M["floor_km"]) / 2, 1.78, "floor region\n(sets zero and error bars)",
                   fontsize=7, ha="center", va="top", color="#2874a6")
        if i == 2:
            a.set_xlabel("height of the Moon's limb above the photosphere (km)", fontsize=8)

v = M["limb_speed"]
fig.suptitle(f"Chromospheric emission against height      h = {v['km_per_s']:.0f} km/s × |t − contact|\n"
             f"limb speed from the site's magnitude ({v['magnitude']}) and totality ({v['totality_s']} s), "
             f"not from this recording", fontsize=10)
fig.tight_layout()
shared.save(fig, "heights.png")
