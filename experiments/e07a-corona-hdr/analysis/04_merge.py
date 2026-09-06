#!/usr/bin/env python3
"""Combine the five bracket rungs into one linear HDR image.

    python3 analysis/04_merge.py --tag v1
    python3 analysis/04_merge.py --rungs ev-06,ev-03,ev+00 --tag inner
    python3 analysis/04_merge.py --show

Reads the aligned rung stacks and out/merge/shifts.json; writes
out/merge/corona_linear_<tag>.fit -- linear radiance, and nothing else done to
it. Structure enhancement is 05_enhance.py. This step only decides which
exposure to believe at each pixel.

HOW THE COMBINATION WORKS

  1. Align each rung in memory, using the whole-pixel shifts in shifts.json.
  2. Divide by exposure time, putting all five into the same units. This only
     works because the stacks were saved without output normalisation.
  3. Weight each rung by where it is trustworthy -- above its noise floor,
     below the level at which it stops responding linearly -- and take the
     weighted mean.

WHERE THE SATURATION LIMIT COMES FROM

  Measured, not assumed. Each rung is compared against ev+00, and the level at
  which their ratio departs from the expected exposure ratio is taken as the
  point where that rung stops being linear. Comparing against the NEIGHBOURING
  rung instead lets the weakest link set the ceiling for everything above it,
  which once left the 1 s rung at full weight in a region where it reads 38%
  low.

WHY UPSTREAM NORMALISATION IS FATAL

  These five stacks are one measurement at five exposures, and the 12 EV ratio
  between them is the entire basis of this step. Siril's `-output_norm`, and
  `-norm=addscale` within a rung, both rescale a result to its own reference
  frame and destroy that ratio.
"""
import sys
from pathlib import Path

import json

import numpy as np
from scipy.ndimage import uniform_filter

import constants
import fitsio
import frames
import discfit

INPUTS = frames.STACKS
SHIFTS = frames.SHIFTS
DEST = frames.MERGED
CACHE = frames.SCRATCH / "merge-cache"
# The envelope is the same image this script outputs, differing only by the
# final normalisation -- it is a cache to skip a ~2 min rebuild, not a product.
ENVCACHE = CACHE / "envelope.fit"          # re-pointed per rung-set in main()
# The ladder and its exposure times come from constants.py, which is generated
# from the claim registry, which reads them out of the frames' EXIF. These
# numbers scale every rung into common units, so a typo here would be a
# silent photometric error rather than a crash -- worth not typing them.
ORDER = list(constants.RUNGS)
ALL_RUNGS = list(ORDER)          # ORDER is narrowed by --rungs at runtime
EXPOSURE = dict(constants.SHUTTER_S)
REF = "ev+00"          # trusted rung for the saturation comparison: 8 frames,
                      # best behaved, and the registration reference.
                      # A judgement, not a measurement -- hence not generated.
EPS = 1e-7

DEFAULTS = dict(cx=0.0, cy=0.0, rdisc=0.0,
                sat=0.15, low_sigma=4.0,
                norm_pct=99.99, wsmooth=12.0, mask_disc=0.0)


def select_rungs(argv):
    """Narrow the merge to a subset of the ladder.

    Merging only the short exposures concentrates on the inner corona and the
    prominences, which the 1 s rung otherwise swamps -- it is 60x brighter and
    dominates the weighting wherever it is valid. `--rungs ev-06,ev-03` is a
    legitimate product in its own right, not a degraded version of the full
    merge.

    REF is the rung the others are checked for saturation against, and the one
    the lunar disc is fitted on. It must be inside the selection; the longest
    exposure in the set is the wrong choice (nothing to compare it against), so
    the second longest is used when the default is unavailable.
    """
    global ORDER, REF
    if "--rungs" not in argv:
        return
    want = [s.strip() for s in argv[argv.index("--rungs") + 1].split(",")]
    unknown = [w for w in want if w not in ALL_RUNGS]
    if unknown:
        raise SystemExit(f"  unknown rung(s) {unknown}; known: {ALL_RUNGS}")
    ORDER = [r for r in ALL_RUNGS if r in want]
    if len(ORDER) < 2:
        raise SystemExit("  at least two rungs are needed to merge")
    if REF not in ORDER:
        REF = ORDER[-2]
    print(f"  rungs: {' '.join(ORDER)}   reference: {REF}")


