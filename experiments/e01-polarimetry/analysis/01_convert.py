"""NEF to CFA FITS, for every light and dark, through Siril.

No debayering and no calibration in Siril: the mosaic comes out as the camera
recorded it, and 02_lobes.py does the dark subtraction and the 2x2 binning in
numpy, where every step is a visible line.

    python3 analysis/01_convert.py

Writes out/cfa/<DSC_xxxx>.fit.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import common
import siril


def main():
    common.CFA.mkdir(parents=True, exist_ok=True)
    todo = [r for r in common.rows() if not (common.CFA / f"{common.stem(r)}.fit").exists()]
    if not todo:
        print("  nothing to convert")
        return
    work = common.OUT / "work"
    if work.exists():
        shutil.rmtree(work)
    work.mkdir(parents=True)
    for r in todo:
        src = common.DATA / r["file"]
        dst = work / src.name
        shutil.copyfile(src, dst)            # copyfile: the originals are read-only
    # convert numbers its output files itself; the mapping back to raw names is
    # read from the img_conversion.txt it writes, not assumed from sort order
    siril.run(["convert img -out=../cfa_tmp"], cwd=work, log="convert.log", quiet=True)
    tmp = common.OUT / "cfa_tmp"
    pairs = [l.split(" -> ") for l in (tmp / "img_conversion.txt").read_text().splitlines() if " -> " in l]
    if len(pairs) != len(todo):
        raise SystemExit(f"  siril converted {len(pairs)} of {len(todo)} raws")
    for src, dst in pairs:
        made = tmp / Path(dst.strip("'")).name
        shutil.move(str(made), common.CFA / f"{Path(src.strip(chr(39))).stem}.fit")
    shutil.rmtree(tmp)
    shutil.rmtree(work)
    print(f"  converted {len(pairs)} raws -> {common.CFA.relative_to(common.EXPERIMENT)}")


if __name__ == "__main__":
    main()
