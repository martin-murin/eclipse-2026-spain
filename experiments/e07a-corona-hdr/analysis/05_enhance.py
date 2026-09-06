#!/usr/bin/env python3
"""Reveal coronal structure at every radius. Three methods, one gain model.

    python3 analysis/05_enhance.py out/merged/all.fit
    python3 analysis/05_enhance.py out/merged/all.fit --method pellett --angle 6
    python3 analysis/05_enhance.py <fit> --method ls --angle 2 --blend 0.5
    python3 analysis/05_enhance.py <fit> --report      measure, write nothing

Input must be LINEAR -- a merge output or a rung stack. Every method below
measures against an azimuthal statistic, and those are meaningless on stretched
data.

Writes out/enhanced/<source stem>/<method>_<params>.fit beside a `.params.txt`.
One directory per source image, so a sweep over one merge stays together and
enhancing a rung stack needs no special case. The filename carries the settings
-- `pellett_a6_b50` is angle 6, blend 0.50 -- so a directory listing is readable
without opening a sidecar. `--tag` overrides the generated part.

THE THREE METHODS

  All three compute a signed detail FIELD and hand it to the same gain model.
  They differ only in what they measure the pixel against.

  nrgf (default) -- against its whole annulus:

      field(r, theta) = [ I(r, theta) - mu(r) ] / sigma(r)

  Dividing by mu removes the brightness falloff. Dividing by sigma also removes
  the CONTRAST falloff, and that is the part that matters: structure in the
  faint outer corona is intrinsically lower-contrast, so a method that only
  flattens brightness leaves the outer streamers washed out. Published as the
  Fourier Normalizing-Radial-Graded Filter (Druckmuller, Habbal et al.); this
  implements the normalising part, without the azimuthal Fourier stage.

  pellett -- against a tangentially blurred copy of itself:

      field = log( I / blur_theta(I) ),  clamped

  The blur runs around the disc at constant radius, so it never crosses radii
  and radial structure survives. Gives the best streamer detail here. `--angle`
  is the blur width in degrees, useful range 6-30.

  ls -- against two rotated copies of itself (Larson-Sekanina):

      field = 2*I(r, theta) - I(r, theta - d) - I(r, theta + d)

  A band-pass where pellett removes a low-pass, which is why the two converge
  as d shrinks: `ls --angle 2` and `pellett --angle 6` are near indistinguishable
  on this data. `--angle` is d, and useful values are far smaller than pellett's.

THE FIELD IS SIGNED; THE OUTPUT IS AN IMAGE

  A field is a measurement centred on zero, not a picture. `--blend` recombines
  it with the original brightness:

      out = original * exp( blend * tanh(field / soft) )

  The gain is strictly positive and bounded: the strongest possible effect is
  exp(+/-blend), so --blend 0.5 brightens or darkens by at most 1.65x. --soft
  sets how many sigma count as "a lot" before the response saturates; larger
  values are gentler on extreme deviations.

  An earlier linear form, data * (1 + blend*field), drove anything below -1.4
  sigma negative and clipped it to black, killing faint structure rather than
  dimming it. The exponential form cannot.

  --blend 0 returns the original untouched. 0.3 is subtle, 0.5 moderate, 1.0
  strong. The raw signed field is written when --raw-field is passed.

THIS IS THE ONLY ENHANCEMENT STEP

  04_merge.py decides which exposure to believe at each pixel and nothing more.
  It applies no structure enhancement, so there is no double-enhancement to
  avoid and no flag to disable one. Keeping the two apart is what lets this
  script be re-run against a fixed, photometrically meaningful merge, and lets
  two methods be compared on identical input.

  The lunar disc is masked HERE by default and not in the merge. Masking is a
  presentation step, and doing it earlier removes the limb this script needs in
  order to fit the disc -- worse, pellett's tangential blur runs before its own
  mask, so a disc of zeros would smear outward and print a rim exactly where the
  prominences are. `--mask-disc 0` leaves it.

BACKGROUND GRADIENT

  Removed first, by default. NRGF compares each pixel against its whole
  annulus, so any gradient across the frame corrupts mu(r) and sigma(r) and is
  then amplified as if it were structure. `--bg-order 0` disables it, 1 fits a
  plane, 2 adds curvature.

WHERE IT CANNOT MEASURE

  sigma(r) collapses inside the lunar disc and beyond the frame corners, where
  an annulus is mostly outside the image -- and dividing by it there amplifies
  nothing into everything. Annuli are measured only while complete, the profile
  is extrapolated beyond, and a confidence taper stops the correction at the
  edge. Without that, wedges appear from the centre outward, widening to the
  frame edges.
"""
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import map_coordinates, uniform_filter1d

