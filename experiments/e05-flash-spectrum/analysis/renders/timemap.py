"""Intensity over time and wavelength through each contact.

The horizontal axis is wavelength, the vertical is time, so a spectral line is
a vertical stripe and the continuum is a broad horizontal band. Reading down
the C2 panel the continuum fades and the lines survive it; the C3 panel is the
same sequence reversed.

Nothing is clipped. The mapping from flux to colour is

    asinh(flux / sigma)

taken over the full range of the data, with sigma the robust noise of the
profile array. asinh is monotone across the whole real line: it is linear
where the signal is comparable to the noise, compressive where the lines
outshine everything else, and defined for the negative values that background
subtraction legitimately produces. Every value in the array is therefore
represented by a distinct colour, and no part of the spectrum is rendered as
empty because it fell below a threshold.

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

fig, axes = plt.subplots(1, 2, figsize=(12.5, 6))
for ax, window in zip(axes, ["c2", "c3"]):
    prof, nm, t, cal = shared.load(window)

    sigma = float(np.median(np.abs(prof - np.median(prof))) * 1.4826)
    a = np.arcsinh(prof / sigma)

    im = ax.imshow(a, aspect="auto", cmap="inferno", origin="upper",
                   vmin=a.min(), vmax=a.max(),
                   extent=[nm[0], nm[-1], t[-1], t[0]])
    for l in cal["lines"]:
        ax.annotate(l["name"], (l["wavelength_nm"], t[0]), xytext=(0, 6),
                    textcoords="offset points", ha="center", fontsize=8,
                    color="#c0392b")
    ax.set_xlim(700, 450)
    ax.set_xlabel("wavelength (nm)")
    # pad leaves room for the line labels, which sit on the top edge
    ax.set_title(window.upper(), fontsize=10, loc="left", pad=20)

    cb = fig.colorbar(im, ax=ax, pad=0.02, fraction=0.045)
    cb.set_label(f"asinh(flux / {sigma:.0f})", fontsize=8)
    cb.ax.tick_params(labelsize=7)

axes[0].set_ylabel("video time (s)")
fig.suptitle("Flash spectrum over time — continuum giving way to emission, and back",
             fontsize=11)
fig.tight_layout()
shared.save(fig, "timemap.png")
