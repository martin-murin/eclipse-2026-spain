"""Intensity over time and wavelength through each contact.

The horizontal axis is wavelength, the vertical is time, so a spectral line is
a vertical stripe and the continuum is a broad horizontal band. Reading down
the C2 panel the continuum fades and the lines survive it; the C3 panel is the
same sequence reversed.

Nothing is clipped. The mapping from flux to colour is

    asinh(flux / sigma)

with sigma the robust noise, and it is monotone across the whole real line:
linear where the signal is comparable to the noise, compressive where the lines
outshine everything else, and defined for the negative values that background
subtraction legitimately produces. Every value is represented by a distinct
colour and nothing is rendered as empty for falling below a threshold.

ONE sigma and ONE colour range serve both panels, so a colour means the same
brightness in each. Scaling them separately -- sigma 94 against 127 -- made the
two panels look comparable while they were not, which is the one comparison
this figure most invites.

The flux itself has no physical unit: it is summed column values from an 8-bit
recording divided by the gain curve, with nothing calibrated anywhere. Relative
to the noise is the only honest scale available, so the colourbar is in
multiples of sigma and states what sigma is.

The earlier version of this figure subtracted a per-row median and clipped at
zero. With the continuum present that median sits inside the continuum itself,
so the weaker red and blue wings went negative and were painted black -- an
artefact of the normalisation that looked like an absence of signal.

    python3 analysis/renders/timemap.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import shared

data = {w: shared.load(w) for w in ["c2", "c3"]}

# One noise estimate over both windows, so the two panels share a scale.
allprof = np.concatenate([d[0].ravel() for d in data.values()])
sigma = float(np.median(np.abs(allprof - np.median(allprof))) * 1.4826)
maps = {w: np.arcsinh(d[0] / sigma) for w, d in data.items()}
vmin = min(m.min() for m in maps.values())
vmax = max(m.max() for m in maps.values())

fig, axes = plt.subplots(1, 2, figsize=(12.5, 6))
for ax, window in zip(axes, ["c2", "c3"]):
    prof, nm, t, cal = data[window]
    a = maps[window]

    im = ax.imshow(a, aspect="auto", cmap="inferno", origin="upper",
                   vmin=vmin, vmax=vmax,
                   extent=[nm[0], nm[-1], t[-1], t[0]])
    for l in cal["lines"]:
        ax.annotate(l["name"], (l["wavelength_nm"], t[0]), xytext=(0, 6),
                    textcoords="offset points", ha="center", fontsize=8,
                    color="#c0392b")
    ax.set_xlim(700, 450)
    ax.set_xlabel("wavelength (nm)")
    # pad leaves room for the line labels, which sit on the top edge
    ax.set_title(window.upper(), fontsize=10, loc="left", pad=20)

axes[0].set_ylabel("video time (s)")

cb = fig.colorbar(im, ax=axes, pad=0.02, fraction=0.035)
cb.set_label(f"asinh(flux / sigma),   sigma = {sigma:.0f}   (shared by both panels)",
             fontsize=8)
cb.ax.tick_params(labelsize=7)

fig.suptitle("Flash spectrum over time — continuum giving way to emission, and back",
             fontsize=11)
shared.save(fig, "timemap.png")