import constants
import discfit
import fitsio
import frames

DEST = frames.ENHANCED      # a subdirectory per source is chosen in main()

DEFAULTS = dict(blend=0.5, soft=2.0, bg_order=1.0, nbin=700,
                angle=12.0, clamp=1.5, min_conf=0.35, nr=1400, ntheta=2880,
                mask_disc=1.0, smooth=15, rmin=1.02, rmax=0.0,
                cx=0.0, cy=0.0, rdisc=0.0, clip=6.0)


def parse(argv):
    p = dict(DEFAULTS)
    for k in p:
        f = "--" + k.replace("_", "-")
        if f in argv:
            p[k] = float(argv[argv.index(f) + 1])
    p["tag"] = argv[argv.index("--tag") + 1] if "--tag" in argv else ""
    return p


def fit_disc(g, p, src=None):
    """Disc geometry: explicit flags, then the source's params file, then a fit.

    Fitting the merged image directly does not work -- 04_merge.py zeroes the
    lunar disc, so there is no limb left to find and the fit lands on noise
    (median deviation 198 px against a good fit's 2.5). But 04_merge.py records
    the disc it measured, so the answer is already on disk beside the input.
    """
    if p["cx"] and p["cy"] and p["rdisc"]:
        return p["cx"], p["cy"], p["rdisc"]
    if src is not None:
        pf = src.with_suffix(".params.txt")
        if pf.exists():
            vals = {}
            for line in pf.read_text().splitlines():
                if "=" in line:
                    k, v = (s.strip() for s in line.split("=", 1))
                    vals[k] = v
            try:
                cx, cy, rd = (float(vals[k]) for k in ("cx", "cy", "rdisc"))
                if cx and cy and rd:
                    print(f"  disc from {pf.name}: centre=({cx:.0f},{cy:.0f}) r={rd:.0f}")
                    return cx, cy, rd
            except (KeyError, ValueError):
                pass
    pts, angs = discfit.edge_points(g[::2, ::2], 2)
    cx, cy, r, _, _, dev, _ = discfit.robust(pts, angs)
    md = float(np.median(np.abs(dev)))
    print(f"  disc fitted: centre=({cx:.0f},{cy:.0f})  r={r:.0f}  median|dev|={md:.1f} px")
    if md > 20:
        raise SystemExit(
            f"  disc fit is unreliable (median deviation {md:.0f} px). Pass "
            f"--cx --cy --rdisc explicitly, or run on an input whose disc is "
            f"not masked.")
    return float(cx), float(cy), float(r)