def parse(argv):
    p = dict(DEFAULTS)
    for k in p:
        f = "--" + k.replace("_", "-")
        if f in argv:
            p[k] = float(argv[argv.index(f) + 1])
    p["tag"] = argv[argv.index("--tag") + 1] if "--tag" in argv else ""
    p["envelope"] = argv[argv.index("--envelope") + 1] if "--envelope" in argv else "merge"
    p["nominal"] = "--nominal-ratios" in argv
    return p



def move(a, dy, dx):
    """Shift the last two axes, zero-filling vacated edges."""
    if (dy, dx) == (0, 0):
        return a
    out = np.zeros_like(a)
    ny, nx = a.shape[-2], a.shape[-1]
    ys = slice(max(0, -dy), ny - max(0, dy)); xs = slice(max(0, -dx), nx - max(0, dx))
    yd = slice(max(0, dy), ny - max(0, -dy)); xd = slice(max(0, dx), nx - max(0, -dx))
    out[..., yd, xd] = a[..., ys, xs]
    return out


def load_rung(rung, shifts):
    """Read a rung stack and align it on the way in.

    The alignment is applied here rather than written to disk. Siril's
    manually registered r_light_ files cost 2.5 GB and a GUI step; five integer
    pairs in shifts.json carry the same information and reproduce those files
    exactly.
    """
    d = fitsio.read(INPUTS / f"{rung}.fit")[0].astype(np.float32)
    return move(d, *shifts[rung])


def saturation_limits(data, p):
    """Where each rung stops tracking the reference rung linearly.

    Compared against ev+00 -- 8 frames and the registration reference --
    rather than against the neighbouring rung, so the weakest rung in the
    ladder never gets to set the ceiling for the strongest.
    """
    ref = data[REF].mean(axis=0)
    sky = float(np.median(ref[100:1000, 100:1000]))
    sig = float(ref[100:1000, 100:1000].std())
    solid = ref > sky + 20 * sig
    lims = {}
    for r in ORDER:
        g = data[r].mean(axis=0)
        if EXPOSURE[r] <= EXPOSURE[REF]:
            lims[r] = float(g.max()); continue
        expect = EXPOSURE[r] / EXPOSURE[REF]
        vals, rat = g[solid], (g / np.maximum(ref, 1e-12))[solid]
        o = np.argsort(vals); vals, rat = vals[o], rat[o]
        edges = np.linspace(0, len(vals), 41).astype(int)
        cut = float(vals[-1])
        for a, b in reversed(list(zip(edges[:-1], edges[1:]))):
            if b - a >= 50 and float(np.median(rat[a:b])) >= 0.93 * expect:
                cut = float(vals[b - 1]); break
        lims[r] = min(cut, p["sat"])
        print(f"    {r:7} linear to {cut:.5f}  using {lims[r]:.5f}")
    return lims


def load_shifts():
    if not SHIFTS.exists():
        raise SystemExit(f"  {SHIFTS} not found -- run 03_shifts.py first")
    return json.loads(SHIFTS.read_text())["shifts_dy_dx"]


