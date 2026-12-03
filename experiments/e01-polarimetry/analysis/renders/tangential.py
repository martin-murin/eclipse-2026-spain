"""Tangential against radial polarisation, as a signed map.

Q_t = B_t - B_r is the polarised brightness with a sign: positive where the
light vibrates along the limb, negative where it vibrates outward, zero where
it is unpolarised -- or polarised at 45 degrees to the limb, or circularly,
which a linear polariser cannot tell apart. Being a difference rather than a
ratio, it goes to zero where the corona is faint instead of blowing up.

U_t is the same for the two directions at 45 degrees to the limb. Electron
scattering puts nothing there, so its map is the null: it should be white.

Top: each divided by its noise, so white is "nothing detected". Bottom: the
values themselves. Both on an asinh stretch, linear near zero and logarithmic
beyond, so the sign survives a range of 650 to 10 DN/s. Grey is no data.
Smoothed over SMOOTH bins; image orientation, as every e01 figure.

    python3 analysis/renders/tangential.py
"""
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import AsinhNorm
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common

warnings.filterwarnings("ignore", category=RuntimeWarning)
S = np.load(common.OUT / "stokes.npz")
EXTENT_R = 2.4
SMOOTH = 1.0                     # bins


def smooth(a, s):
    ok = np.isfinite(a)
    num = gaussian_filter(np.where(ok, a, 0), s)
    den = gaussian_filter(ok.astype(float), s)
    return np.where(ok, num / np.maximum(den, 1e-6), np.nan)


def main():
    rs = S["rs"]
    cy, cx = np.unravel_index(np.argmin(rs), rs.shape)
    half = int(EXTENT_R * float(S["sun_radius_px"]) / int(S["bin"]))
    sl = (slice(cy - half, cy + half), slice(cx - half, cx + half))
    shrink = 1.0 / (2.0 * np.sqrt(np.pi) * SMOOTH)          # noise after Gaussian smoothing
    sig = smooth(S["sigma_Qt"], SMOOTH) * shrink               # sigma_Ut is the same
    maps = {k: smooth(S[k], SMOOTH) for k in ("Qt", "Ut")}
    for m in list(maps.values()) + [sig]:
        m[rs > EXTENT_R] = np.nan

    cmap = plt.get_cmap("RdBu_r").copy()
    cmap.set_bad("#c8c8c8")
    fig, ax = plt.subplots(2, 2, figsize=(12.5, 11.5))
    ax[0, 0].set_title("Q_t, tangential minus radial", fontsize=10)
    ax[0, 1].set_title("U_t, at 45 degrees to the limb", fontsize=10)
    ax[0, 0].set_ylabel("signal-to-noise", fontsize=10)
    ax[1, 0].set_ylabel("brightness", fontsize=10)
    rows = [(lambda k: maps[k] / sig, AsinhNorm(linear_width=3, vmin=-300, vmax=300),
             [-300, -30, -3, 0, 3, 30, 300], "{} / sigma  (asinh, linear within 3)"),
            (lambda k: maps[k], AsinhNorm(linear_width=2, vmin=-700, vmax=700),
             [-500, -50, -5, 0, 5, 50, 500], "{}, DN/s per superpixel  (asinh, linear within 2)")]
    for i, (val, norm, ticks, label) in enumerate(rows):
        for j, k in enumerate(("Qt", "Ut")):
            a = ax[i, j]
            im = a.imshow(val(k)[sl], cmap=cmap, norm=norm)
            a.set_xticks([]); a.set_yticks([])
            cb = fig.colorbar(im, ax=a, fraction=0.046, pad=0.02)
            cb.set_ticks(ticks, labels=[str(v) for v in ticks])
            cb.set_label(label.format("Q_t" if k == "Qt" else "U_t"), fontsize=8)
            if k == "Qt":
                cb.ax.text(0.5, 1.01, "tangential", transform=cb.ax.transAxes, ha="center", va="bottom", fontsize=8)
                cb.ax.text(0.5, -0.01, "radial", transform=cb.ax.transAxes, ha="center", va="top", fontsize=8)

    fin = np.isfinite(maps["Qt"]) & np.isfinite(sig)
    snr_q, snr_u = (maps["Qt"] / sig)[fin], (maps["Ut"] / sig)[fin]
    print(f"  bins: {fin.sum()};  Q_t > 3 sigma: {np.mean(snr_q > 3):.3f}, Q_t < -3 sigma: {np.mean(snr_q < -3):.4f};  "
          f"|U_t| > 3 sigma: {np.mean(np.abs(snr_u) > 3):.3f}")
    fig.suptitle("e01 polarimetry: polarisation in the frame of the limb", fontsize=11, y=0.95)
    fig.savefig(common.OUT / "figures" / "tangential.png", dpi=130, bbox_inches="tight", facecolor="white")
    print("  -> out/figures/tangential.png")


if __name__ == "__main__":
    main()
