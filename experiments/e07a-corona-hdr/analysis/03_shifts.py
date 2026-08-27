#!/usr/bin/env python3
"""Measure the cross-rung alignment once and cache it as shifts.json.

    python3 analysis/03_shifts.py              measure and write
    python3 analysis/03_shifts.py --check      compare against Siril's r_ files
    python3 analysis/03_shifts.py --ref ev+00  reference rung

The five rung stacks each came out of their own Siril session, registered to
their own reference frame, so they do not agree with each other -- by up to
22 px here. This measures that disagreement so the merge can correct it in
memory, which removes the manual Siril cross-registration step and the 2.5 GB
of aligned FITS it produced.

WHY CROSS-CORRELATION, NOT PHASE CORRELATION

  Siril's `register` matches stars and a totality frame has none, so it aborts.
  Its Image Pattern Alignment works but is GUI-only. The documentation says it
  is "a simple registration by translation method using cross correlation in
  the spatial domain" -- and that wording turned out to matter.

  Phase correlation whitens the spectrum: it divides by magnitude, so every
  frequency counts equally, noise included. On the two brightest rungs that was
  enough to pick the wrong peak -- fitted disc centres came out 17 px apart
  against Siril's 3 px, and masking the disc or shrinking the window changed
  nothing, because the region was never the problem.

  Plain cross-correlation weights by actual signal power, so the bright corona
  structure dominates. It reproduces Siril to within 1 px on every rung.

THE SELECTION

  A rectangle of half the width and half the height, centred -- a quarter of
  the frame area. That is what was drawn by hand in the GUI, and it is
  defensible for any centred eclipse framing: enough corona to correlate on,
  no frame edges.

TRUST

  Two checks, because a confident wrong number here is silent:

    the self-test   displace by a known amount, measure, correct, compare.
                    A round trip -- measuring alone would not catch a sign
                    error in the application, and once did not.
    --from-siril    recover what Siril's manual registration applied. An
                    independent second opinion, not the only source.

The output is five integer pairs. Small, readable, diffable, and editable by
hand if a measurement ever looks wrong.
"""
import json
import sys

from pathlib import Path
import numpy as np

import align
import constants
import fitsio
import frames

INPUTS = frames.STACKS
SHIFTS = frames.SHIFTS
ORDER = list(constants.RUNGS)          # generated from the claim registry
CROP = 1024        # only used by the --from-siril recovery




def phase_shift(a, b):
    """Whitened correlation. Kept only for --from-siril, where it recovers an
    already-applied whole-pixel shift exactly and the weighting cannot matter."""
    F = np.fft.rfft2(a) * np.conj(np.fft.rfft2(b))
    F /= np.abs(F) + 1e-9
    c = np.fft.irfft2(F, s=a.shape)
    dy, dx = np.unravel_index(np.argmax(c), c.shape)
    if dy > a.shape[0] // 2:
        dy -= a.shape[0]
    if dx > a.shape[1] // 2:
        dx -= a.shape[1]
    return -int(dy), -int(dx)



def window(ref):
    s = ref[::16, ::16]
    cy, cx = (int(v) * 16 for v in np.unravel_index(np.argmax(s), s.shape))
    cy = int(np.clip(cy, CROP, ref.shape[0] - CROP))
    cx = int(np.clip(cx, CROP, ref.shape[1] - CROP))
    return (slice(cy - CROP, cy + CROP), slice(cx - CROP, cx + CROP))


def self_test(ref, sl):
    """Displace by a known amount, measure, correct, compare. Round trip --
    measuring alone would not catch a sign error in the application."""
    A = align.prep(ref, sl)
    for truth in ((7, -13), (-21, 4)):
        d = align.move(ref, *truth)
        got = align.xcorr_shift(A, align.prep(d, sl))
        if got != (-truth[0], -truth[1]):
            raise AssertionError(f"self-test: displaced {truth}, measured {got}")
        r = align.move(d, *got)
        m = 100
        if np.abs(r[m:-m, m:-m] - ref[m:-m, m:-m]).mean() > 1e-6 * max(
                np.abs(ref[m:-m, m:-m]).mean(), 1e-9):
            raise AssertionError(f"self-test: {got} did not restore the frame")


def adopt_from_siril(argv):
    """Read the shifts Siril's pattern alignment applied, and cache them.

    Measuring the shifts ourselves does not work here. Two attempts -- phase
    correlation on the full window, and on a corona annulus -- both put ev+03
    and ev+06 badly wrong (17 px spread in fitted disc centres, against 3 px
    for Siril). The reason is physical: the Moon moves relative to the corona,
    and the rungs were stacked from DIFFERENT bursts, so no single translation
    aligns both. Correlation finds the corona answer; the disc fit measures the
    moon answer; they disagree because the data disagrees.

    Siril did better because a human drew a selection, which is a decision
    about what to align on. That is not reproducible from the pixels alone --
    so we take its answer rather than pretend to derive one.

    The shift is recovered by correlating each aligned output against its own
    input, which is exact for a whole-pixel translation.
    """
    align = frames.OUT / "hdr-merge" / "align"
    out = {}
    print("  recovering the shifts Siril applied\n")
    print(f"  {'rung':7} {'dy':>5} {'dx':>5}   from")
    for i, r in enumerate(ORDER, 1):
        src = INPUTS / f"{r}.fit"
        reg = align / f"r_light_{i:05d}.fit"
        if not reg.exists():
            raise SystemExit(f"  missing {reg} -- do the Siril registration first")
        a = fitsio.read(src)[0].mean(axis=0).astype(np.float32)
        b = fitsio.read(reg)[0].mean(axis=0).astype(np.float32)
        sl = window(b)
        dy, dx = phase_shift(align.prep(b, sl), align.prep(a, sl))
        out[r] = [dy, dx]
        print(f"  {r:7} {dy:+5d} {dx:+5d}   {reg.name}")

    SHIFTS.parent.mkdir(parents=True, exist_ok=True)
    SHIFTS.write_text(json.dumps(
        {"source": "siril image pattern alignment (manual selection)",
         "recovered_by": "phase correlation of each r_light_ against its input",
         "shifts_dy_dx": out}, indent=2) + "\n")
    print(f"\n  -> {SHIFTS}")
    return 0


