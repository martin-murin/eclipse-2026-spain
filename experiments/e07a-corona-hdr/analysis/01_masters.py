#!/usr/bin/env python3
"""Build the calibration masters. Runs once; everything else depends on it.

    python3 analysis/01_masters.py

WHAT GETS BUILT, AND WHY EACH ONE

  master flat-dark   The flats have their own dark, because a dark is only
                     valid at the exposure it was shot at. The flats are 1/80,
                     the lights are anything from 1/4000 to 1s -- so the lights'
                     darks are useless for the flats and vice versa.

  master flat        Calibrated by the flat-dark, then stacked with
                     multiplicative normalisation (a flat is a ratio, so its
                     frames are combined by scaling, not by adding).

  master dark x5     One per bracket rung. This is the unusual part, and it
                     follows directly from bracketing: dark current accumulates
                     with time, so the 1s rung needs a 1s dark and the 1/4000
                     rung needs a 1/4000 dark. The camera shot the darks with
                     the same 5-rung bracket, so they pair exactly.

  master bias        Built, but NOT used downstream -- see below.

WHY THE BIAS IS UNUSED

  A bias frame captures the sensor's read offset. That offset is already
  present inside every dark and every flat-dark, both of which were shot at
  matched exposures. Subtracting a matched dark therefore removes the bias
  along with the dark current. The master is built anyway because the frames
  exist and it costs seconds -- but it is deliberately not passed to
  `calibrate`. It would only earn its place if we needed dark scaling, which
  matched darks make unnecessary.
"""
import shutil
import sys

import constants
import frames
import siril

# Winsorized sigma clipping, low 3 / high 3 -- Siril's default, adopted rather
# than chosen. D03 records that, and is where the value lives.
REJECT = constants.REJECT


def stack_simple(name, files, out_name, expect):
    """Convert a set of raw frames and stack them with no calibration.

    Used for anything that is itself a calibration frame: darks, flat-darks,
    bias. `-nonorm` because these are absolute signal levels, not brightness
    measurements to be matched between frames.
    """
    print(f"\n  {out_name}  ({len(files)} frames)")
    siril.link_tree(files, frames.SCRATCH / name)
    out = siril.run([
        "set32bits",
        "setext fit",
        f"cd {name}",
        f"convert {name} -out=../{name}_proc",
        f"cd ../{name}_proc",
        f"stack {name} {REJECT} -nonorm -out={out_name}",
    ], cwd=frames.SCRATCH, log=f"{out_name}.log")
    siril.expect_stacked(out, expect)
    return frames.SCRATCH / f"{name}_proc" / f"{out_name}.fit"


def build_flat(flat_dark_master):
    """Calibrate the flats with the flat-dark, then stack multiplicatively."""
    files = frames.select(frame_type="flat")
    print(f"\n  master_flat  ({len(files)} frames)")
    siril.link_tree(files, frames.SCRATCH / "flat")
    out = siril.run([
        "set32bits",
        "setext fit",
        "cd flat",
        "convert flat -out=../flat_proc",
        "cd ../flat_proc",
        f"calibrate flat -dark={flat_dark_master}",
        f"stack pp_flat {REJECT} -norm=mul -out=master_flat",
    ], cwd=frames.SCRATCH, log="master_flat.log")
    siril.expect_stacked(out, len(files))
    return frames.SCRATCH / "flat_proc" / "master_flat.fit"


def main():
    print(f"  siril: {siril.version()}")
    print(f"  data:  {frames.DATA}")
    frames.describe()
    frames.MASTERS.mkdir(parents=True, exist_ok=True)

    produced = {}

    # 1. flat-dark, then 2. flat (which needs it)
    fd = stack_simple("flatdark", frames.select(frame_type="flat_dark"),
                      "master_flatdark", 28)
    produced["master_flatdark"] = fd
    produced["master_flat"] = build_flat(fd)

    # 3. one dark per rung
    for ev, shutter in frames.RUNGS:
        name = frames.rung_name(ev)
        files = frames.select(frame_type="dark", ev_offset=ev)
        produced[f"master_dark_{name}"] = stack_simple(
            f"dark_{name}", files, f"master_dark_{name}", len(files))

    # 4. bias -- built for completeness, not used by calibrate (see docstring)
    bias = frames.select(frame_type="bias")
    produced["master_bias"] = stack_simple("bias", bias, "master_bias", len(bias))

    print("\n  masters ->", frames.MASTERS)
    for name, path in sorted(produced.items()):
        dest = frames.MASTERS / f"{name}.fit"
        shutil.move(str(path), dest)
        print(f"    {dest.name:28} {dest.stat().st_size/1e6:8.1f} MB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
