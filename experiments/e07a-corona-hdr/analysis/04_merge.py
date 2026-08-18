#!/usr/bin/env python3
"""The Pellett composite: tangential unsharp masking across the exposure ladder.

    python3 analysis/04_merge.py
    python3 analysis/04_merge.py --angle 12 --strength 1.4 --tag strong
    python3 analysis/04_merge.py --show

Reads the Siril-aligned rungs in out/hdr-merge/align/ and writes a 32-bit FITS
to out/hdr-merge/pellett/. Curves and colour are left to you -- this stage is
arithmetic only.

WHY THIS AND NOT WHAT WE DID BEFORE

  The earlier merge divided by a RADIAL profile, which is isotropic: it removed
  the brightness falloff and the streamers with it, because a streamer is a
  radial feature and so is the gradient being removed.

  The eclipse convention instead blurs TANGENTIALLY -- around the Moon, not
  outward from it. Subtracting that removes the azimuthal average at each
  radius while leaving anything radial untouched. Streamers, plumes and rays
  survive; the 1000x falloff does not. Druckmuller describes his adaptive
  method as an improvement on exactly this "unsharp masking with a radially
  blurred mask".

THE STRUCTURE

  1. per rung: blur tangentially, take the difference -> a DETAIL image
  2. sum the detail images across rungs, weighted by where each is well exposed
  3. multiply the summed detail onto a brightness ENVELOPE

  The detail images are not viewable and are not meant to be -- they are
  deviations about zero. All the brightness in the result comes from step 3.
  That is why dividing by a blur looked white: it was an ingredient, not a
  picture.

WHY LOG SPACE

  Differences are taken on log intensity, so a difference is a RATIO -- the
  same fractional structure counts equally in the bright inner corona and the
  faint outer corona. Subtracting linear intensities would let the inner corona
  dominate the sum completely, which is the whole problem being solved.

ENVELOPE

  --envelope merge   an exposure-weighted linear merge, built here (default):
                     each rung contributes where it is above the noise and
                     below saturation, so the envelope is correctly exposed
                     everywhere and the result keeps real radiometry
  --envelope long    the 1 s rung alone, as in the original Pellett recipe

  The merge is cached as envelope_linear.fit and reused unless --rebuild-env
  is passed, since it takes a couple of minutes and rarely changes.
"""
import sys
from pathlib import Path

import json

import numpy as np
from scipy.ndimage import map_coordinates, uniform_filter1d

import fitsio
import frames
import discfit

INPUTS = frames.OUT / "merge" / "inputs"
SHIFTS = frames.OUT / "merge" / "shifts.json"
ENVCACHE = DEST_ENV = None  # set below
DEST = frames.OUT / "merge"
ENVCACHE = DEST / "envelope_linear.fit"    # re-pointed per rung-set in main()
ORDER = ["ev-06", "ev-03", "ev+00", "ev+03", "ev+06"]
ALL_RUNGS = list(ORDER)          # ORDER is narrowed by --rungs at runtime
EXPOSURE = {"ev-06": 1/4000, "ev-03": 1/500, "ev+00": 1/60, "ev+03": 1/8, "ev+06": 1.0}
REF = "ev+00"          # trusted rung for the saturation comparison: 8 frames,
                      # best behaved, and the registration reference
EPS = 1e-7

DEFAULTS = dict(angle=8.0, strength=1.2, cx=0.0, cy=0.0, rdisc=0.0,
                nr=1400, ntheta=2880, sat=0.15, low_sigma=4.0,
                clamp=1.5, norm_pct=99.99, min_conf=0.35)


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
    return p