def measured_ratios(data, p):
    """Exposure ratios measured from the frames instead of taken from EXIF.

    Mitsunaga & Nayar (1999) solve for exposure ratios along with the response
    curve, on the grounds that nominal values are not reliable enough to merge
    on. This is the same idea reduced to its simplest form: each adjacent pair
    overlaps over a wide range of levels, so the ratio between them can be read
    off directly, and chaining the pairs gives every rung a scale relative to
    the reference.

    Measured in a band chosen to avoid both ends of the trouble: well above the
    faster rung's noise, and well below the slower rung's rollover. What comes
    out is not necessarily the shutter ratio -- stack rejection bias, residual
    background and sub-pixel misalignment all land in the same number -- which
    is exactly why it is worth comparing against nominal rather than assuming
    either is right.
    """
    lvl = {r: data[r].mean(axis=0) for r in ORDER}
    sky, sig = {}, {}
    for r in ORDER:
        patch = lvl[r][100:1000, 100:1000]
        sky[r], sig[r] = float(np.median(patch)), float(patch.std())
    ceiling = {r: 0.5 * float(np.percentile(lvl[r], 99.999)) for r in ORDER}

    pair = {}
    for a, b in zip(ORDER, ORDER[1:]):
        x = lvl[a] - sky[a]
        y = lvl[b] - sky[b]
        m = (x > 30 * sig[a]) & (x < ceiling[a]) & (y > 30 * sig[b]) & (y < ceiling[b])
        if m.sum() < 5000:
            print(f"    {a}->{b}: only {m.sum()} usable px, falling back to nominal")
            pair[(a, b)] = EXPOSURE[b] / EXPOSURE[a]
            continue
        pair[(a, b)] = float(np.median(y[m] / x[m]))
        nom = EXPOSURE[b] / EXPOSURE[a]
        print(f"    {a} -> {b}  measured {pair[(a,b)]:6.3f}  nominal {nom:6.3f}  "
              f"({100*(pair[(a,b)]/nom - 1):+.1f}%)  {m.sum()} px")

    # chain outward from the reference so REF keeps its nominal exposure
    scale = {REF: EXPOSURE[REF]}
    i = ORDER.index(REF)
    for k in range(i, 0, -1):
        scale[ORDER[k-1]] = scale[ORDER[k]] / pair[(ORDER[k-1], ORDER[k])]
    for k in range(i, len(ORDER) - 1):
        scale[ORDER[k+1]] = scale[ORDER[k]] * pair[(ORDER[k], ORDER[k+1])]
    print("    effective exposure used:")
    for r in ORDER:
        print(f"      {r:7} {scale[r]:.7f}  (nominal {EXPOSURE[r]:.7f}, "
              f"{100*(scale[r]/EXPOSURE[r]-1):+.1f}%)")
    return scale


def smoothstep(x):
    """clip(x,0,1) with a continuous first derivative.

    A plain clip has a corner where it meets 0 and 1. The eye enhances
    derivative discontinuities into Mach bands, so a weight built from clips can
    print a visible contour into a smooth gradient even when the values either
    side agree. This costs nothing and removes that class of edge.
    """
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3.0 - 2.0 * x)


def build_envelope(p):
    """Exposure-weighted linear merge -- the brightness the detail rides on."""
    print("  building envelope")
    shifts = load_shifts()
    data = {r: load_rung(r, shifts) for r in ORDER}
    # EXP is what every rung is divided by to reach a common photometric scale.
    # Nominal by default; --measured-ratios reads it off the overlaps instead.
    # Measured by default. Nominal exposure ratios leave the rungs disagreeing
    # by a few percent where their weights cross, which prints a faint ring
    # around the inner corona; measuring the ratio from each overlap makes them
    # agree there by construction and cuts that artifact by about a quarter.
    # Whether the discrepancy is really the shutter is not established -- stack
    # rejection bias, residual background and sub-pixel misalignment all land in
    # the same number. What matters here is that the rungs agree with each
    # other, and measuring achieves that whatever the cause.
    if p["nominal"]:
        print("  exposure ratios: nominal, from EXIF")
        EXP = dict(EXPOSURE)
    else:
        print("  exposure ratios: measured from the overlaps")
        EXP = measured_ratios(data, p)
    lims = saturation_limits(data, p)
    num = den = None
    for r in ORDER:
        d = data[r]; g = d.mean(axis=0)
        sky = float(np.median(g[100:1000, 100:1000]))
        sig = float(g[100:1000, 100:1000].std())
        lo, hi = sky + p["low_sigma"] * sig, lims[r]
        # The ramp is decided on a SMOOTHED copy while the data merged stays the
        # original. Evaluating it per pixel on noisy values makes neighbouring
        # pixels land on very different weights near the threshold, so the blend
        # fraction is itself noisy and prints a mottled ring. Smoothing the
        # decision costs no resolution -- d is untouched.
        gw = uniform_filter(g, int(p["wsmooth"])) if p["wsmooth"] >= 2 else g
        w = (smoothstep((gw - lo) / max(0.15 * (hi - lo), 1e-12))
             * smoothstep((hi - gw) / max(0.25 * (hi - lo), 1e-12))
             * EXP[r]).astype(np.float32)[None, :, :]
        c = (d / EXP[r]) * w
        num = c if num is None else num + c
        den = w if den is None else den + w
        print(f"    {r:7} {(w[0] > 0).mean():6.1%} of pixels contribute")
    # Never emit zero. A noise floor should down-weight faint pixels, not
    # delete them: without this, sky marginally dimmer than the reference
    # patch fell below the floor in every rung and 13% of the frame came out
    # exactly black -- the dark corner wedge.
    empty = den[0] <= 0
    if empty.any():
        print(f"    fallback: {empty.mean():.2%} of pixels had no rung above the "
              f"noise floor -- taking the longest exposure there")
        long = data[ORDER[-1]]
        num[:, empty] = long[:, empty] / EXP[ORDER[-1]]
        den[:, empty] = 1.0
    out = (num / np.maximum(den, 1e-12)).astype(np.float32)
    fitsio.write(ENVCACHE, out)
    print(f"    cached -> {ENVCACHE.name}")
    return out


