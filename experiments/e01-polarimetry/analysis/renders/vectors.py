"""Polarisation drawn over e07a's corona.

Each bar is the polarisation in one 89 arcsec cell: its direction is the
electric vector's, its length proportional to the degree. Bars are drawn where
the polarised brightness is at least SNR_MIN times its noise, so where they
stop, the measurement stops -- not the corona.

Geometry from measurements/e07a-match.json: centre and scale from the Moon in
each image, roll from matching the corona's brightness pattern. The e01 grid
is centred on the Sun and e07a's reference is the Moon, at most 10 arcsec apart
over the e07a run -- under a sixth of a bar's spacing.

Base image: export/corona-enhanced.png, dimmed by DIM so the bars read.

    python3 analysis/renders/vectors.py
"""
import json
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import LineCollection
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common

warnings.filterwarnings("ignore", category=RuntimeWarning)
Image.MAX_IMAGE_PIXELS = None
BASE = common.EXPERIMENT.parents[1] / "export" / "corona-enhanced.png"
STEP = 4                      # bins between bars: 4 x 22 arcsec
SMOOTH = 1.2                  # bins
SNR_MIN = 4.0
LEN_PER_P = 80.0              # e07a pixels per unit p: p = 0.5 is 0.9 of a bar spacing
HALF_R = 2.55                 # crop half-width, lunar radii
DIM = 0.9


def smooth(a, s):
    ok = np.isfinite(a)
    num = gaussian_filter(np.where(ok, a, 0), s)
    den = gaussian_filter(ok.astype(float), s)
    return np.where(ok, num / np.maximum(den, 1e-6), np.nan)


def main():
    M = json.loads((common.MEASURE / "e07a-match.json").read_text())
    S = np.load(common.OUT / "stokes.npz")
    rot = np.radians(M["rotation_deg"])
    cxe, cye = M["moon_centre_export_px"]
    Re = M["moon_r_export_px"]

    I, Q, U = (smooth(S[k], SMOOTH) for k in ("I", "Q", "U"))
    Qt = smooth(S["Qt"], SMOOTH)
    sig = smooth(S["sigma_Qt"], SMOOTH) / (2 * np.sqrt(np.pi) * SMOOTH)
    B, C, Rm = int(S["bin"]), S["centre"], float(S["moon_r"])
    ny, nx = I.shape
    jj, ii = np.meshgrid(np.arange(0, nx, STEP), np.arange(0, ny, STEP))
    dx, dy = (jj + 0.5) * B - C[0], (ii + 0.5) * B - C[1]           # superpixels from the Sun
    rho = np.hypot(dx, dy) / Rm                                      # lunar radii
    pa = np.arctan2(-dx, -dy) + rot                                  # e07a position angle
    x, y = cxe - rho * Re * np.sin(pa), cye - rho * Re * np.cos(pa)
    p = np.hypot(Q, U)[ii, jj] / I[ii, jj]
    chi = 0.5 * np.arctan2(U, Q)[ii, jj] + rot                       # electric vector, e07a PA
    keep = (Qt[ii, jj] / sig[ii, jj] > SNR_MIN) & np.isfinite(p) & (S["rs"][ii, jj] < 2.4)
    half = LEN_PER_P * p[keep] / 2
    ux, uy = -np.sin(chi[keep]), -np.cos(chi[keep])

    h = int(HALF_R * Re)
    x0, y0 = int(cxe) - h, int(cye) - h
    img = np.asarray(Image.open(BASE).convert("RGB").crop((x0, y0, x0 + 2 * h, y0 + 2 * h)), float) / 255 * DIM
    xs, ys = x[keep] - x0, y[keep] - y0
    segs = np.stack([np.c_[xs - ux * half, ys - uy * half], np.c_[xs + ux * half, ys + uy * half]], axis=1)

    fig = plt.figure(figsize=(10, 10), dpi=2 * h / 10)
    a = fig.add_axes([0, 0, 1, 1])
    a.imshow(img, interpolation="lanczos")
    a.add_collection(LineCollection(segs, colors="#000000", linewidths=2.6, alpha=0.55, capstyle="round"))
    a.add_collection(LineCollection(segs, colors="#ffc23d", linewidths=1.3, capstyle="round"))
    # scale bar and credit, bottom corners
    sx, sy = 0.05 * 2 * h, 0.95 * 2 * h
    a.plot([sx, sx + LEN_PER_P * 0.5], [sy, sy], color="#000000", lw=2.6, alpha=0.55, solid_capstyle="round")
    a.plot([sx, sx + LEN_PER_P * 0.5], [sy, sy], color="#ffc23d", lw=1.3, solid_capstyle="round")
    a.text(sx + LEN_PER_P * 0.5 + 12, sy, "p = 0.5", color="#ffc23d", fontsize=9, va="center")
    a.text(0.95 * 2 * h, sy, "polarisation: e01, Nikon D3200 + linear polariser\n"
           "corona: e07a, Sony A7R III      12 August 2026",
           color="#d8d8d8", fontsize=7.5, ha="right", va="center")
    a.set_xlim(0, 2 * h); a.set_ylim(2 * h, 0)
    a.axis("off")
    out = common.OUT / "figures" / "vectors.png"
    fig.savefig(out, dpi=2 * h / 10, facecolor="black")
    print(f"  {keep.sum()} bars; rotation {M['rotation_deg']} deg -> {out.relative_to(common.EXPERIMENT)}")


if __name__ == "__main__":
    main()