def tangential_blur(img, cx, cy, p):
    """Blur around the disc at constant radius -- Photoshop's Radial Blur, spin.

    Resample into polar coordinates, smooth along the ANGULAR axis only,
    resample back. Radial structure survives because the smoothing never
    crosses radii; that is the whole point, and the reason an isotropic blur
    removes streamers along with the gradient.
    """
    h, w = img.shape
    nr, nt = int(p["nr"]), int(p["ntheta"])
    rmax = float(np.hypot(max(cx, w - cx), max(cy, h - cy)))
    r = np.linspace(0, rmax, nr, dtype=np.float32)
    th = np.linspace(0, 2 * np.pi, nt, endpoint=False, dtype=np.float32)
    R, T = np.meshgrid(r, th, indexing="ij")
    ys, xs = cy + R * np.sin(T), cx + R * np.cos(T)
    polar = map_coordinates(img, [ys, xs], order=1, mode="nearest").astype(np.float32)
    # samples off the frame are clamped by map_coordinates; blurring those in
    # prints bright wedges along the edges, so track validity and normalise
    valid = ((ys >= 0) & (ys <= h - 1) & (xs >= 0) & (xs <= w - 1)).astype(np.float32)
    k = max(3, int(p["angle"] / 360.0 * nt))
    num = uniform_filter1d(polar * valid, size=k, axis=1, mode="wrap")
    den = uniform_filter1d(valid, size=k, axis=1, mode="wrap")
    polar = np.where(den > 1e-3, num / np.maximum(den, 1e-6), polar)

    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    rad = np.hypot(yy - cy, xx - cx)
    ang = np.mod(np.arctan2(yy - cy, xx - cx), 2 * np.pi)
    coords = [rad / rmax * (nr - 1), ang / (2 * np.pi) * nt]
    blur = map_coordinates(polar, coords, order=1, mode="nearest").astype(np.float32)
    conf = map_coordinates(den, coords, order=1, mode="nearest").astype(np.float32)
    return blur, conf


def larson_sekanina_field(lum, cx, cy, p):
    """Rotational gradient: 2*I(r,th) - I(r,th-d) - I(r,th+d).

    Larson & Sekanina (1984), written for comet jets and long borrowed for the
    corona. The image is rotated by +/- delta about the disc and both copies
    subtracted from twice the original, which cancels anything with no
    azimuthal structure -- the radial falloff, the sky, vignetting -- and
    leaves what varies with angle.

    HOW IT DIFFERS FROM PELLETT, WHICH IS NOT OBVIOUS

      Both suppress the radial gradient and keep azimuthal structure. Pellett
      blurs along the azimuth and subtracts, so it removes a LOW-PASS: every
      scale finer than the blur survives. This takes a difference at one
      angular offset, which is a BAND-PASS centred on that offset -- structure
      much narrower or much wider than delta is attenuated.

      The practical consequence is that delta is doing a different job from
      Pellett's angle. Pellett's angle sets what counts as background; this one
      selects a feature width. Too large and every streamer prints twice, once
      bright and once dark, separated by delta -- the characteristic artefact
      of this filter and the reason it wants a small offset on a subject as
      finely structured as the corona.

    Taken on log intensity for the same reason Pellett is: a difference of logs
    is a ratio, so a 10% feature counts the same in the bright inner corona as
    in the faint outer.
    """
    delta = float(p["angle"])
    ln = np.log(np.maximum(lum, 1e-7))
    a = rotate_about(ln, cx, cy, +delta)
    b = rotate_about(ln, cx, cy, -delta)
    d = 2.0 * ln - a - b
    # rotation leaves undefined corners; they must not enter the statistics
    valid = rotate_about(np.ones_like(ln), cx, cy, +delta) * \
        rotate_about(np.ones_like(ln), cx, cy, -delta)
    d = np.where(valid > 0.99, d, 0.0)
    fin = d[(valid > 0.99) & np.isfinite(d)]
    s = 1.4826 * float(np.median(np.abs(fin - np.median(fin)))) or 1.0
    return (d / s).astype(np.float32)


def rotate_about(img, cx, cy, deg):
    """Rotate by deg about (cx, cy), not about the array centre."""
    h, w = img.shape
    th = np.radians(deg)
    yy, xx = np.mgrid[0:h, 0:w]
    dx, dy = xx - cx, yy - cy
    xs = cx + dx * np.cos(th) + dy * np.sin(th)
    ys = cy - dx * np.sin(th) + dy * np.cos(th)
    return map_coordinates(img, [ys, xs], order=1, mode="constant", cval=0.0)


