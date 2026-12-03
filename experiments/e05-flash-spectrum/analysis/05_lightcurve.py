"""Chromospheric emission against height, from the line light curves.

The flash spectrum is a measurement in time that becomes one in height. After
second contact the Moon's leading limb covers the chromosphere from its base
upward; before third contact its trailing limb uncovers it from the top down.
At time t from contact the limb stands at height

    h = v_r * |t - C|

above the photosphere, where v_r is the radial rate the limb sweeps through the
solar atmosphere. Each line's flux against h is then a profile of where that
line is emitted.

For an emissivity falling exponentially with height, scale height H, the flux
stays a pure exponential in h. The crescent geometry only changes its amplitude:
the visible arc at height h grows as sqrt(h - h_limb), and integrating that
against exp(-h/H) returns exp(-h_limb/H) times a constant. Two consequences
follow, and they are what make the measurement robust:

  * H does not depend on the contact time. Shifting t by a constant rescales
    the amplitude and leaves H alone.
  * H does not depend on lunar limb roughness. The limb's mountains and
    valleys, about +/-1 arcsec or +/-735 km at the Sun, smear the height scale;
    but convolving an exponential with any kernel leaves its scale unchanged.
    The roughness only distorts the profile near the limb, which is why the
    fits start at 600 km.

    python3 analysis/05_lightcurve.py

Writes measurements/chromosphere.json and out/lightcurve-<window>.npz.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy.optimize import curve_fit

sys.path.insert(0, str(Path(__file__).parent))
import common

# 40 s around each contact: enough to reach the prominence floor on the
# chromospheric side. Deliberately separate from common.WINDOWS, whose frame
# indices the stacked spectrum depends on.
LONG = {"c2": (343.0, 40.0), "c3": (427.0, 40.0)}
SIDE = {"c2": +1, "c3": -1}          # chromospheric side: after C2, before C3
LINES = ("H-alpha", "H-beta", "He D3")

CONT_NM = (665.0, 690.0)             # continuum band used to time the contacts
FIT_KM = (600.0, 6000.0)             # height range the scale height is fitted over
FLOOR_KM = (8000.0, 11500.0)         # the prominence floor, well above the chromosphere
# Alternative windows. The spread of H across them is reported as the
# systematic range: the floor is not flat on every line (C2 hydrogen wanders by
# ~0.3 of its 600 km level), and limb relief bends the profile near its start.
FLOOR_ALT = ((6000.0, 8000.0), (6000.0, 11500.0), (9750.0, 11500.0))
FIT_ALT = ((600.0, 4000.0), (1000.0, 6000.0))

# as in 02_crop.py and 03_extract.py -- the band must be the same one the
# wavelength calibration was measured on
PAD_RED, PAD_BLUE, HALF_Y = 60, 200, 24
EDGE, CORE = 8, 10

SETTINGS = common.EXPERIMENT.parent / "e07a-corona-hdr" / "capture" / "settings.md"
SUN_RADIUS_1AU = 959.63              # arcsec
SUN_DISTANCE_AU = 1.0136             # on 12 August 2026
KM_PER_ARCSEC_1AU = 725.27


def limb_speed():
    """Radial rate the lunar limb sweeps through the solar atmosphere.

    From the site's own recorded circumstances rather than an ephemeris. The
    local magnitude is the fraction of the Sun's diameter covered,
    M = (R_sun + R_moon - d) / (2 R_sun), and totality lasts
    T = 2 sqrt(D^2 - d^2) / v with D = R_moon - R_sun. For any plausible lunar
    speed the two together force d ~ 0 -- the site is effectively central --
    and then the radial rate at contact is the full relative speed:

        v_r = 2 D / T = 4 (M - 1) R_sun / T

    Two further routes agree with the result: the Moon's orbital speed at the
    distance its size implies, projected with the parallax of the site's own
    rotation at sunset, gives ~0.59 arcsec/s; and the width of the e07e crescent
    26 s before C2 bounds it at <= 0.63 arcsec/s.

    Not the mean lunar rate. At a total eclipse the Moon is closer than average
    -- here 3.2 per cent larger than the Sun -- and so faster across the sky.
    """
    text = SETTINGS.read_text()
    mag = float(re.search(r"magnitude\s+([\d.]+)", text).group(1))
    m, s = re.search(r"--\s*(\d+)m\s*(\d+)s", text).groups()
    T = int(m) * 60 + int(s)
    r_sun = SUN_RADIUS_1AU / SUN_DISTANCE_AU
    arcsec_s = 4 * (mag - 1) * r_sun / T
    km_per_arcsec = KM_PER_ARCSEC_1AU * SUN_DISTANCE_AU
    return {"magnitude": mag, "totality_s": T, "sun_radius_arcsec": round(r_sun, 2),
            "size_ratio": round(2 * mag - 1, 4),
            "arcsec_per_s": round(arcsec_s, 4), "km_per_arcsec": round(km_per_arcsec, 1),
            "km_per_s": round(arcsec_s * km_per_arcsec, 1)}


def band(window, t0, dur):
    """The deskewed spectrum band over a long window, bit-identical to 02_crop.

    Only a sub-box around the spectrum is decoded, which keeps 2000 frames in
    memory; rotation about the same point then reproduces 02_crop exactly.
    """
    g = json.loads((common.MEASURE / "spectrum-geometry.json").read_text())[window]
    cx, cy = (g["x0"] + g["x1"]) / 2.0, (g["y_at_x0"] + g["y_at_x1"]) / 2.0
    box = (g["x0"] - PAD_RED, int(cy - HALF_Y), g["x1"] + PAD_BLUE, int(cy + HALF_Y))
    xa, ya = box[0] - 40, int(cy) - 90
    w, h = box[2] + 40 - xa, 180
    raw = subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-ss", f"{t0}",
                          "-i", str(common.VIDEO), "-t", f"{dur}",
                          "-vf", f"crop={w}:{h}:{xa}:{ya},format=gray",
                          "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8)
    fr = fr[: (len(fr) // (w * h)) * w * h].reshape(-1, h, w)
    sub = (box[0] - xa, box[1] - ya, box[2] - xa, box[3] - ya)
    out = np.empty((len(fr), box[3] - box[1], box[2] - box[0]), np.float32)
    for i, f in enumerate(fr):
        im = Image.fromarray(f.astype(np.float32)).rotate(
            g["tilt_deg"], Image.BICUBIC, center=(cx - xa, cy - ya))
        out[i] = np.asarray(im.crop(sub), np.float32)
    return out


def profiles(b):
    n, h, w = b.shape
    sky = np.median(np.concatenate([b[:, :EDGE], b[:, h - EDGE:]], axis=1), axis=1)
    mid = h // 2
    return (b[:, mid - CORE:mid + CORE + 1] - sky[:, None, :]).sum(axis=1)


def column(cal, nm):
    return (nm - cal["nm_at_px0"]) / cal["nm_per_px"]


def line_flux(prof, px, half=4, gap=7, wing=6):
    c = int(round(px))
    core = prof[:, c - half:c + half + 1].sum(axis=1)
    base = np.concatenate([prof[:, c - gap - wing:c - gap],
                           prof[:, c + gap + 1:c + gap + 1 + wing]], axis=1).mean(axis=1)
    return core - base * (2 * half + 1)


def contact(t, cont, side, clipped):
    """Time the photosphere vanishes (C2) or returns (C3), from the continuum.

    A thin crescent's width grows linearly away from contact and its angular
    extent as the square root, so its area -- and the continuum -- goes as
    |t - C|^1.5. The exponent is fitted rather than imposed and comes back near
    1.5, which is the check that the geometry is the right one.

    The old contact times, 353 and 457 s, were read off the saturated continuum's
    peak, which starts falling while the crescent is still substantial. They put
    totality at 104 s against 102 predicted; these put it at 101.
    """
    guess = t[np.argmin(np.abs(np.convolve(cont, np.ones(25) / 25, "same")
                                - 0.05 * np.percentile(cont, 99)))]
    m = (np.abs(t - guess) < 6) & ~clipped
    x, y = t[m], cont[m]
    f = lambda t_, a, C, n, b: a * np.clip(side * (C - t_), 0, None) ** n + b
    p, cov = curve_fit(f, x, y, p0=(y.max() / 4, guess, 1.5, 0), maxfev=40000)
    return {"video_s": round(float(p[1]), 2), "err_s": round(float(np.sqrt(cov[1, 1])), 2),
            "exponent": round(float(p[2]), 2), "amplitude": float(p[0]), "background": float(p[3])}


def scale_height(h, y, nboot=400, block=24, seed=7, fit_km=FIT_KM, floor_km=FLOOR_KM):
    """Exponential scale height, floor pinned from far above the chromosphere.

    The floor -- prominences, which persist through totality -- is fixed from
    8000-11500 km rather than fitted. Fitting it jointly lets it trade off
    against H, and the uncertainty balloons for no gain in accuracy.

    The bootstrap resamples GOP-length blocks (24 frames), because the codec
    correlates frames within a group of pictures and treating them as
    independent would understate the error.
    """
    o = np.argsort(h)
    h, y = h[o], y[o]
    floor = float(np.median(y[(h >= floor_km[0]) & (h <= floor_km[1])]))
    m = (h >= fit_km[0]) & (h <= fit_km[1])
    x, v = h[m], y[m] - floor
    f = lambda x_, A, H: A * np.exp(-x_ / H)
    bounds = ([0, 50], [np.inf, 20000])
    p = curve_fit(f, x, v, p0=(max(v[:30].mean(), 1.0), 1200), bounds=bounds)[0]
    if not nboot:
        return float(p[1])
    rng = np.random.default_rng(seed)
    res = v - f(x, *p)
    nb = len(x) // block
    hs = []
    for _ in range(nboot):
        r = np.concatenate([res[i * block:(i + 1) * block] for i in rng.integers(0, nb, nb)])
        try:
            hs.append(curve_fit(f, x[:len(r)], f(x[:len(r)], *p) + r, p0=p, bounds=bounds)[0][1])
        except RuntimeError:
            pass
    return {"H_km": round(float(p[1]), 0), "H_err_km": round(float(np.std(hs)), 0),
            "amplitude": round(float(p[0]), 1), "floor": round(floor, 1)}


def main():
    v = limb_speed()
    cal = json.loads((common.MEASURE / "wavelength-fit.json").read_text())
    out = {"limb_speed": v, "fit_km": list(FIT_KM), "floor_km": list(FLOOR_KM),
           "floor_alt_km": [list(x) for x in FLOOR_ALT], "fit_alt_km": [list(x) for x in FIT_ALT],
           "continuum_nm": list(CONT_NM), "contacts": {}, "lines": {}}
    print(f"  limb speed {v['arcsec_per_s']} arcsec/s = {v['km_per_s']} km/s "
          f"(magnitude {v['magnitude']}, totality {v['totality_s']} s, size ratio {v['size_ratio']})")

    for w, (t0, dur) in LONG.items():
        b = band(w, t0, dur)
        prof = profiles(b)
        t = t0 + np.arange(len(prof)) / common.FPS
        a, z = sorted(int(round(column(cal[w], nm))) for nm in CONT_NM[::-1])
        a = max(a, 2)
        clipped_cont = (b[:, :, a:z] >= 254).any(axis=(1, 2))
        cont = prof[:, a:z].mean(axis=1)
        ct = contact(t, cont, SIDE[w], clipped_cont)
        C = ct["video_s"]
        out["contacts"][w] = ct
        print(f"  {w}: contact {C:.2f} +/- {ct['err_s']:.2f} s (continuum exponent {ct['exponent']:.2f})")

        h = v["km_per_s"] * SIDE[w] * (t - C)
        fluxes = {}
        for name in LINES:
            px = next(l["pixel"] for l in cal[w]["lines"] if l["name"] == name)
            f = line_flux(prof, px)
            fluxes[name] = f
            r = scale_height(h, f)
            alt = [scale_height(h, f, nboot=0, floor_km=fl) for fl in FLOOR_ALT]
            alt += [scale_height(h, f, nboot=0, fit_km=fr) for fr in FIT_ALT]
            r["H_range_km"] = [round(min(alt + [r["H_km"]])), round(max(alt + [r["H_km"]]))]
            out["lines"].setdefault(name, {})[w] = r
            print(f"      {name:8} H = {r['H_km']:5.0f} +/- {r['H_err_km']:4.0f} km"
                  f"   (windows: {r['H_range_km'][0]}-{r['H_range_km'][1]} km)")
        common.OUT.mkdir(parents=True, exist_ok=True)
        np.savez(common.OUT / f"lightcurve-{w}.npz", t=t, h=h, continuum=cont, contact=C,
                 continuum_clipped=clipped_cont,
                 **{k.replace(" ", "_").replace("-", "_"): v_ for k, v_ in fluxes.items()})

    c2, c3 = out["contacts"]["c2"]["video_s"], out["contacts"]["c3"]["video_s"]
    out["totality_measured_s"] = round(c3 - c2, 2)
    path = common.MEASURE / "chromosphere.json"
    path.write_text(json.dumps(out, indent=1) + "\n")
    print(f"  totality from the continuum: {c3 - c2:.2f} s (predicted {v['totality_s']} s)")
    print(f"  -> {path.relative_to(common.EXPERIMENT)}")


if __name__ == "__main__":
    main()
