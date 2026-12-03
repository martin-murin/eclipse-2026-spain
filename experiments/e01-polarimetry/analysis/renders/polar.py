"""The corona unwrapped: position angle across, distance from the Sun up.

Streamers become vertical bands, so a quantity that follows them shows as a
band in the same place. Rows, all on the same axes:

  e07a          the deep image's structure, rotated onto e01's angles
  I             e01 total brightness, relative to its median at each radius
  pB            e01 polarised brightness, the same
  p = Q_t / I   e01 degree of polarisation, where its error is below P_ERR_MAX

The first three are log10 of value over ring median; e07a is rotated onto
e01's position angles. The dashed lines mark
where the light on the Moon's disc, polarised at a fixed angle, adds to
tangential polarisation (+) and subtracts from it (-); between them its effect
passes through zero. Position angle is e01's image angle, counterclockwise
from up.

    python3 analysis/renders/polar.py
"""
import json
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter, map_coordinates

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common

warnings.filterwarnings("ignore", category=RuntimeWarning)
Image.MAX_IMAGE_PIXELS = None
S = np.load(common.OUT / "stokes.npz")
P = json.loads((common.MEASURE / "polarisation.json").read_text())
M = json.loads((common.MEASURE / "e07a-match.json").read_text())
EXPORT = common.EXPERIMENT.parents[1] / "export" / "corona-plain.jpg"
R = np.linspace(1.04, 2.4, 140)               # solar radii
PA = np.arange(0, 360, 0.5)
P_ERR_MAX = 0.1
DOWN = 4


def smooth(a, s):
    ok = np.isfinite(a)
    num = gaussian_filter(np.where(ok, a, 0), s)
    den = gaussian_filter(ok.astype(float), s)
    return np.where(ok, num / np.maximum(den, 1e-6), np.nan)


def sample(a, cx, cy, r_px, pa_deg):
    """a on the (R, PA) grid, around (cx, cy), r_px pixels per solar radius."""
    Pp, RR = np.meshgrid(np.radians(pa_deg), R)
    y, x = cy - RR * r_px * np.cos(Pp), cx - RR * r_px * np.sin(Pp)
    ok = map_coordinates(np.isfinite(a).astype(float), [y, x], order=0, cval=0) > 0
    v = map_coordinates(np.nan_to_num(a), [y, x], order=1, cval=np.nan)
    return np.where(ok, v, np.nan)


def relative(v):
    v = np.log10(np.clip(v, 1e-6, None))
    return v - np.nanmedian(v, axis=1, keepdims=True)


def main():
    B, C = int(S["bin"]), S["centre"]
    cx, cy = C[0] / B - 0.5, C[1] / B - 0.5                       # Sun centre, bin index units
    r_bins = float(S["sun_radius_px"]) / B
    I, Qt, sQt = smooth(S["I"], 1.0), smooth(S["Qt"], 1.0), smooth(S["sigma_Qt"], 1.0) / (2 * np.sqrt(np.pi))
    rows = {"I": relative(sample(I, cx, cy, r_bins, PA)), "pB": relative(sample(Qt, cx, cy, r_bins, PA))}
    p = sample(Qt / I, cx, cy, r_bins, PA)
    perr = sample(sQt / I, cx, cy, r_bins, PA)
    p[perr > P_ERR_MAX] = np.nan

    im = Image.open(EXPORT).convert("L")
    W, H = im.size
    L = (np.asarray(im.resize((W // DOWN, H // DOWN), Image.LANCZOS), float) / 255) ** 2.2
    ex, ey = (v / DOWN for v in M["moon_centre_export_px"])
    r_e = M["moon_r_export_px"] / DOWN * common.SUN_RADIUS_ARCSEC / common.MOON_RADIUS_ARCSEC
    e = relative(sample(L, ex, ey, r_e, (PA + M["rotation_deg"]) % 360))
    e[R[:, None].repeat(len(PA), 1) * common.SUN_RADIUS_ARCSEC / common.MOON_RADIUS_ARCSEC < 1.03] = np.nan

    disc = P["moon_disc_dn_s"]
    chi = np.degrees(0.5 * np.arctan2(disc["U"], disc["Q"])) % 180            # 157: the disc light's angle
    plus, minus = [(chi - 90) % 180, (chi - 90) % 180 + 180], [chi % 180, chi % 180 + 180]

    fig, ax = plt.subplots(4, 1, figsize=(13, 13), sharex=True)
    ext = [PA[0], PA[-1] + 0.5, R[0], R[-1]]
    rel = "log10 ({} / median\nat the same radius)"
    panels = [(e, "e07a total brightness", rel.format("I"), "RdBu_r", (-0.4, 0.4)),
              (rows["I"], "e01 total brightness", rel.format("I"), "RdBu_r", (-0.5, 0.5)),
              (rows["pB"], "e01 polarised brightness", rel.format("pB"), "RdBu_r", (-0.5, 0.5)),
              (p, "e01 degree of polarisation", f"p = Q_t / I\ngrey: error > {P_ERR_MAX}", "viridis", (0.0, 0.6))]
    for a, (v, t, cl, cm, lim) in zip(ax, panels):
        cmap = plt.get_cmap(cm).copy()
        cmap.set_bad("#c8c8c8")
        h = a.imshow(v, origin="lower", aspect="auto", extent=ext, cmap=cmap, vmin=lim[0], vmax=lim[1])
        fig.colorbar(h, ax=a, fraction=0.02, pad=0.01).set_label(cl, fontsize=8)
        a.set_title(t, fontsize=9, loc="left")
        a.set_ylabel("solar radii", fontsize=8)
        for x in plus + minus:
            a.axvline(x, color="#1b1b1b", lw=0.7, ls="--", alpha=0.6)
    top = ax[0].secondary_xaxis("top")
    top.set_xticks(plus + minus, labels=["+"] * len(plus) + ["\u2212"] * len(minus))
    top.tick_params(length=0, labelsize=11)
    ax[0].set_title(ax[0].get_title(loc="left"), fontsize=9, loc="left", pad=16)
    ax[-1].set_xlabel("position angle (deg; e01 image, counterclockwise from up)", fontsize=8)
    ax[-1].set_xticks(range(0, 361, 45))
    key = Line2D([], [], color="#1b1b1b", lw=0.7, ls="--", alpha=0.6)
    ax[-1].legend([key], ["light on the Moon's disc: + raises, \u2212 lowers Q_t"], loc="upper right",
                  fontsize=7.5, framealpha=0.85)
    fig.suptitle("e01 polarimetry: the corona unwrapped", fontsize=11, y=0.995)
    fig.tight_layout()
    fig.savefig(common.OUT / "figures" / "polar.png", dpi=120, bbox_inches="tight", facecolor="white")
    print("  -> out/figures/polar.png")


if __name__ == "__main__":
    main()