def pellett_field(lum, cx, cy, p):
    """Detail as a log-ratio against the tangential blur, in sigma-like units.

    Differences are taken on log intensity so a difference is a RATIO: the same
    fractional structure counts equally in the bright inner corona and the faint
    outer corona. Subtracting linear intensities lets the inner corona dominate
    completely, which is the problem being solved.
    """
    blur, conf = tangential_blur(lum, cx, cy, p)
    d = np.log(np.maximum(lum, 1e-7)) - np.log(np.maximum(blur, 1e-7))
    # fade out where the blur had too few real samples to mean anything
    d *= np.clip((conf - p["min_conf"]) / max(p["min_conf"], 1e-6), 0, 1)
    d = np.clip(d, -p["clamp"], p["clamp"])
    # Robust scale, not the standard deviation. Most of the frame carries
    # almost no detail while a few pixels carry a lot, so std is dominated by
    # the tail and normalising by it left the field at +/-0.2 sigma -- a gain
    # of x1.05, i.e. no visible effect. The MAD describes the bulk.
    fin = d[np.isfinite(d)]
    s = 1.4826 * float(np.median(np.abs(fin - np.median(fin)))) or 1.0
    return (d / s).astype(np.float32)      # express in sigma, like NRGF


def remove_background(lum, rad, MU, rmax, p):
    """Fit and subtract the frame-wide background gradient.

    WHY IT HAS TO GO FIRST

      NRGF measures every pixel against the statistics of its WHOLE annulus, so
      a gradient running across the frame enters mu(r) and sigma(r) at every
      radius and is partly baked into the correction. It also appears as a huge
      azimuthal deviation, which the enhancement then amplifies -- this is what
      turned the lower left into a dark blob.

    HOW IT IS SEPARATED FROM THE CORONA

      The corona is approximately symmetric about the disc, so subtracting the
      azimuthal mean mu(r) removes it almost entirely. Whatever large-scale
      structure survives that subtraction is not coronal -- it is residual
      vignetting the flat missed, plus sky gradient from the Sun at 6 degrees
      altitude. A first-order surface is fitted to THAT residual, not to the
      image, so it cannot follow the corona's radial falloff no matter how
      bright the corona is.

      Order 1 is a plane, order 2 adds curvature. Higher would start absorbing
      real asymmetry, which is the thing being measured.
    """
    order = int(p["bg_order"])
    if order < 1:
        return np.zeros_like(lum), 0.0
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w]
    m = (rad > p["rdisc"] * p["rmin"]) & (rad < rmax) & np.isfinite(MU)
    # sample sparsely -- a plane needs no more than a few 100k points
    m &= ((yy % 8 == 0) & (xx % 8 == 0))
    X = (xx[m].astype(np.float64) - w / 2) / w
    Y = (yy[m].astype(np.float64) - h / 2) / h
    R = (lum[m] - MU[m]).astype(np.float64)
    cols = [np.ones_like(X), X, Y]
    if order >= 2:
        cols += [X * X, X * Y, Y * Y]
    A = np.column_stack(cols)
    coef, *_ = np.linalg.lstsq(A, R, rcond=None)
    Xf = (xx.astype(np.float32) - w / 2) / w
    Yf = (yy.astype(np.float32) - h / 2) / h
    S = coef[0] + coef[1] * Xf + coef[2] * Yf
    if order >= 2:
        S = S + coef[3] * Xf * Xf + coef[4] * Xf * Yf + coef[5] * Yf * Yf
    span = float(S.max() - S.min())
    print(f"    background: order {order}, spans {span:.6f} "
          f"({span / max(float(np.median(lum[m])), 1e-12):.0%} of the median sky there)")
    return S.astype(np.float32), span


