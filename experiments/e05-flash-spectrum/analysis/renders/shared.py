"""Loading and axes shared by the flash-spectrum figures."""
from pathlib import Path
import json
import sys
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common

FIGURES = common.OUT / "figures"
# Frames averaged to build the stacked spectrum that lines.py, flash.py and
# 04_calibrate.py all work from. Chosen by eye: the continuum has gone but the
# lines are still bright. It is a sampling choice, not a physical duration --
# the emission itself lasts far longer, as timemap.py shows.
STACK = {"c2": (215, 265), "c3": (40, 110)}


def load(window):
    prof = np.load(common.OUT / f"profiles-{window}.npy")
    meta = json.loads((common.OUT / f"profiles-{window}.json").read_text())
    cal = json.loads((common.MEASURE / "wavelength-fit.json").read_text())[window]
    nm = cal["nm_per_px"] * np.arange(prof.shape[1]) + cal["nm_at_px0"]
    t = meta["t_start"] + np.arange(prof.shape[0]) / meta["fps"]
    return prof, nm, t, cal


def saturated(window):
    meta = json.loads((common.OUT / f"profiles-{window}.json").read_text())
    return np.array(meta["saturated"], dtype=bool)


def line_flux(prof, pixel, half=4, gap=7, wing=6):
    """Flux in a line, above a baseline read from the sky either side of it.

    A global median is not usable as the baseline: while the photospheric
    continuum is present it is clipped at full scale, which lifts the median
    far above the true background and drives the subtracted flux negative.
    """
    c = int(round(pixel))
    core = prof[:, c - half: c + half + 1].sum(axis=1)
    left = prof[:, c - gap - wing: c - gap]
    right = prof[:, c + gap + 1: c + gap + 1 + wing]
    base = np.concatenate([left, right], axis=1).mean(axis=1)
    return core - base * (2 * half + 1)


def stacked(window):
    """Mean profile over the stack window, background removed."""
    prof, nm, t, cal = load(window)
    lo, hi = STACK[window]
    s = prof[lo:hi].mean(0)
    return s - np.median(s), nm, cal, (t[lo], t[hi - 1])


def save(fig, name):
    FIGURES.mkdir(parents=True, exist_ok=True)
    path = FIGURES / name
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=fig.get_facecolor())
    print(f"  -> {path.relative_to(common.EXPERIMENT)}")
    return path