def main(argv):
    select_rungs(argv)
    p = parse(argv)
    global INPUTS, SHIFTS
    if "--inputs" in argv:
        INPUTS = Path(argv[argv.index("--inputs") + 1]).resolve()
    if "--shifts" in argv:
        SHIFTS = Path(argv[argv.index("--shifts") + 1]).resolve()
    if "--show" in argv:
        for k, v in p.items():
            print(f"  {k:12} {v}")
        return 0
    DEST.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    # The cache key must include everything that changes the envelope, not just
    # the rung set. It was the rungs alone, so running --sat 0.03 after --sat
    # 0.15 silently reused the old envelope and wrote it under the new tag: a
    # wrong result that looks like a right one, escapable only by remembering
    # --rebuild-env.
    global ENVCACHE
    key = "-".join(ORDER) + ("_nominal" if p["nominal"] else "")
    if (p["nominal"] or ORDER != ALL_RUNGS or p["sat"] != DEFAULTS["sat"]
            or p["low_sigma"] != DEFAULTS["low_sigma"]):
        if p["sat"] != DEFAULTS["sat"] or p["low_sigma"] != DEFAULTS["low_sigma"]:
            key += f"_sat{p['sat']:g}_lo{p['low_sigma']:g}"
        ENVCACHE = CACHE / f"envelope_{key}.fit"

    # Fit the lunar disc rather than trusting a constant. The centre was
    # hardcoded from an earlier set of stacks; when the stacking changed, the
    # disc moved 58 px and the mask no longer covered it -- leaving a bright
    # crescent along the limb. An automated pipeline must not carry a measured
    # number as a literal.
    if not (p["cx"] and p["cy"] and p["rdisc"]):
        probe = fitsio.read(INPUTS / f"{REF}.fit")[0].mean(axis=0).astype(np.float32)
        probe = move(probe, *load_shifts()[REF])
        pts, angs = discfit.edge_points(probe[::2, ::2], 2)
        fcx, fcy, fr, _, _, dev, _ = discfit.robust(pts, angs)
        p["cx"], p["cy"], p["rdisc"] = float(fcx), float(fcy), float(fr)
        print(f"  disc fitted on {REF}: centre=({fcx:.0f},{fcy:.0f})  r={fr:.0f}"
              f"  median|dev|={np.median(np.abs(dev)):.1f} px\n")

        # The comment above says an automated pipeline must not carry a measured
        # number as a literal -- but four other scripts had copied this one out
        # of a params sidecar, because out/ is not tracked and there was nowhere
        # else to read it from. This is that place: small, committed, and turned
        # into claims by record/extract/geometry.py.
        meas = frames.EXPERIMENT / "measurements"
        meas.mkdir(exist_ok=True)
        (meas / "disc-geometry.json").write_text(json.dumps({
            "source": f"disc fit on the {REF} stack, 04_merge.py",
            "cx": p["cx"], "cy": p["cy"], "r_px": p["rdisc"],
            "median_abs_dev_px": round(float(np.median(np.abs(dev))), 2),
        }, indent=1) + "\n")
        del probe

    shifts = load_shifts()

    if p["envelope"] == "long":
        env = load_rung(ORDER[-1], load_shifts()) / EXPOSURE[ORDER[-1]]
        print("  envelope: 1 s rung (original Pellett recipe)")
    elif ENVCACHE.exists() and "--rebuild-env" not in argv:
        env = fitsio.read(ENVCACHE)[0].astype(np.float32)
        print(f"  envelope: cached {ENVCACHE.name}  (--rebuild-env to redo)")
    else:
        env = build_envelope(p)

    out = env.astype(np.float32)
    # The lunar disc is NOT masked by default, and that default matters.
    #
    # Masking is presentation. It also destroys the limb, and 05_enhance.py's
    # tangential blur runs on the image BEFORE it applies its own mask -- fed a
    # disc of zeros it would smear them outward across the limb and print a rim
    # exactly where the prominences are. So the file that feeds enhancement
    # stays unmasked.
    #
    # --mask-disc is for the OTHER use: a plain merge shown as a picture. The
    # rungs disagree about where the limb is by 17 px, because glare shrinks the
    # apparent disc as exposure grows (F04), so a merged edge is a blend of five
    # boundaries and reads as blurred. Pellett's recipe answers it directly --
    # "add a black disk to mask misalignments" -- and the fraction here is the
    # same 0.985 that 05_enhance uses, staying just inside the fit so the
    # chromosphere and prominences survive.
    if p["mask_disc"]:
        h, w = out.shape[-2], out.shape[-1]
        yy, xx = np.mgrid[0:h, 0:w]
        rr = np.hypot(yy - p["cy"], xx - p["cx"])
        out[:, rr < p["rdisc"] * p["mask_disc"]] = 0.0
        print(f"  disc masked at r = {p['rdisc'] * p['mask_disc']:.0f} px "
              f"({p['mask_disc']:g} x the fitted radius)")

    # Normalise into [0,1]: 32-bit float FITS is expected in that range, and
    # Siril and GIMP both scale their display by the maximum. Leaving a few
    # outliers above 1 makes the whole image render black.
    # Every merge is divided by the SAME number, taken from the all-rungs merge
    # and cached in out/merged/scale.txt. Dividing each by its own percentile
    # puts two merges on two different scales, which silently breaks the two
    # things they are most often wanted for: comparing them, and blending them
    # by radius. Scaling by a shared constant is still linear.
    ref_scale = frames.MERGED / "scale.txt"
    frames.MERGED.mkdir(parents=True, exist_ok=True)
    own = float(np.percentile(out[out > 0], p["norm_pct"]))
    if not ref_scale.exists() or "--set-scale" in argv:
        # Written once, then held. Re-deriving it on every all-rungs merge would
        # mean a parameter sweep silently redefines the unit that every earlier
        # product was expressed in -- the comparability would decay without
        # anything looking wrong. --set-scale is the deliberate way to move it.
        scale = own
        ref_scale.write_text(f"{scale!r}\n")
        print(f"  photometric scale SET: {scale:.4g} -> scale.txt")
    else:
        scale = float(ref_scale.read_text().strip())
        print(f"  photometric scale: {scale:.4g} (shared, from scale.txt); "
              f"this merge alone would use {own:.4g}")
    out = np.clip(out / scale * 0.9, 0.0, 1.0).astype(np.float32)
    print(f"  normalised: p{p['norm_pct']} = {scale:.4g} -> 0.9   "
          f"({(out >= 1.0).mean():.4%} clipped at 1.0)")

    # Named for intent, not for parameters: "inner", "all", "burst01". The
    # sidecar records exactly which rungs and settings produced it.
    f = DEST / f"{p['tag'] or 'all'}.fit"
    fitsio.write(f, out)
    f.with_suffix(".params.txt").write_text(
        "\n".join(f"{k} = {v}" for k, v in p.items()) + "\n")
    print(f"\n  -> {f}   range [{out.min():.4g}, {out.max():.4g}]")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
