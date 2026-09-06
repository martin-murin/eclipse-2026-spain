#!/usr/bin/env python3
"""How the corona falls off with distance, measured from the merged HDR.

    python3 analysis/renders/profile.py
    python3 analysis/renders/profile.py --src merged/all_masked.fit --rmax 4.5

Writes out/figures/radial-profile.png.

WHY THE MERGE AND NOT AN ENHANCEMENT

  This reads a MERGED file, which is photometrically linear, and refuses an
  ENHANCED one. Pellett and Larson-Sekanina both apply a gain that varies with
  radius -- that is their entire purpose -- so a profile measured from them
  would describe the filter, not the corona.

WHAT THE SPREAD MEANS

  At each radius the corona is sampled all the way round. The band is the 10th
  to 90th percentile over azimuth, and its width is the asymmetry: streamers
  where it is bright, coronal holes where it is not. The two extra curves
  follow the brightest and faintest position angles found in the mid-corona,
  which is the largest real contrast the data holds.

  Position angles are image angles, counterclockwise from up. Nothing here
  calibrates camera rotation against the sky, so these are not solar
  north/east and no claim is made about polar versus equatorial structure.

WHERE IT STOPS BEING CORONA

  The curve flattens at large radius. That is not the corona levelling off, it
  is residual sky and scattered light becoming the dominant signal -- a floor
  the corona sinks into rather than a structure of its own. The figure marks
  where the log-log slope goes shallower than -1, and beyond that mark the
  profile describes the background, so the quoted falloff is a lower bound on
  the real one.

BRIGHTNESS UNITS

  Relative. The merge carries a shared photometric scale across rungs, so
  ratios along this curve are meaningful and the absolute level is not.
"""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import numpy as np

import fitsio
import frames

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

DEFAULTS = dict(src="merged/all_masked.fit", rmax=4.2, nbin=220, sector=30.0)


