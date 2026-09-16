"""The flash spectrum as an image, with the wavelength scale beneath it.

Colour frames from the stack window are averaged and stretched. Each line
appears as a short arc rather than a point: the grating has no slit, so every
wavelength forms its own image of the source, and the source at this moment is
the thin crescent of chromosphere still uncovered by the Moon. The arcs are
pictures of that crescent.

    python3 analysis/renders/flash.py
"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image
import shared

fig, axes = plt.subplots(2, 1, figsize=(12, 5.2))
for ax, window in zip(axes, ["c2", "c3"]):
    _, nm, t, cal = shared.load(window)
    lo, hi = shared.STACK[window]
    src = shared.common.OUT / "cropped" / window
    stack = np.mean([np.asarray(Image.open(src / f"frame_{i:04d}.png"), float)
                     for i in range(lo, hi)], axis=0)

    stack -= np.percentile(stack, 40, axis=(0, 1))
    stack = np.clip(stack / np.percentile(stack, 99.9), 0, 1) ** 0.65

    ax.imshow(stack, aspect="auto", extent=[nm[0], nm[-1], 0, 1],
              interpolation="nearest")
    for l in cal["lines"]:
        ax.annotate(f"{l['name']}  {l['wavelength_nm']:.1f}",
                    (l["wavelength_nm"], 1.0), xytext=(0, 5),
                    textcoords="offset points", ha="center", fontsize=8,
                    color="#111111")
    ax.set_xlim(700, 450)
    ax.set_yticks([])
    ax.set_title(f"{window.upper()}   {t[lo]:.2f}-{t[hi - 1]:.2f} s",
                 fontsize=9, loc="left")
axes[-1].set_xlabel("wavelength (nm)")
fig.suptitle("Flash spectrum — each line is an image of the chromospheric crescent",
             fontsize=11)
fig.tight_layout()
shared.save(fig, "flash.png")
