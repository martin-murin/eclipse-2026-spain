"""Polarised brightness, electron density and scale-height temperature against radius.

Left: pB per ring, with the van de Hulst forward model of the fitted density.
Middle: the density, relative to the whole corona at 1.1 solar radii; one scale
for all, so sectors compare. Right: the scale-height temperature, with the
spread over the three power-law bases.

The whole-ring profile is the measurement. Sectors are drawn thin: the
redistributed light seen on the Moon's disc shifts single sectors but cancels
around the ring (05_density.py).

    python3 analysis/renders/density.py
"""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common

D = json.loads((common.MEASURE / "density.json").read_text())


def logx(a):
    a.set_xscale("log")
    a.set_xticks([1.1, 1.2, 1.5, 2.0, 2.4])
    a.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.1f"))
    a.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    a.set_xlabel("distance from the Sun's centre (solar radii)", fontsize=8)
    a.spines[["top", "right"]].set_visible(False)


def main():
    fig, ax = plt.subplots(1, 3, figsize=(15, 4.8))
    cmap = plt.get_cmap("twilight")
    sectors = [k for k in D["profiles"] if k.startswith("PA")]
    for i, name in enumerate(sectors):
        p = D["profiles"][name]
        col = cmap(i / len(sectors))
        ax[0].plot(p["rho"], p["pB"], ".", ms=3, color=col)
        ax[0].plot(p["rho"], p["model"], "-", lw=0.8, color=col)
        ax[1].plot(p["r"], p["n_rel"], "-", lw=1, color=col, label=name)
        ax[2].plot(p["r"], p["T_MK"], "-", lw=1, color=col, label=name)
    w = D["profiles"]["whole corona"]
    ax[0].errorbar(w["rho"], w["pB"], yerr=w["pB_err"], fmt="o", ms=4, color="#1b1b1b", capsize=0,
                   label="whole corona")
    ax[0].plot(w["rho"], w["model"], "-", lw=1.6, color="#1b1b1b", label="model from fitted n(r)")
    ax[1].plot(w["r"], w["n_rel"], "o-", ms=4, lw=2, color="#1b1b1b", label="whole corona")
    ax[2].fill_between(w["r"], *w["T_MK_range"], color="#1b1b1b", alpha=0.15, lw=0)
    ax[2].plot(w["r"], w["T_MK"], "o-", ms=4, lw=2, color="#1b1b1b", label="whole corona")

    ax[0].set_yscale("log"); logx(ax[0])
    ax[0].set_ylabel("pB = Q_t (DN/s per superpixel)", fontsize=8)
    ax[0].set_title("polarised brightness and model", fontsize=9)
    ax[0].legend(frameon=False, fontsize=7)
    ax[1].set_yscale("log"); logx(ax[1])
    ax[1].set_ylabel("electron density, relative (whole corona at 1.1 = 1)", fontsize=8)
    ax[1].set_title("electron density, relative", fontsize=9)
    ax[1].legend(frameon=False, fontsize=6.5, ncol=2)
    logx(ax[2])
    ax[2].set_ylim(0.6, 2.4)
    ax[2].set_ylabel(f"scale-height temperature (MK, mu = {D['mu']})", fontsize=8)
    ax[2].set_title("hydrostatic scale-height temperature", fontsize=9)

    fig.suptitle("e01 polarimetry: K-corona density and temperature", fontsize=11)
    fig.tight_layout()
    fig.savefig(common.OUT / "figures" / "density.png", dpi=130, bbox_inches="tight", facecolor="white")
    print("  -> out/figures/density.png")


if __name__ == "__main__":
    main()