def tangential_blur(img, p):
    """Blur around the Moon, at constant radius.

    Done by resampling into polar coordinates, smoothing along the ANGULAR
    axis only, and resampling back. That is exactly Photoshop's Radial Blur in
    'spin' mode, and it is the whole reason radial structure survives.
    """
    h, w = img.shape
    cx, cy, nr, nt = p["cx"], p["cy"], int(p["nr"]), int(p["ntheta"])
    rmax = float(np.hypot(max(cx, w - cx), max(cy, h - cy)))

    r = np.linspace(0, rmax, nr, dtype=np.float32)
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False, dtype=np.float32)
    R, T = np.meshgrid(r, th, indexing="ij")
    yy_s = cy + R * np.sin(T)
    xx_s = cx + R * np.cos(T)
    polar = map_coordinates(img, [yy_s, xx_s], order=1,
                            mode="nearest").astype(np.float32)

    # Samples beyond the frame get clamped to the nearest edge pixel by
    # map_coordinates. Blurring those in mixes real corona with replicated
    # border values and prints bright wedges along the frame edges. Track
    # which samples are real and use a normalised convolution instead.
    valid = ((yy_s >= 0) & (yy_s <= h - 1) &
             (xx_s >= 0) & (xx_s <= w - 1)).astype(np.float32)

    k = max(3, int(p["angle"] / 360.0 * nt))
    num = uniform_filter1d(polar * valid, size=k, axis=1, mode="wrap")
    den = uniform_filter1d(valid, size=k, axis=1, mode="wrap")
    polar = np.where(den > 1e-3, num / np.maximum(den, 1e-6), polar)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rad = np.hypot(yy - cy, xx - cx)
    ang = np.mod(np.arctan2(yy - cy, xx - cx), 2 * np.pi)
    coords = [rad / rmax * (nr - 1), ang / (2 * np.pi) * nt]
    blurred = map_coordinates(polar, coords, order=1,
                              mode="nearest").astype(np.float32)

    # CONFIDENCE. Past a radius of about half the frame height, the only
    # directions still inside the picture are towards the corners -- so the
    # blur at those radii is measured from a handful of samples in a few
    # angular sectors. Dividing by that tiny validity sum amplifies them into
    # wedges that start at the centre and widen outward, which is exactly the
    # shape they take. Return it so the caller can stop enhancing where the
    # blur is not really measured.
    conf = map_coordinates(den, coords, order=1,
                           mode="nearest").astype(np.float32)
    return blurred, conf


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
    d = fitsio.read(INPUTS / f"{rung}_linear.fit")[0].astype(np.float32)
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


def build_envelope(p):
    """Exposure-weighted linear merge -- the brightness the detail rides on."""
    print("  building envelope")
    shifts = load_shifts()
    data = {r: load_rung(r, shifts) for r in ORDER}
    lims = saturation_limits(data, p)
    num = den = None
    for r in ORDER:
        d = data[r]; g = d.mean(axis=0)
        sky = float(np.median(g[100:1000, 100:1000]))
        sig = float(g[100:1000, 100:1000].std())
        lo, hi = sky + p["low_sigma"] * sig, lims[r]
        w = (np.clip((g - lo) / max(0.15 * (hi - lo), 1e-12), 0, 1)
             * np.clip((hi - g) / max(0.25 * (hi - lo), 1e-12), 0, 1)
             * EXPOSURE[r]).astype(np.float32)[None, :, :]
        c = (d / EXPOSURE[r]) * w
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
        num[:, empty] = long[:, empty] / EXPOSURE[ORDER[-1]]
        den[:, empty] = 1.0
    out = (num / np.maximum(den, 1e-12)).astype(np.float32)
    fitsio.write(ENVCACHE, out)
    print(f"    cached -> {ENVCACHE.name}")
    return out


