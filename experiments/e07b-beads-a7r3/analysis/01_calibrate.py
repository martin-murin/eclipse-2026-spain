#!/usr/bin/env python3
"""Calibrate the 37 bead frames. That is the whole pipeline for now.

    python3 analysis/01_calibrate.py            build the master, calibrate
    python3 analysis/01_calibrate.py --masters  build the master bias only

Writes out/masters/master_bias.fit and out/calibrated/<name>.fit -- linear,
32-bit, debayered, one per light. Nothing is stacked and nothing is aligned.

WHY NO DARK

  There isn't one. The run is 1/4000 s, where dark current contributes far less
  than the read noise the bias already carries, so a bias subtraction is the
  correct calibration rather than a compromise. e07a needed darks because its
  ladder reaches 1 s.

  A consequence worth knowing: cosmetic correction cannot key off a dark here
  (`-cc=dark` needs one), so hot pixels are not repaired. With 37 frames of the
  same scene they are easy to spot by eye -- they do not move.

WHY THE FLAT COMES FROM e07a

  Same body, same lens, same f/8 at 500 mm, and no second set was shot. A flat
  maps the optics, so it transfers as long as the optical configuration does,
  and both manifests record that it did. The flat's own ISO is irrelevant: it is
  normalised to its mean before division.

WHY NOTHING IS STACKED

  The subject changes in every frame. 37 frames span 8 s across C3, so the beads
  are forming, shrinking and merging throughout -- averaging them would average
  away the thing being photographed. Any stacking here has to be of a chosen
  subset, decided by eye, and that is a later step.
"""
import shutil
import sys
from pathlib import Path

import frames
import siril

REJECT = "rej 3 3"


def build_master_bias():
    files = frames.select(frame_type="bias")
    if not files:
        raise SystemExit("  no bias frames in the manifest")
    work = frames.SCRATCH / "bias"
    dest = frames.MASTERS / "master_bias.fit"
    if dest.exists():
        print(f"  master bias exists: {dest.name}  (delete to rebuild)")
        return dest
    print(f"  building master bias from {len(files)} frames")
    siril.link_tree(files, work / "bias")
    out = siril.run(["set32bits", "setext fit", "cd bias",
                     "convert bias -out=../proc", "cd ../proc",
                     f"stack bias {REJECT} -nonorm -out=master_bias"],
                    cwd=work, log="master_bias.log")
    siril.expect_stacked(out, len(files))
    frames.MASTERS.mkdir(parents=True, exist_ok=True)
    shutil.move(str(work / "proc" / "master_bias.fit"), dest)
    print(f"    -> {dest}")
    return dest


def calibrate(bias):
    lights = frames.select(frame_type="light")
    flat = frames.E07A_MASTERS / "master_flat.fit"
    if not flat.exists():
        raise SystemExit(f"  {flat} missing -- build e07a's masters first")
    work = frames.SCRATCH / "lights"
    print(f"  calibrating {len(lights)} lights")
    print(f"    bias {bias.name}   flat {flat}  (from e07a)")
    siril.link_tree(lights, work / "lights")
    siril.run(["set32bits", "setext fit", "cd lights",
               "convert light -out=../proc", "cd ../proc",
               f"calibrate light -bias={bias} -flat={flat} "
               f"-cfa -equalize_cfa -debayer"],
              cwd=work, log="calibrate.log")
    made = sorted((work / "proc").glob("pp_light_*.fit"))
    if len(made) != len(lights):
        raise AssertionError(f"{len(lights)} lights but {len(made)} calibrated")

    # Siril numbers its output by position in the sequence, which loses the
    # frame identity. The beads change shot to shot, so which frame is which is
    # the one thing that must survive: rename back to the original stems.
    frames.CALIBRATED.mkdir(parents=True, exist_ok=True)
    for src, orig in zip(made, lights):
        shutil.move(str(src), frames.CALIBRATED / f"{orig.stem}.fit")
    print(f"    -> {frames.CALIBRATED}  ({len(lights)} files)")


def main(argv):
    print(f"  siril: {siril.version()}")
    frames.describe()
    bias = build_master_bias()
    if "--masters" in argv:
        return 0
    calibrate(bias)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
