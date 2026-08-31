#!/usr/bin/env python3
"""Write a JPEG beside every FITS in a folder, so the whole tree is browsable.

    preview_fits.py <dir>                    autostretch (default)
    preview_fits.py <dir> --linear           render as-is, no stretch
    preview_fits.py <dir> --stretch          same as the default, said out loud
    preview_fits.py <dir> --size 3000 --force

Each `foo.fit` gets a `foo.jpg` beside it -- same stem, same folder, so which
picture came from which file is never in question.

THE FLAG IS AN INSTRUCTION, NOT A DESCRIPTION

  `--linear` means "do not stretch it". `--stretch` means "stretch it". Neither
  claims anything about what the file already is, and the tool does not try to
  work that out.

  It used to. A classifier read each file's median and decided whether it had
  been stretched already, on the theory that a stretched image has a raised
  background. That is true of an autostretch and false of a deliberate one: a
  set of frames stretched to hold a black sky and a bright bead had medians of
  0.000000, were read as linear, and got a SECOND autostretch on top. The
  previews came out with the sky 11x brighter and the noise 11x larger, and the
  data looked far worse than it was. Three plausible explanations were chased --
  resampling, chroma subsampling, viewing scale -- before the tool itself turned
  out to be the cause.

  The lesson is not that the threshold was wrong. It is that a viewer which
  decides what to show you is not a viewer. Both combinations the classifier
  could not express -- keep a linear file linear, stretch a stretched file
  further -- are legitimate things to want, and now both are one flag.

  The stretch is also applied identically to every file in the folder, so
  frames stay comparable with each other. Siril's autostretch picks parameters
  per image; across a sequence where the subject changes brightness that
  flattens the very thing being photographed.

The JPEG is only a view. Nothing here modifies a FITS.
"""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))
from pathlib import Path

import siril


def main(argv):
    def opt(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default

    size = opt("--size", "2000")
    force = "--force" in argv
    if "--linear" in argv and "--stretch" in argv:
        raise SystemExit("  --linear and --stretch are contradictory; pick one")
    stretch = "--linear" not in argv

    skip = {"--size"}
    args = [a for i, a in enumerate(argv)
            if not a.startswith("-") and (i == 0 or argv[i - 1] not in skip)]
    if not args:
        raise SystemExit("  usage: preview_fits.py <dir> [--linear|--stretch] "
                         "[--size N] [--force]")

    d = Path(args[0]).resolve()
    if not d.is_dir():
        raise SystemExit(f"  not a directory: {d}")

    fits = sorted(p for p in d.glob("*.fit") if not p.name.startswith("master_"))
    if not fits:
        raise SystemExit(f"  no .fit files in {d}")

    mode = "autostretch" if stretch else "linear, as-is"
    print(f"  {d}\n  rendering {mode}, {size} px wide\n")
    made = skipped = 0
    for p in fits:
        jpg = p.with_suffix(".jpg")
        if jpg.exists() and not force and jpg.stat().st_mtime >= p.stat().st_mtime:
            skipped += 1
            continue
        cmds = [f"load {p}"]
        if stretch:
            cmds.append("autostretch")
        # area averaging is the right kernel for a pure reduction: it is what
        # your eye does when a viewer fits a large image to a window, and it is
        # marginally cleaner than the lanczos4 default
        cmds += [f"resample -width={size} -interp=area",
                 f"savejpg {jpg.with_suffix('')} 92"]
        siril.run(cmds, cwd=d, quiet=True)
        print(f"    {p.name:38} -> {jpg.name}")
        made += 1

    print(f"\n  {made} rendered, {skipped} already current")
    if skipped and not force:
        print("  (--force to redo them)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