def radial_stats(lum, rad, rdisc, p):
    """mu(r) and sigma(r), measured only where the annulus is complete."""
    h, w = lum.shape
    rmax = p["rmax"] or min(p["cx"], p["cy"], w - p["cx"], h - p["cy"])
    nbin = int(p["nbin"])
    rfull = float(rad.max())
    idx = np.clip((rad / rfull * nbin).astype(np.int32), 0, nbin - 1)
    kmax = int(rmax / rfull * nbin)

    mu = np.full(nbin, np.nan, np.float32)
    sd = np.full(nbin, np.nan, np.float32)
    use = (rad > rdisc * p["rmin"]) & (rad < rmax)
    fi, fv = idx[use].ravel(), lum[use].ravel()
    order = np.argsort(fi, kind="stable")
    fi, fv = fi[order], fv[order]
    edges = np.searchsorted(fi, np.arange(nbin + 1))
    for k in range(kmax):
        a, b = edges[k], edges[k + 1]
        if b - a > 100:
            seg = fv[a:b]
            mu[k] = np.median(seg)
            # robust sigma: the median absolute deviation is not thrown by a
            # bright streamer the way a plain standard deviation is
            sd[k] = 1.4826 * np.median(np.abs(seg - mu[k]))

    good = np.nonzero(np.isfinite(mu))[0]
    if len(good) < 10:
        raise SystemExit("  too few complete annuli to measure")
    for arr in (mu, sd):
        arr[:good[0]] = arr[good[0]]
        arr[good[0]:good[-1] + 1] = np.interp(
            np.arange(good[0], good[-1] + 1), good, arr[good])
        s = int(p["smooth"]) | 1
        sm = np.convolve(np.pad(arr[:good[-1] + 1], s, mode="edge"),
                         np.ones(s) / s, mode="same")[s:-s]
        arr[:good[-1] + 1] = sm
        # power-law extrapolation past the last complete annulus
        tail = np.arange(max(good[0], int(good[-1] * 0.7)), good[-1] + 1)
        rt = (tail + 0.5) / nbin * rfull
        A = np.polyfit(np.log(rt), np.log(np.maximum(arr[tail], 1e-12)), 1)
        ext = np.arange(good[-1] + 1, nbin)
        if len(ext):
            arr[ext] = np.exp(A[1] + A[0] * np.log((ext + 0.5) / nbin * rfull))
    print(f"    annuli measured to {rmax:.0f} px "
          f"({good[-1]}/{nbin} bins), extrapolated beyond")
    return mu, sd, idx, rmax