def main(argv):
    select_rungs(argv)
    p = parse(argv)
    if "--show" in argv:
        for k, v in p.items():
            print(f"  {k:12} {v}")
        return 0
    DEST.mkdir(parents=True, exist_ok=True)
    global ENVCACHE
    if ORDER != ALL_RUNGS:
        ENVCACHE = DEST / ("envelope_" + "-".join(ORDER) + ".fit")

    # Fit the lunar disc rather than trusting a constant. The centre was
    # hardcoded from an earlier set of stacks; when the stacking changed, the
    # disc moved 58 px and the mask no longer covered it -- leaving a bright
    # crescent along the limb. An automated pipeline must not carry a measured
    # number as a literal.
    if not (p["cx"] and p["cy"] and p["rdisc"]):
        probe = fitsio.read(INPUTS / f"{REF}_linear.fit")[0].mean(axis=0).astype(np.float32)
        probe = move(probe, *load_shifts()[REF])
        pts, angs = discfit.edge_points(probe[::2, ::2], 2)
        fcx, fcy, fr, _, _, dev, _ = discfit.robust(pts, angs)
        p["cx"], p["cy"], p["rdisc"] = float(fcx), float(fcy), float(fr)
        print(f"  disc fitted on {REF}: centre=({fcx:.0f},{fcy:.0f})  r={fr:.0f}"
              f"  median|dev|={np.median(np.abs(dev)):.1f} px\n")
        del probe

    shifts = load_shifts()
    detail = None
    wsum = None
    for rung in ORDER:
        d = load_rung(rung, shifts)
        lum = d.mean(axis=0).astype(np.float32)
        del d
        sky = float(np.median(lum[100:1000, 100:1000]))
        sig = float(lum[100:1000, 100:1000].std())
        lo = sky + p["low_sigma"] * sig

        blur, conf = tangential_blur(lum, p)
        dd = np.log(np.maximum(lum, EPS)) - np.log(np.maximum(blur, EPS))
        # fade the detail out where the tangential blur had too few real
        # samples to be meaningful; there the image is simply left alone
        dd *= np.clip((conf - p["min_conf"]) / max(p["min_conf"], 1e-6), 0, 1)

        # weight: this rung contributes where it is above noise and below
        # saturation. The ceiling must be per-rung, not the global --sat:
        # ev-06 tops out around 0.0017, so a band scaled to 0.15 left its
        # ramp barely started and the rung contributed 0.0% of pixels --
        # silently dropping the sharpest frame in the ladder.
        hi = min(p["sat"], float(np.percentile(lum, 99.9)))
        w = (np.clip((lum - lo) / max(0.2 * (hi - lo), 1e-9), 0, 1)
             * np.clip((hi - lum) / max(0.2 * (hi - lo), 1e-9), 0, 1)).astype(np.float32)
        detail = dd * w if detail is None else detail + dd * w
        wsum = w if wsum is None else wsum + w
        print(f"  {rung:7} tangential blur {p['angle']:.0f} deg   "
              f"{(w > 0.01).mean():6.1%} of pixels contribute")
        del lum, blur, dd, w

    detail = detail / np.maximum(wsum, 1e-6)
    raw_lo, raw_hi = float(detail.min()), float(detail.max())
    # Clamp the log-ratio. Where the tangential blur approaches zero the ratio
    # explodes -- unclamped this reached 10.96, i.e. a factor of 60000, which
    # exp() then turned into pixels 3000x brighter than anything real. Those
    # spikes are noise, not corona, and they wreck the output scaling.
    detail = np.clip(detail, -p["clamp"], p["clamp"])
    print(f"\n  summed detail: raw [{raw_lo:.2f}, {raw_hi:.2f}] log units, "
          f"clamped to +/-{p['clamp']}")

    if p["envelope"] == "long":
        env = load_rung(ORDER[-1], load_shifts()) / EXPOSURE[ORDER[-1]]
        print("  envelope: 1 s rung (original Pellett recipe)")
    elif ENVCACHE.exists() and "--rebuild-env" not in argv:
        env = fitsio.read(ENVCACHE)[0].astype(np.float32)
        print(f"  envelope: cached {ENVCACHE.name}  (--rebuild-env to redo)")
    else:
        env = build_envelope(p)

    out = (env * np.exp(p["strength"] * detail)[None, :, :]).astype(np.float32)
    # the disc carries no signal and only shows alignment mismatch
    h, w2 = out.shape[-2:]
    yy, xx = np.mgrid[0:h, 0:w2]
    out[:, np.hypot(yy - p["cy"], xx - p["cx"]) < p["rdisc"] * 0.985] = 0.0

    # Normalise into [0,1]: 32-bit float FITS is expected in that range, and
    # Siril and GIMP both scale their display by the maximum. Leaving a few
    # outliers above 1 makes the whole image render black.
    scale = float(np.percentile(out[out > 0], p["norm_pct"]))
    out = np.clip(out / scale * 0.9, 0.0, 1.0).astype(np.float32)
    print(f"  normalised: p{p['norm_pct']} = {scale:.4g} -> 0.9   "
          f"({(out >= 1.0).mean():.4%} clipped at 1.0)")

    tag = f"_{p['tag']}" if p["tag"] else ""
    f = DEST / f"corona_pellett{tag}.fit"
    fitsio.write(f, out)
    f.with_suffix(".params.txt").write_text(
        "\n".join(f"{k} = {v}" for k, v in p.items()) + "\n")
    print(f"\n  -> {f}   range [{out.min():.4g}, {out.max():.4g}]")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
