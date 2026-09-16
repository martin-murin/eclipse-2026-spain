"""Identify the emission lines and fit pixel position to wavelength.

Three lines stand clear of the noise in both windows. Their spacing is the
identification: whatever the zero point, the ratio of the two gaps is fixed by
the physics and matches hydrogen and helium and nothing else.

    gap(1-2) / gap(2-3) = 0.672 measured

Taking the outer two as H-alpha and H-beta and solving for the middle one
gives 587.6 nm, which is the helium D3 line to a few tenths of a nanometre.
D3 is the line that made helium's discovery a solar result before it was found
on Earth, and a flash spectrum is where it shows most clearly. The alternative
reading of that feature, sodium D at 589.0, is a photospheric absorption line
and sits 1.4 nm away -- further than the fit's own scatter.

The dispersion is treated as linear. With three lines there is no freedom to
test curvature; across 300 px of a first-order spectrum the departure is
expected to be small, and the residual reported below is consistent with it.

    python3 analysis/04_calibrate.py

Writes measurements/wavelength-fit.json.
"""
import json
import sys
import numpy as np
from scipy.ndimage import median_filter

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common

BASELINE = 81      # px, the running median subtracted as local background
BLEND_PX = 6       # a catalogue line this close to a fitted one is unresolvable

# The stack window: continuum gone, lines still bright. Mirrors renders/shared.py.
STACK = {"c2": (215, 265), "c3": (40, 110)}

LINES = [("H-alpha", 656.28), ("He D3", 587.56), ("H-beta", 486.13)]

# Lines worth reporting positions for, whether or not they were detected here.
CATALOGUE = [("Ca II K", 393.37), ("Ca II H", 396.85), ("H-delta", 410.17),
             ("H-gamma", 434.05), ("He I", 447.15), ("H-beta", 486.13),
             ("Mg b", 518.36), ("He D3", 587.56), ("Na D", 589.29),
             ("H-alpha", 656.28)]


def peaks(window):
    prof = np.load(common.OUT / f"profiles-{window}.npy")
    lo, hi = STACK[window]
    s = prof[lo:hi].mean(0)
    # Local baseline, not a single median over the whole profile. Once the crop
    # reaches into the far violet -- which is much darker than the middle --
    # a global median puts that whole end below zero and reports real features
    # there as negative significance.
    s = s - median_filter(s, BASELINE, mode="nearest")
    noise = float(np.std(np.concatenate([s[:30], s[-30:]])))

    found = []
    for i in range(3, len(s) - 3):
        if s[i] == max(s[i - 3: i + 4]) and s[i] > 5 * noise:
            a, b = max(0, i - 4), min(len(s), i + 5)
            seg = s[a:b].clip(0)
            found.append(((seg * np.arange(a, b)).sum() / seg.sum(),
                          float(s[i]), float(s[i] / noise)))
    # The three strongest carry the fit. Taking whatever clears five sigma made
    # the crop width part of the identification: widen it and one noise spike
    # in the far violet is enough to break the run.
    found.sort(key=lambda f: -f[1])
    found = sorted(found[:len(LINES)], key=lambda f: f[0])
    return found, noise, s


def marginal(s, noise, slope, zero):
    """Significance at the predicted place of every catalogue line not fitted.

    Reported rather than claimed. A line that does not clear five sigma is not
    a detection, but recording where it would have been and how far above the
    noise it actually sits is the difference between "absent" and "not looked
    at" -- and the first crop made several of these absent by construction.
    """
    out = []
    fitted = {n for n, _ in LINES}
    fitted_px = [(w - zero) / slope for n, w in LINES]
    for name, nm in CATALOGUE:
        if name in fitted:
            continue
        px = (nm - zero) / slope
        # A catalogue line sitting within a few pixels of a fitted one cannot be
        # separated from it. Sodium D is 1.7 nm from helium D3, three pixels at
        # this dispersion, so measuring at its position simply re-measures D3.
        near = min(abs(px - f) for f in fitted_px)
        if near < BLEND_PX:
            out.append({"name": name, "wavelength_nm": nm,
                        "pixel": round(float(px), 1), "in_crop": True,
                        "blended_with_fitted_line": True})
            continue
        i = int(round(px))
        if not (4 <= i < len(s) - 4):
            out.append({"name": name, "wavelength_nm": nm,
                        "pixel": round(float(px), 1), "in_crop": False})
            continue
        out.append({"name": name, "wavelength_nm": nm,
                    "pixel": round(float(px), 1), "in_crop": True,
                    "sigma": round(float(s[i - 3:i + 4].max() / noise), 1)})
    return out


def calibrate(window):
    found, noise, s = peaks(window)
    if len(found) != len(LINES):
        raise SystemExit(f"{window}: found {len(found)} lines, expected {len(LINES)}")

    px = np.array([f[0] for f in found])                  # ascending pixel
    lam = np.array([l[1] for l in LINES])                 # descending wavelength
    slope, zero = np.polyfit(px, lam, 1)
    resid = lam - (slope * px + zero)

    gaps = np.diff(px)
    return {
        "window": window,
        "nm_per_px": round(float(slope), 6),
        "nm_at_px0": round(float(zero), 4),
        "gap_ratio": round(float(gaps[0] / gaps[1]), 4),
        "noise": round(noise, 2),
        "lines": [
            {"name": n, "wavelength_nm": w, "pixel": round(float(p), 2),
             "residual_nm": round(float(r), 3),
             "height": round(h, 1), "sigma": round(s, 1)}
            for (n, w), p, r, (_, h, s) in zip(LINES, px, resid, found)
        ],
        "max_residual_nm": round(float(np.abs(resid).max()), 3),
        "marginal": marginal(s, noise, slope, zero),
    }


if __name__ == "__main__":
    out = {w: calibrate(w) for w in common.WINDOWS}
    path = common.MEASURE / "wavelength-fit.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    for w, c in out.items():
        print(f"  {w}  {c['nm_per_px']:.4f} nm/px   gap ratio {c['gap_ratio']:.3f}"
              f"   max residual {c['max_residual_nm']:.2f} nm")
        for l in c["lines"]:
            print(f"      {l['name']:8} {l['wavelength_nm']:7.2f} nm  "
                  f"px {l['pixel']:7.2f}  {l['sigma']:5.1f} sigma  "
                  f"resid {l['residual_nm']:+.2f} nm")
        for m in c["marginal"]:
            where = f"px {m['pixel']:7.1f}" if m["in_crop"] else "off the crop"
            sig = f"{m['sigma']:5.1f} sigma" if m.get("sigma") else ""
            print(f"      . {m['name']:8} {m['wavelength_nm']:7.2f} nm  {where}  {sig}")
    print(f"  -> {path.relative_to(common.EXPERIMENT)}")
