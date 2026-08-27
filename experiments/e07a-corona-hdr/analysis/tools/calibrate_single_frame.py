#!/usr/bin/env python3
"""Calibrate ONE light frame and write a viewable JPEG beside it.

    python3 analysis/tools/calibrate_single_frame.py DSC07199        by frame name
    python3 analysis/tools/calibrate_single_frame.py ev+00 3         by rung and position
    python3 analysis/tools/calibrate_single_frame.py DSC07199 --no-flat
    python3 analysis/tools/calibrate_single_frame.py DSC07199 --lo 0.0003 --mid 0.05
    python3 analysis/tools/calibrate_single_frame.py DSC07199 --size 4000

Writes out/single/<name>_cal.fit and <name>_cal.jpg — the FITS and the picture
made from it, side by side, so there is never a question of which produced which.

WHAT THIS IS FOR

  No registration, no stacking, no averaging: one raw frame with the dark
  subtracted and the flat divided. That makes it the tool for questions of the
  form "is this in the data, or did processing put it there?" — because at this
  point almost nothing has been done to the frame.

  --no-flat is the other half of that. If an artefact is present with the flat
  and absent without it, the flat is responsible. If it survives both, it was
  in the raw file.

  It uses Siril's `calibrate_single`, so unlike the sequence-based path it
  genuinely operates on one image and needs no companions.

STRETCH

  Autostretch by default, which is fine for looking. Pass --lo and --mid to
  apply a specific midtone transfer instead — useful when comparing two frames,
  since autostretch adapts to each image and would hide the difference you are
  trying to see.
"""
import shutil
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import frames
import siril

OUT = frames.OUT / "single"


def find(args):
    """Resolve either a frame name fragment, or a rung plus a 1-based index.

    Excluded frames ARE selectable here, and deliberately. `exclude` means "keep
    this out of the stack", which is a statement about averaging, not about the
    frame being unfit to look at. An excluded frame is often exactly the one
    worth inspecting -- burst 1 is excluded from the corona stacks precisely
    because it still holds the diamond ring, which makes it the best frame in
    the set for that subject rather than the worst.
    """
    rows = frames.select_rows(frame_type="light", include_excluded=True)
    if len(args) >= 2 and args[0].startswith("ev"):
        rung, idx = args[0], int(args[1])
        ev = next((e for e, _ in frames.RUNGS if frames.rung_name(e) == rung), None)
        if ev is None:
            raise SystemExit(f"  unknown rung {rung}")
        sel = frames.select_rows(frame_type="light", ev_offset=ev,
                                 include_excluded=True)
        if not 1 <= idx <= len(sel):
            raise SystemExit(f"  {rung} has {len(sel)} frames, asked for {idx}")
        return sel[idx - 1]
    if args:
        hits = [(p, r) for p, r in rows if args[0].lower() in p.stem.lower()]
        if len(hits) == 1:
            return hits[0]
        if not hits:
            raise SystemExit(f"  no light frame matches '{args[0]}'")
        raise SystemExit(f"  '{args[0]}' matches {len(hits)}: "
                         f"{[p.stem for p, _ in hits[:6]]}")
    return rows[0]


def main(argv):
    def opt(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default

    lo, mid = opt("--lo"), opt("--mid")
    size = opt("--size")
    use_flat = "--no-flat" not in argv
    skip = {"--lo", "--mid", "--size"}
    args = [a for i, a in enumerate(argv)
            if not a.startswith("-") and (i == 0 or argv[i - 1] not in skip)]

    path, row = find(args)
    rung = frames.rung_name(row["ev_offset"])
    dark = frames.MASTERS / f"master_dark_{rung}.fit"
    flat = frames.MASTERS / "master_flat.fit"
    if not dark.exists():
        raise SystemExit(f"  {dark} missing — run 01_masters.py")

    OUT.mkdir(parents=True, exist_ok=True)
    tag = f"{path.stem}_{rung}" + ("" if use_flat else "_noflat")

    opts = f"-dark={dark} -cc=dark -cfa -debayer"
    if use_flat:
        opts = f"-dark={dark} -flat={flat} -cc=dark -cfa -equalize_cfa -debayer"

    print(f"  {path.name}   {rung}  {row['shutter']}  burst {row['burst'] or '?'}")
    print(f"  dark: {dark.name}   flat: {flat.name if use_flat else 'NONE'}")

    # calibrate_single takes a FITS, not a raw file, so convert first. The
    # conversion is CFA -- demosaic happens inside calibrate, after the dark
    # and flat have been applied to the sensor's own pixels.
    work = frames.SCRATCH / f"single_{path.stem}"
    siril.link_tree([path], work / "in")
    siril.run(["set32bits", "setext fit", "cd in",
               "convert one -out=../conv"], cwd=work, quiet=True)
    converted = next((work / "conv").glob("one_*.fit"))

    siril.run(["set32bits", "setext fit",
               f"calibrate_single {converted} {opts} -prefix=cal_"],
              cwd=work, quiet=True)

    # calibrate_single writes relative to Siril's working directory, not
    # beside the input file.
    produced = work / f"cal_{converted.stem}.fit"
    dest = OUT / f"{tag}_cal.fit"
    if not produced.exists():
        raise SystemExit(f"  expected {produced}, not found")
    produced.replace(dest)
    shutil.rmtree(work, ignore_errors=True)

    render = [f"load {dest}"]
    render += [f"mtf {lo} {mid} 1.0"] if (lo and mid) else ["autostretch"]
    render += ["rmgreen"]
    if size:
        render.append(f"resample -width={size}")
    render.append(f"savejpg {OUT / (tag + '_cal')} 92")
    siril.run(render, cwd=OUT, quiet=True)

    jpg = OUT / f"{tag}_cal.jpg"
    print(f"  -> {dest.name}  ({dest.stat().st_size/1e6:.0f} MB)")
    print(f"  -> {jpg.name}   ({jpg.stat().st_size/1e6:.1f} MB)"
          f"   stretch={'mtf '+lo+' '+mid if (lo and mid) else 'autostretch'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