def main(argv):
    if "--from-siril" in argv:
        return adopt_from_siril(argv)
    # --inputs/--shifts make this usable on any set of five rung images, not
    # only the stacks: a single burst calibrated frame-by-frame is the same
    # problem, and burst 1 has to be aligned on its own because it was taken
    # 68 s before the last burst and the Moon has moved since (F03).
    global INPUTS, SHIFTS
    if "--inputs" in argv:
        INPUTS = Path(argv[argv.index("--inputs") + 1]).resolve()
    if "--shifts" in argv:
        SHIFTS = Path(argv[argv.index("--shifts") + 1]).resolve()
    ref_name = argv[argv.index("--ref") + 1] if "--ref" in argv else "ev+00"
    src = {r: INPUTS / f"{r}.fit" for r in ORDER}
    missing = [r for r in ORDER if not src[r].exists()]
    if missing:
        raise SystemExit(f"  missing {missing} in {INPUTS}")

    ref = fitsio.read(src[ref_name])[0].mean(axis=0).astype(np.float32)
    sl = align.selection(ref.shape)
    self_test(ref, sl)
    print(f"  self-test passed   reference = {ref_name}")
    print(f"  selection {sl[1].stop-sl[1].start}x{sl[0].stop-sl[0].start} centred "
          f"(quarter of the frame area)\n")
    A = align.prep(ref, sl)

    out = {}
    print(f"  {'rung':7} {'dy':>5} {'dx':>5}   {'residual before':>15} {'after':>10}")
    for r in ORDER:
        g = fitsio.read(src[r])[0].mean(axis=0).astype(np.float32)
        dy, dx = align.xcorr_shift(A, align.prep(g, sl))
        before = float(np.abs(align.prep(g, sl) - A).mean())
        after = float(np.abs(align.prep(align.move(g, dy, dx), sl) - A).mean())
        # With a fixed annulus mask this residual is only indicative: shifting
        # the image changes which content falls under the mask, so before and
        # after are not strictly comparable. Reported, not asserted -- the
        # decisive check is --check, which compares fitted disc centres and
        # knows nothing about correlation.
        if (dy, dx) != (0, 0) and after >= before:
            raise AssertionError(f"{r}: shift {(dy,dx)} does not improve the match")
        flag = ""
        out[r] = [dy, dx]
        print(f"  {r:7} {dy:+5d} {dx:+5d}   {before:15.6f} {after:10.6f}{flag}")

    if "--check" in argv:
        return check(out)

    SHIFTS.parent.mkdir(parents=True, exist_ok=True)
    SHIFTS.write_text(json.dumps(
        {"source": "cross-correlation, centred quarter-frame selection",
         "reference": ref_name, "shifts_dy_dx": out}, indent=2) + "\n")
    print(f"\n  -> {SHIFTS}")
    return 0


def check(mine):
    """Compare against the r_light_ files Siril produced by hand."""
    align = frames.OUT / "hdr-merge" / "align"
    print("\n  comparing with Siril's manual registration")
    print(f"  {'rung':7} {'python dy,dx':>14} {'siril dy,dx':>14} {'difference':>12}")
    worst = 0.0
    for i, r in enumerate(ORDER, 1):
        s = align / f"r_light_{i:05d}.fit"
        if not s.exists():
            print(f"  {r:7} (no {s.name})"); continue
        a = fitsio.read(INPUTS / f"{r}.fit")[0].mean(axis=0).astype(np.float32)
        b = fitsio.read(s)[0].mean(axis=0).astype(np.float32)
        sl = window(b)
        # what shift did Siril apply? measure the original against its output
        dy, dx = phase_shift(align.prep(b, sl), align.prep(a, sl))
        # phase_shift(siril_output, original) already IS the shift Siril
        # applied; negating it double-counted and made agreement look like
        # near-exact disagreement (9,-14) vs (-9,13).
        sd = (dy, dx)
        md = tuple(mine[r])
        d = ((md[0] - sd[0]) ** 2 + (md[1] - sd[1]) ** 2) ** 0.5
        worst = max(worst, d)
        print(f"  {r:7} {str(tuple(md)):>14} {str(sd):>14} {d:12.1f} px")
    print(f"\n  largest disagreement: {worst:.1f} px")
    print("  the two methods agree" if worst <= 3 else
          "  DISAGREEMENT -- do not replace Siril's registration on this evidence")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