def params(path):
    """Disc geometry written beside the merge by 04_merge.py."""
    txt = (path.parent / (path.name.rsplit(".", 1)[0] + ".params.txt")).read_text()
    d = {}
    for line in txt.splitlines():
        k, _, v = line.partition("=")
        try:
            d[k.strip()] = float(v.strip())
        except ValueError:
            d[k.strip()] = v.strip()
    return d


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        if "--" + k in argv:
            v = argv[argv.index("--" + k) + 1]
            p[k] = type(p[k])(v) if not isinstance(p[k], str) else v

    src = frames.OUT / p["src"]
    if "enhanced" in str(src):
        raise SystemExit("refusing an enhanced file -- it is not linear, see docstring")
    pr = params(src)
    cx, cy, R = pr["cx"], pr["cy"], pr["rdisc"]
    d, _ = fitsio.read(src)
    img = np.asarray(d, np.float32).mean(axis=0)
    h, w = img.shape
    print(f"  {src.name}  disc r={R:.1f} px at ({cx:.0f},{cy:.0f})")

    yy, xx = np.mgrid[0:h, 0:w]
    r = np.hypot(yy - cy, xx - cx) / R
    pa = (np.degrees(np.arctan2(-(xx - cx), -(yy - cy))) + 360) % 360

    keep = (r >= 1.0) & (r <= p["rmax"]) & (img > 0)
    rv, pv, iv = r[keep], pa[keep], img[keep]
    edges = np.linspace(1.0, p["rmax"], int(p["nbin"]) + 1)
    idx = np.digitize(rv, edges) - 1

    med = np.full(int(p["nbin"]), np.nan)
    p10 = np.full(int(p["nbin"]), np.nan)
    p90 = np.full(int(p["nbin"]), np.nan)
    for i in range(int(p["nbin"])):
        s = iv[idx == i]
        if s.size > 200:
            med[i], p10[i], p90[i] = np.median(s), *np.percentile(s, [10, 90])
    ctr = 0.5 * (edges[:-1] + edges[1:])

    # brightest and faintest position angle, judged in the mid-corona
    mid = (rv > 1.5) & (rv < 2.5)
    pm, im = pv[mid], iv[mid]
    pab = np.arange(0, 360, 5.0)
    bright = np.empty(pab.size)
    for k, a in enumerate(pab):
        s = im[np.abs((pm - a + 180) % 360 - 180) < 15]
        bright[k] = np.median(s) if s.size > 100 else np.nan
    pa_hi = pab[np.nanargmax(bright)]; pa_lo = pab[np.nanargmin(bright)]
    print(f"  brightest PA {pa_hi:.0f} deg, faintest PA {pa_lo:.0f} deg, "
          f"ratio {np.nanmax(bright)/np.nanmin(bright):.2f}x")

    def sector(a0):
        m = np.abs((pv - a0 + 180) % 360 - 180) < p["sector"] / 2
        out = np.full(int(p["nbin"]), np.nan)
        for i in range(int(p["nbin"])):
            s = iv[m & (idx == i)]
            if s.size > 50:
                out[i] = np.median(s)
        return out

    s_hi, s_lo = sector(pa_hi), sector(pa_lo)
    # where the profile stops behaving like corona and starts behaving like sky
    ok = np.isfinite(med)
    lr, lm = np.log(ctr[ok]), np.log(med[ok])
    slope = np.gradient(lm, lr)
    flat = np.where((ctr[ok] > 1.6) & (slope > -1.0))[0]
    r_floor = ctr[ok][flat[0]] if flat.size else np.nan
    drop = med[ok][0] / med[ok][-1]
    if np.isfinite(r_floor):
        drop_c = med[ok][0] / med[ok][np.argmin(np.abs(ctr[ok] - r_floor))]
        print(f"  background dominates beyond {r_floor:.2f} R")
        print(f"  falls {drop_c:.0f}x from limb to there ({drop:.0f}x to {p['rmax']:.1f} R, "
              f"but the tail is sky)")
    else:
        print(f"  falls {drop:.0f}x from the limb to {p['rmax']:.1f} solar radii")

    # the two numbers the finding quotes, committed so they can be claims
    import json as _json
    meas = frames.EXPERIMENT / "measurements"
    meas.mkdir(exist_ok=True)
    (meas / "corona-profile.json").write_text(_json.dumps({
        "source": f"azimuthal profile of {src.name}, renders/profile.py",
        "sky_crossover_rsun": round(float(r_floor), 2) if np.isfinite(r_floor) else None,
        "falloff_to_crossover": round(float(drop_c), 0) if np.isfinite(r_floor) else None,
        "brightest_pa_deg": round(float(pa_hi), 0),
        "faintest_pa_deg": round(float(pa_lo), 0),
        "asymmetry_ratio": round(float(np.nanmax(bright) / np.nanmin(bright)), 2),
    }, indent=1) + "\n")
    print(f"  -> {(meas / 'corona-profile.json').relative_to(frames.EXPERIMENT)}")

    frames.FIGURES.mkdir(parents=True, exist_ok=True)
    fig, ax = plt.subplots(figsize=(10, 6.6))
    ax.fill_between(ctr, p10, p90, color="#4477aa", alpha=.22,
                    label="10th–90th percentile over azimuth")
    ax.plot(ctr, med, color="#224466", lw=2.2, label="median")
    ax.plot(ctr, s_hi, color="#cc3311", lw=1.5,
            label=f"brightest sector (PA {pa_hi:.0f}°)")
    ax.plot(ctr, s_lo, color="#117733", lw=1.5, ls="--",
            label=f"faintest sector (PA {pa_lo:.0f}°)")
    if np.isfinite(r_floor):
        ax.axvspan(r_floor, p["rmax"], color="#999", alpha=.16)
        ax.axvline(r_floor, color="#666", lw=1, ls=":")
        ax.text(r_floor + 0.05, ax.get_ylim()[1], "  sky-dominated →",
                va="top", fontsize=9, color="#444")
    ax.set_yscale("log")
    ax.set_xlabel("distance from disc centre (solar radii)")
    ax.set_ylabel("relative brightness, linear scale")
    ax.set_title("Coronal brightness against radius\n"
                 f"{src.name} — merged HDR, photometrically linear; "
                 f"{drop_c:.0f}× over the range where corona dominates", fontsize=11)
    ax.grid(alpha=.3, which="both")
    ax.legend(fontsize=9)
    fig.tight_layout()
    fig.savefig(frames.FIGURES / "radial-profile.png", dpi=140)
    print(f"  -> {frames.FIGURES / 'radial-profile.png'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
