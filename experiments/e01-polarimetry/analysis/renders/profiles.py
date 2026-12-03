"""Polarisation and brightness against distance from the Sun.

Left: p = Q_t / I per ring, for the whole corona with its statistical error
and per 45-degree sector, with the two null tests -- U_t / I and the four-angle
combination over I -- which should sit at zero. Right: I and pB = Q_t per
ring, and the level of the light on the Moon's disc.

From measurements/polarisation.json. Stokes parameters from the four polariser
angles, 1/30 + 1/60 + 1/125 s combined. Position angles are image angles,
counterclockwise from up.

    python3 analysis/renders/profiles.py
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

P = json.loads((common.MEASURE / "polarisation.json").read_text())


def main():
    fig, ax = plt.subplots(1, 2, figsize=(15, 5.2), gridspec_kw={"width_ratios": [2, 1]})

    a = ax[0]
    cmap = plt.get_cmap("twilight")
    for i, (sec, prof) in enumerate(P["sectors"].items()):
        r = [np.mean(x["r"]) for x in prof]
        a.plot(r, [x["p"] for x in prof], lw=1, color=cmap(i / 8), label=f"PA {sec}")
    prof = P["profile"]
    r = np.array([np.mean(x["r"]) for x in prof])
    a.errorbar(r, [x["p"] for x in prof], yerr=[x["p_err"] for x in prof], fmt="o-", color="#1b1b1b",
               ms=3.5, lw=1.6, capsize=0, label="whole corona")
    a.plot(r, [x["u"] for x in prof], "s--", color="#c0392b", ms=3, lw=1, label="U_t / I")
    a.plot(r, [x["null4"] for x in prof], "^--", color="#2874a6", ms=3, lw=1, label="four-angle null / I")
    a.axhline(0, color="#999", lw=0.6)
    a.set_xlabel("distance from the Sun's centre (solar radii)", fontsize=8)
    a.set_ylabel("p = Q_t / I", fontsize=8)
    a.set_ylim(-0.1, 0.65)
    a.set_title("degree of polarisation", fontsize=9)
    a.legend(frameon=False, fontsize=7, ncol=4, loc="upper right")
    a.spines[["top", "right"]].set_visible(False)

    a = ax[1]
    a.loglog(r, [x["I"] for x in prof], "o-", ms=3, color="#1b1b1b", label="I")
    a.loglog(r, [x["pB"] for x in prof], "o-", ms=3, color="#d4a017", label="pB = Q_t")
    a.axhline(P["moon_disc_dn_s"]["I"], color="#2874a6", lw=0.8, ls=":", label="Moon's disc, I")
    a.set_xticks([1.1, 1.2, 1.5, 2.0, 2.4])
    a.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%.1f"))
    a.xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    a.set_xlabel("distance from the Sun's centre (solar radii)", fontsize=8)
    a.set_ylabel("DN/s per superpixel (R+G+B)", fontsize=8)
    a.set_title("total and polarised brightness", fontsize=9)
    a.legend(frameon=False, fontsize=7)
    a.spines[["top", "right"]].set_visible(False)

    fig.suptitle("e01 polarimetry: profiles", fontsize=11)
    fig.tight_layout()
    (common.OUT / "figures").mkdir(parents=True, exist_ok=True)
    fig.savefig(common.OUT / "figures" / "profiles.png", dpi=130, bbox_inches="tight", facecolor="white")
    print("  -> out/figures/profiles.png")


if __name__ == "__main__":
    main()
