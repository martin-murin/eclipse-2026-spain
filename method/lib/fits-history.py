#!/usr/bin/env python3
"""What was done to a FITS, read out of the file itself.

    python3 method/lib/fits-history.py <file-or-dir> [...]
    python3 method/lib/fits-history.py experiments/e07a-corona-hdr/out/final

Siril records every operation it applies as a HISTORY card in the header --
the stretch and its parameters, SCNR, calibration, stacking rejection. That is
the hand half of the pipeline documenting itself, and it survives as long as the
FITS does.

It went unnoticed for a while because `analysis/fitsio.py` keeps only cards
containing "=", which is every keyword card and no HISTORY card. Nothing in the
repo looked at them, so the stretch parameters were assumed lost and were sitting
in the files the whole time.

WHAT IT WILL NOT TELL YOU

  Anything done after Siril. The GIMP work is in the .xcf and nowhere else, and
  a JPEG exported from GIMP carries none of this. Read the FITS, not the export.
"""
import sys
from pathlib import Path


def history(path):
    """Every HISTORY card, in order, as written."""
    out = []
    with open(path, "rb") as fh:
        while True:
            blk = fh.read(2880)
            if not blk:
                return out
            for i in range(0, 2880, 80):
                card = blk[i:i + 80].decode("ascii", "replace").rstrip()
                if card.startswith("END"):
                    return out
                if card.startswith("HISTORY"):
                    out.append(card[8:].strip())


def program(path):
    with open(path, "rb") as fh:
        blk = fh.read(2880 * 4)
    for i in range(0, len(blk), 80):
        card = blk[i:i + 80].decode("ascii", "replace")
        if card.startswith("PROGRAM"):
            return card.split("'")[1].strip() if "'" in card else ""
    return ""


def main(argv):
    if not argv:
        raise SystemExit(__doc__.strip().split("\n\n")[1])
    files = []
    for a in argv:
        p = Path(a)
        files += sorted(p.rglob("*.fit")) if p.is_dir() else [p]
    for f in files:
        try:
            h = history(f)
        except Exception as e:
            print(f"  {f}: {e}")
            continue
        if not h:
            continue
        print(f"  {f}   [{program(f)}]")
        for line in h:
            print(f"      {line}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
