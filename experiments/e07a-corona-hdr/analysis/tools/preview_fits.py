#!/usr/bin/env python3
"""Write a JPEG beside every FITS in a folder, so the whole tree is browsable.

    python3 analysis/tools/preview_fits.py out/manual-stack-ev+00
    python3 analysis/tools/preview_fits.py <dir> --size 3000
    python3 analysis/tools/preview_fits.py <dir> --force      redo existing JPEGs

Each `foo.fit` gets a `foo.jpg` next to it. Same stem, same folder — so which
picture came from which file is never in question, and comparing frame to
frame, or a frame against its stack, is just opening a folder.

LINEAR vs ALREADY-STRETCHED

  A linear file has to be stretched to be visible at all; an already-stretched
  one must NOT be stretched again or it turns to mush. So each file is
  classified before rendering.

  The classification is by pixel statistics, not by the FITS HISTORY. That is
  deliberate: Siril records a HISTORY card when you stretch a single image, but
  NOT when you stretch a sequence -- so a folder of sequence-stretched frames
  looks untouched in its headers while being 150x brighter in its pixels. The
  median is unambiguous where the header is silent.

  Linear corona data sits near zero (medians around 1e-4). Anything with a
  median above LINEAR_MAX has been stretched already.

The JPEG is only a view. Nothing here modifies a FITS.
"""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))
from pathlib import Path

import fitsio
import frames
import siril

LINEAR_MAX = 0.012          # normalised median above this => already stretched


def classify(path):
    """linear (needs an autostretch to be visible) vs already stretched.

    The median must be normalised first: 32-bit float FITS runs [0,1] but
    16-bit runs 0..65535, so a raw conversion sitting on the sensor's ~519 ADU
    black pedestal looks enormous next to a float threshold. Comparing raw
    medians misclassified every converted frame as already-stretched.

    After normalising, this dataset separates cleanly:

        calibrated, linear      ~0.0001
        raw conversion (16-bit) ~0.008   (mostly black-level pedestal)
        sequence-stretched      ~0.018 and up

    A "stretch" in the filename is also honoured, since Siril writes no HISTORY
    card for sequence-level stretches and the name may be the only other clue.
    """
    import numpy as np
    data, hdr = fitsio.read(path)
    scale = 1.0 if int(hdr["BITPIX"]) < 0 else 65535.0
    med = float(np.median(data)) / scale
    stretched = med > LINEAR_MAX or "stretch" in path.name.lower()
    return ("stretched" if stretched else "linear"), med


def main(argv):
    def opt(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default

    size = opt("--size", "2000")
    force = "--force" in argv
    skip = {"--size"}
    args = [a for i, a in enumerate(argv)
            if not a.startswith("-") and (i == 0 or argv[i - 1] not in skip)]
    if not args:
        raise SystemExit("  usage: preview_fits.py <directory> [--size N] [--force]")

    d = Path(args[0]).resolve()
    if not d.is_dir():
        raise SystemExit(f"  not a directory: {d}")

    fits = sorted(p for p in d.glob("*.fit") if not p.name.startswith("master_"))
    if not fits:
        raise SystemExit(f"  no .fit files in {d}")

    print(f"  {d}\n")
    made = skipped = 0
    for p in fits:
        jpg = p.with_suffix(".jpg")
        if jpg.exists() and not force and jpg.stat().st_mtime >= p.stat().st_mtime:
            skipped += 1
            continue
        kind, med = classify(p)
        cmds = [f"load {p}"]
        if kind == "linear":
            cmds.append("autostretch")
        cmds += [f"resample -width={size}", f"savejpg {jpg.with_suffix('')} 92"]
        siril.run(cmds, cwd=d, quiet=True)
        print(f"    {p.name:34} {kind:9} median={med:.5f} -> {jpg.name}")
        made += 1

    print(f"\n  {made} rendered, {skipped} already current")
    if skipped and not force:
        print("  (--force to redo them)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