def main(argv):
    args = [a for a in argv if not a.startswith("-")]
    if not args:
        raise SystemExit("  usage: 05_enhance.py <linear.fit> [options]")
    src = Path(args[0]).resolve()
    if not src.exists():
        raise SystemExit(f"  no such file: {src}")
    p = parse(argv)
    method = argv[argv.index("--method") + 1] if "--method" in argv else "nrgf"
    if method not in ("nrgf", "pellett", "ls"):
        raise SystemExit(f"  --method must be nrgf, pellett or ls (got {method!r})")

    data, hdr = fitsio.read(src)
    data = data.astype(np.float32)
    lum = data.mean(axis=0)
    med = float(np.median(lum[lum > 0]))
    if med > 0.02:
        print(f"  WARNING: median {med:.4f} looks STRETCHED, not linear. "
              f"NRGF statistics assume linear data.")

    p["cx"], p["cy"], p["rdisc"] = fit_disc(lum, p, src)
    h, w = lum.shape
    yy, xx = np.mgrid[0:h, 0:w]
    rad = np.hypot(yy - p["cy"], xx - p["cx"]).astype(np.float32)

    # pass 1: radial statistics on the raw data, only to define mu(r) so the
    # corona can be subtracted before the gradient is fitted
    mu, sd, idx, rmax = radial_stats(lum, rad, p["rdisc"], p)
    surface, span = remove_background(lum, rad, mu[idx], rmax, p)
    if span:
        data = data - surface[None]
        lum = data.mean(axis=0)
        # pass 2: the statistics that actually drive the filter, now measured
        # on data whose frame-wide gradient has been removed
        mu, sd, idx, rmax = radial_stats(lum, rad, p["rdisc"], p)

    if method == "nrgf":
        MU, SD = mu[idx], np.maximum(sd[idx], 1e-9)
        field = np.clip((lum - MU) / SD, -p["clip"], p["clip"])
    elif method == "ls":
        field = np.clip(larson_sekanina_field(lum, p["cx"], p["cy"], p),
                        -p["clip"], p["clip"])
    else:
        field = np.clip(pellett_field(lum, p["cx"], p["cy"], p),
                        -p["clip"], p["clip"])
    print(f"  method: {method}")

    # taper to no correction where the annulus was never complete
    ramp = np.clip((rmax - rad) / (0.12 * rmax), 0, 1).astype(np.float32)
    inside = rad < p["rdisc"] * p["rmin"]
    ramp[inside] = 0.0
    field = field * ramp

    g1 = np.exp(p["blend"] * np.tanh(np.percentile(field, 1) / p["soft"]))
    g99 = np.exp(p["blend"] * np.tanh(np.percentile(field, 99) / p["soft"]))
    print(f"    field: {np.percentile(field,1):+.2f} to {np.percentile(field,99):+.2f} "
          f"sigma (1st-99th pct)")
    print(f"    gain:  x{g1:.2f} to x{g99:.2f}   (bounded by x{np.exp(-p['blend']):.2f}"
          f" .. x{np.exp(p['blend']):.2f})")
    if "--report" in argv:
        return 0

    # Multiply by a bounded, strictly positive gain.
    #
    #     gain = exp( blend * tanh(field / soft) )
    #
    # The earlier form, data * (1 + blend*field), was linear in a SIGNED field:
    # at blend 0.7 anything more than 1.4 sigma below its annulus mean went
    # negative and clipped to black, which killed real but faint structure in
    # the lower left rather than merely dimming it.
    #
    # exp() cannot go negative. tanh() saturates, so a 6 sigma excursion is not
    # 6x the correction of a 1 sigma one -- it is barely more. And working in
    # log space makes it symmetric: +1 sigma brightens by exactly the factor
    # that -1 sigma darkens by. Maximum effect is exp(+/-blend), so blend 0.5
    # can brighten or darken by at most 1.65x.
    gain = np.exp(p["blend"] * np.tanh(field / max(p["soft"], 1e-6)))
    out = (data * gain[None]).astype(np.float32)

    # Mask the lunar disc. The rungs disagree about where the limb is -- glare
    # shrinks the apparent disc by 17 px across the ladder and it is ~1%
    # elliptical -- so the merged edge is a blend of five boundaries and shows
    # as a rim of junk once detail is enhanced. Pellett's recipe says it
    # plainly: "add a black disk to mask misalignments." Slightly inside the
    # fitted radius, to leave the chromosphere visible.
    if p["mask_disc"]:
        out[:, rad < p["rdisc"] * constants.MASK_FRACTION] = 0.0   # D06
    lo, hi = float(out.min()), float(np.percentile(out[out > 0], 99.99))
    out = np.clip(out / hi * 0.9, 0, 1).astype(np.float32)

    # Name from the parameters that were actually varied, so a directory of
    # outputs is readable without opening every sidecar. --tag overrides.
    if p["tag"]:
        name = f"{method}_{p['tag']}"
    else:
        # values scaled to integers -- a literal "0.5" in a filename breaks
        # Path.stem, which would truncate at the dot
        bits = [f"b{p['blend'] * 100:.0f}"]          # blend 0.5 -> b50
        if method in ("pellett", "ls"):
            bits.insert(0, f"a{p['angle']:.0f}")     # angle 12  -> a12
        if p["bg_order"] != 1:
            bits.append(f"bg{int(p['bg_order'])}")
        if p["soft"] != 2.0:
            bits.append(f"s{p['soft'] * 10:.0f}")
        name = f"{method}_" + "_".join(bits)
    # One directory per source image, so a sweep over one merge stays together
    # and enhancing a rung stack needs no special case -- the source stem is the
    # directory either way.
    outdir = DEST / src.stem
    dst = outdir / f"{name}.fit"
    outdir.mkdir(parents=True, exist_ok=True)
    fitsio.write(dst, out)
    dst.with_suffix(".params.txt").write_text(
        f"source = {src}\n" + "\n".join(f"{k} = {v}" for k, v in p.items()) + "\n")
    if "--raw-field" in argv:
        fitsio.write(outdir / f"{name}_field.fit", np.repeat(field[None], 3, axis=0))
    print(f"\n  -> {dst.name}   range [{out.min():.4g}, {out.max():.4g}]")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
