#!/usr/bin/env python3
"""Calibrate, align and stack one rung end to end. No GUI.

    python3 analysis/02_stack.py                 all five rungs
    python3 analysis/02_stack.py ev+00           one
    python3 analysis/02_stack.py --keep          keep the scratch frames

Writes out/stack-<rung>/<rung>_linear.fit -- linear, 32-bit, colour, ready for
03_shifts.py and 04_merge.py.

WHAT REPLACED THE MANUAL STEP

  Frames within a rung drift by up to ~180 px across the 72 s run, and Siril
  cannot register them from a script: star alignment aborts on a starless
  field, and Image Pattern Alignment needs a mouse selection.

  The same cross-correlation that reproduced Siril's cross-rung registration to
  1 px does this too. It correlates a centred rectangle covering a quarter of
  the frame -- enough corona to lock onto, no frame edges. NOT phase
  correlation: whitening the spectrum weights noise equally with signal and
  picks the wrong peak on bright frames.

  Frames excluded in MANIFEST.csv never enter. That is the only judgement in
  the process, and it stays yours.

WHAT STAYS IN SIRIL

  Conversion, calibration and stacking, all through siril-cli. Siril is better
  at those than anything written here, and they need no selection.
"""
import json
import shutil
import sys

import numpy as np

import align
import fitsio
import frames
import constants
import siril

DEST_ROOT = frames.OUT
REJECT = constants.REJECT          # see D03

# -nonorm, NOT -norm=addscale. Normalisation rescales the frames of a sequence
# to its reference frame, so each rung ends up on its own arbitrary scale --
# measured here as a 65% swing between normalisation modes on ev+06 alone.
# That destroys the exposure ratios between rungs, which is the whole basis of
# the merge. It is the same error as -output_norm, one level down.






def calibrate(ev, work):
    """convert + calibrate this rung's included lights, via siril-cli."""
    rung = frames.rung_name(ev)
    lights = frames.select(frame_type="light", ev_offset=ev)
    dark = frames.MASTERS / f"master_dark_{rung}.fit"
    flat = frames.MASTERS / "master_flat.fit"
    for m in (dark, flat):
        if not m.exists():
            raise SystemExit(f"  {m} missing -- run 01_masters.py")
    siril.link_tree(lights, work / "lights")
    siril.run(["set32bits", "setext fit", "cd lights",
               "convert light -out=../proc", "cd ../proc",
               f"calibrate light -dark={dark} -flat={flat} "
               f"-cc=dark -cfa -equalize_cfa -debayer"],
              cwd=work, log=f"{rung}-calibrate.log")
    out = sorted((work / "proc").glob("pp_light_*.fit"))
    if len(out) != len(lights):
        raise AssertionError(f"{rung}: {len(lights)} lights but {len(out)} calibrated")
    return out


def reference_index(ev, files):
    """Which frame to align against.

    Prefers the frame marked reference=true in MANIFEST.csv. That choice was made by eye -- picking a sharp, representative
    frame -- and a soft reference degrades every other frame's match to it.
    Falls back to the middle of the sequence when no manual choice exists.
    """
    want = frames.reference(ev)
    if want is not None:
        names = [p.name for p in frames.select(frame_type="light", ev_offset=ev)]
        if want.name in names:
            return names.index(want.name), want.name
    return len(files) // 2, None


def align_and_stack(rung, files, work, dest, ref_i=None):
    """Measure shifts against the reference frame, apply, stack in Siril."""
    if ref_i is None:
        ref_i = len(files) // 2
    ref = fitsio.read(files[ref_i])[0].mean(axis=0).astype(np.float32)
    sl = align.selection(ref.shape)
    A = align.prep(ref, sl)

    shifts = []
    for f in files:
        g = fitsio.read(f)[0].mean(axis=0).astype(np.float32)
        shifts.append(align.xcorr_shift(A, align.prep(g, sl)))
    worst = max((dy * dy + dx * dx) ** 0.5 for dy, dx in shifts)
    print(f"    drift up to {worst:.0f} px   reference = frame {ref_i+1}")

    # residual check on the frame that moved most -- a shift that does not
    # reduce the difference is not a shift, and stacking on it would be worse
    # than not aligning at all
    k = int(np.argmax([dy * dy + dx * dx for dy, dx in shifts]))
    g = fitsio.read(files[k])[0].mean(axis=0).astype(np.float32)
    before = float(np.abs(align.prep(g, sl) - A).mean())
    after = float(np.abs(align.prep(align.move(g, *shifts[k]), sl) - A).mean())
    if shifts[k] != (0, 0) and after >= before:
        raise AssertionError(f"{rung}: alignment does not improve the match "
                             f"({before:.6f} -> {after:.6f})")
    print(f"    residual {before:.6f} -> {after:.6f}  ({100*(1-after/before):.0f}% better)")

    reg = work / "reg"
    reg.mkdir(exist_ok=True)
    for i, (f, s) in enumerate(zip(files, shifts), 1):
        fitsio.write(reg / f"reg_{i:05d}.fit", align.move(fitsio.read(f)[0].astype(np.float32), *s))

    out = siril.run(["set32bits", "setext fit", "cd reg",
                     f"stack reg {REJECT} -nonorm -out={rung}"],
                    cwd=work, log=f"{rung}-stack.log")
    siril.expect_stacked(out, len(files))
    dest.mkdir(parents=True, exist_ok=True)
    shutil.move(str(reg / f"{rung}.fit"), dest / f"{rung}_linear.fit")
    return shifts


def main(argv):
    keep = "--keep" in argv
    wanted = [a for a in argv if not a.startswith("-")]
    rungs = [(ev, sh) for ev, sh in frames.RUNGS
             if not wanted or frames.rung_name(ev) in wanted]
    if not rungs:
        raise SystemExit(f"  no rung matches {wanted}")

    print(f"  siril: {siril.version()}")
    allshifts = {}
    for ev, shutter in rungs:
        rung = frames.rung_name(ev)
        n = len(frames.select(frame_type="light", ev_offset=ev))
        print(f"\n  {rung}  {shutter}  {n} lights (after manifest exclusions)")
        work = frames.SCRATCH / f"auto_{rung}"
        shutil.rmtree(work, ignore_errors=True)
        work.mkdir(parents=True)
        files = calibrate(ev, work)
        ref_i, ref_name = reference_index(ev, files)
        if ref_name:
            print(f"    reference: {ref_name} (chosen by hand in Siril)")
        dest = DEST_ROOT / f"stack-{rung}"
        allshifts[rung] = align_and_stack(rung, files, work, dest, ref_i)
        print(f"    -> {dest / (rung + '_linear.fit')}")
        if not keep:
            shutil.rmtree(work, ignore_errors=True)

    (DEST_ROOT / "stack-shifts.json").write_text(json.dumps(
        {"within_rung_shifts_dy_dx": {k: [list(s) for s in v]
                                      for k, v in allshifts.items()}}, indent=2) + "\n")
    print(f"\n  per-frame shifts -> {DEST_ROOT / 'stack-shifts.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
