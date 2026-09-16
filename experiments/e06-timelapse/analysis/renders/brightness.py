"""The two photometric curves, against time.

Top: flux from the solar disc, measurable only while the filter was on.
Bottom: sky brightness, measurable only while it was off. The two therefore
cover complementary parts of the sequence and the gaps are real, not missing
data.

    python3 analysis/renders/brightness.py
"""
import json
import sys
import datetime
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, MultipleLocator
import numpy as np

# Below this the sky patch is indistinguishable from the black level, which is
# what a solar filter produces. Such frames carry no sky measurement at all and
# must not be drawn as though they were very dark sky.
MIN_SKY_ADU = 20.0

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common

d = json.loads((common.MEASURE / "sky-brightness.json").read_text())
frames = d["frames"]
ref = common.true_time(common.rows()[0])


def clock(fr):
    h, m, s = (int(v) for v in fr["time"].split(":"))
    return h + m / 60 + s / 3600


def marks(ax):
    for t, label in ((common.C2, "C2"), (common.C3, "C3"), (common.SUNSET, "sunset")):
        h = t.hour + t.minute / 60 + t.second / 3600
        ax.axvline(h, color="#c0392b", lw=0.7, ls="--", alpha=0.7)
        ax.annotate(label, (h, 1.01), xycoords=("data", "axes fraction"),
                    ha="center", fontsize=7, color="#c0392b")


fig, axes = plt.subplots(2, 1, figsize=(11, 7), sharex=True)

sol = [f for f in frames if f.get("solar_flux")]
axes[0].plot([clock(f) for f in sol], [f["solar_flux"] for f in sol],
             "o-", ms=4, lw=1.1, color="#b8860b")
axes[0].set_yscale("log")
axes[0].set_ylabel("solar disc flux (relative)")
axes[0].set_title("Sun, through the filter — flux falls as the Moon covers the disc",
                  fontsize=9, loc="left")

sky = [f for f in frames
       if f.get("relative_luminance") and f["sky_adu"] >= MIN_SKY_ADU]
axes[1].plot([clock(f) for f in sky], [f["relative_luminance"] for f in sky],
             "o", ms=5, color="#2874a6")
# Join only points that are genuinely consecutive in the measurable set; the
# filter leaves real gaps and a continuous line across them would invent data.
run = []
for f in sky:
    if run and clock(f) - clock(run[-1]) > 0.05:
        axes[1].plot([clock(x) for x in run],
                     [x["relative_luminance"] for x in run], "-", lw=1.1, color="#2874a6")
        run = []
    run.append(f)
if run:
    axes[1].plot([clock(x) for x in run],
                 [x["relative_luminance"] for x in run], "-", lw=1.1, color="#2874a6")
axes[1].set_yscale("log")
axes[1].set_ylabel("sky brightness (relative)")
axes[1].set_xlabel("local time")
axes[1].xaxis.set_major_locator(MultipleLocator(1 / 6))        # every 10 minutes
# Round to whole minutes first: taking the hour and the minute separately lets
# a tick at 19.99999 print as 19:60.
axes[1].xaxis.set_major_formatter(FuncFormatter(
    lambda h, _: "{:02d}:{:02d}".format(*divmod(int(round(h * 60)), 60))))
n_groups = 1 + sum(1 for i in range(1, len(sky))
                   if clock(sky[i]) - clock(sky[i - 1]) > 0.05)
axes[1].set_title(f"Sky, with the filter off — measurable in {n_groups} intervals",
                  fontsize=9, loc="left")

for ax in axes:
    marks(ax)
    ax.spines[["top", "right"]].set_visible(False)
    ax.grid(axis="y", alpha=0.15)

clipped = [f for f in frames if f.get("sky_clipped")]
if clipped:
    axes[1].annotate(f"{len(clipped)} frames dropped: sky patch clipped",
                     (0.99, 0.06), xycoords="axes fraction", ha="right",
                     fontsize=7, color="#666666")

fig.suptitle("e06 — photometry through the eclipse, 12 August 2026", fontsize=11)
fig.tight_layout()
out = common.OUT / "figures"
out.mkdir(parents=True, exist_ok=True)
fig.savefig(out / "brightness.png", dpi=150, bbox_inches="tight")
print(f"  -> {(out / 'brightness.png').relative_to(common.EXPERIMENT)}")
print(f"  solar points {len(sol)}, sky points {len(sky)}, clipped {len(clipped)}")
print(f"  sky measurable: {sky[0]['time']} .. {sky[-1]['time']}, "
      f"in {sum(1 for i in range(1, len(sky)) if clock(sky[i]) - clock(sky[i-1]) > 0.05) + 1} intervals")
