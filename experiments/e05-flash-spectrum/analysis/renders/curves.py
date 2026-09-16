"""How each line brightens and fades through the contact.

Flux is summed in a narrow band around each line and plotted against time.
Intensities are gain-corrected and so are comparable within a panel; they are
not comparable between the two panels, and not comparable to anything outside
this recording.

    python3 analysis/renders/curves.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shared

HALF = 4        # pixels either side of a line centre
SMOOTH = 15     # frames averaged, 0.3 s at 50 fps -- single frames are
                # noise-dominated; the legend states the duration
SAT_PAD = 1.0   # seconds of the saturated run left visible, for context only


def smooth(y, k=SMOOTH):
    """Moving average that ignores the dropped (NaN) frames."""
    v = np.nan_to_num(y)
    ok = (~np.isnan(y)).astype(float)
    ker = np.ones(k) / k
    num = np.convolve(v, ker, mode="same")
    den = np.convolve(ok, ker, mode="same")
    out = np.where(den > 0.5, num / np.maximum(den, 1e-9), np.nan)
    return out
COLOUR = {"H-alpha": "#c0392b", "He D3": "#d4a017", "H-beta": "#2874a6"}

fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
for ax, window in zip(axes, ["c2", "c3"]):
    prof, nm, t, cal = shared.load(window)
    sat = shared.saturated(window)
    for l in cal["lines"]:
        f = shared.line_flux(prof, l["pixel"], half=HALF)
        f[sat] = np.nan                    # clipped frames carry no intensity
        s = smooth(f)
        norm = np.nanmax(s)
        ax.plot(t, f / norm, lw=0.5, color=COLOUR[l["name"]], alpha=0.22)
        ax.plot(t, s / norm, lw=1.6, color=COLOUR[l["name"]],
                label=f"{l['name']} ({SMOOTH / shared.common.FPS:.1f} s mean)")
    if sat.any():
        ax.axvspan(t[sat].min(), t[sat].max(), color="#c0392b", alpha=0.07,
                   lw=0, label="saturated (dropped)")
        # Show that the run exists and where it ends, without spending half the
        # panel on a band that carries no data.
        ok = t[~sat]
        ax.set_xlim(max(t[0], ok.min() - SAT_PAD), min(t[-1], ok.max() + SAT_PAD))
    lo, hi = shared.STACK[window]
    ax.axvspan(t[lo], t[hi - 1], color="#000000", alpha=0.06, lw=0,
               label="stack window")
    ax.set_xlabel("video time (s)")
    ax.axhline(0, color="#999", lw=0.5)
    ax.set_title(window.upper(), fontsize=10, loc="left")
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("relative flux")
axes[0].legend(frameon=False, fontsize=8, loc="upper left")
fig.suptitle("Line light curves through second and third contact", fontsize=11)
fig.tight_layout()
shared.save(fig, "curves.png")
