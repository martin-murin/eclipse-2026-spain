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
import numpy as np
import shared

fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)
for ax, window in zip(axes, ["c2", "c3"]):
    s, nm, cal, span = shared.stacked(window)
    s = s / s.max()
    ax.plot(nm, s, lw=0.9, color="#1b1b1b")
    ax.fill_between(nm, 0, s, color="#1b1b1b", alpha=0.08)
    for l in cal["lines"]:
        x = l["wavelength_nm"]
        ax.axvline(x, color="#c0392b", lw=0.6, alpha=0.5)
        ax.annotate(f"{l['name']}\n{x:.1f} nm\n{l['sigma']:.0f}$\\sigma$",
                    (x, 1.02), ha="center", va="bottom",
                    fontsize=8, color="#c0392b")
    ax.set_ylim(-0.05, 1.38)
    ax.set_ylabel("relative intensity")
    ax.set_title(f"{window.upper()}   {span[0]:.2f}-{span[1]:.2f} s   "
                 f"{cal['nm_per_px']:.4f} nm/px   "
                 f"noise {cal['noise']:.0f}", fontsize=9, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
axes[-1].set_xlabel("wavelength (nm)")
axes[-1].invert_xaxis()
fig.suptitle("Flash spectrum — chromospheric emission at second and third contact",
             fontsize=11)
fig.tight_layout()
shared.save(fig, "lines.png")
