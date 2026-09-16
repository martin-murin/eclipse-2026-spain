"""The identified flash spectrum: intensity against wavelength, lines labelled.

Each label carries the line's detection significance -- its height in multiples
of the local noise, measured in 04_calibrate.py. That number is what makes the
identification a measurement rather than an assertion, so it belongs on the
figure and not only in the registry.

    python3 analysis/renders/lines.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
import shared

LABEL_SEP_NM = 22      # minimum separation before two labels may share a row

fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
for ax, window in zip(axes, ["c2", "c3"]):
    s, nm, cal, span = shared.stacked(window)
    s = s / s.max()
    ax.plot(nm, s, lw=0.9, color="#1b1b1b")
    ax.fill_between(nm, 0, s, color="#1b1b1b", alpha=0.08)
    # Catalogue lines that fall inside the crop but are not detected. Marked so
    # the figure distinguishes "absent" from "never covered" -- the crop used to
    # stop before most of these and made them absent by construction.
    # Labels are stacked by proximity, not in rotation. Several of these sit
    # within a few nm of each other -- calcium H and K are 3.5 nm apart -- so a
    # fixed cycle of heights still collides. Each label goes on the first row
    # whose last entry is far enough away.
    rows = []
    for m in cal.get("marginal", []):
        if not m.get("in_crop") or m.get("blended_with_fitted_line"):
            continue
        x = m["wavelength_nm"]
        ax.axvline(x, color="#7f8c8d", lw=0.5, ls=":", alpha=0.7)
        for i, last in enumerate(rows):
            if abs(x - last) > LABEL_SEP_NM:
                rows[i] = x
                break
        else:
            rows.append(x)
            i = len(rows) - 1
        ax.annotate(f"{m['name']} {m['sigma']:.1f}$\\sigma$", (x, -0.20 - 0.075 * i),
                    ha="center", va="top", fontsize=6, color="#7f8c8d")

    for l in cal["lines"]:
        x = l["wavelength_nm"]
        ax.axvline(x, color="#c0392b", lw=0.6, alpha=0.5)
        ax.annotate(f"{l['name']}\n{x:.1f} nm\n{l['sigma']:.0f}$\\sigma$",
                    (x, 1.02), ha="center", va="bottom",
                    fontsize=8, color="#c0392b")
    ax.set_ylim(-0.46, 1.38)
    ax.set_ylabel("relative intensity")
    ax.set_title(f"{window.upper()}   {span[0]:.2f}-{span[1]:.2f} s   "
                 f"{cal['nm_per_px']:.4f} nm/px   "
                 f"noise {cal['noise']:.0f}", fontsize=9, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
axes[-1].set_xlabel("wavelength (nm)")
axes[-1].invert_xaxis()
fig.suptitle("Flash spectrum — chromospheric emission at second and third contact",
             fontsize=11)
axes[0].legend(handles=[
    Line2D([], [], color="#c0392b", lw=0.9, label="detected and fitted"),
    Line2D([], [], color="#7f8c8d", lw=0.7, ls=":",
           label="in range, not detected"),
], loc="upper right", frameon=False, fontsize=7.5)
fig.tight_layout()
shared.save(fig, "lines.png")
