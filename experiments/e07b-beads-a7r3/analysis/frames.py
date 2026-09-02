"""What data exists for e07b: paths and manifest selection.

Deliberately not e07a's frames.py. That one is built around the exposure
ladder -- it imports the generated constants, groups by rung, and resolves a
reference frame per rung. None of that exists here: one exposure, one burst,
37 frames. Sharing the file would mean carrying a ladder that is not there.

What IS shared is `siril.py` and `fitsio.py`, by symlink, because neither knows
anything about an experiment. If a third experiment needs them they should move
to method/ rather than grow a third link.
"""
from pathlib import Path
import csv

EXPERIMENT = Path(__file__).resolve().parent.parent
DATA = EXPERIMENT / "data"
MANIFEST = DATA / "MANIFEST.csv"

OUT = EXPERIMENT / "out"
SCRATCH = OUT / "scratch"          # Siril working dirs -- delete freely
MASTERS = OUT / "masters"          # master bias
CALIBRATED = OUT / "calibrated"    # the 37 lights, calibrated, linear
# One subdirectory per variant, not one sibling directory per variant. These
# are frame SEQUENCES -- the renders glob a directory in order -- so the frame
# names have to stay identical across variants, which rules out encoding the
# crop in the filename. `processed-wide/` as a sibling put a parameter value in
# a directory name, the thing params.txt exists to avoid.
PROCESSED = OUT / "processed"      # processed/<variant>/, each with params.txt
SHIFTS = OUT / "shifts.json"       # measured once, applied on the fly
# Everything analysis/renders/ produces lands under out/renders/, one subdir
# per kind, so the two halves map onto each other. Nothing here is hand-made --
# every file rebuilds from processed/ -- which is why this experiment has no
# final/ the way e07a does. That absence is the informative part.
RENDERS = OUT / "renders"
FIGURES = RENDERS / "figures"    # measured figures
VIDEO   = RENDERS / "video"
MONTAGE = RENDERS / "montage"

# The flat is shared with e07a: same body, same lens, same f/8 at 500 mm, and
# there was no time to shoot a second set. A flat is a map of the optics, so it
# transfers as long as the optical configuration does -- which the manifests
# confirm it did.
E07A_MASTERS = EXPERIMENT.parent / "e07a-corona-hdr" / "out" / "masters"


def load():
    with open(MANIFEST, newline="") as fh:
        return list(csv.DictReader(fh))


def is_excluded(row):
    return (row.get("exclude") or "false").strip().lower() == "true"


def select(frame_type=None, rows=None, include_excluded=False):
    """Absolute paths of matching frames, sorted."""
    out = []
    for r in (rows if rows is not None else load()):
        if not include_excluded and is_excluded(r):
            continue
        if frame_type is not None and r["frame_type"] != frame_type:
            continue
        out.append((DATA / r["file"]).resolve())
    return sorted(out)


def describe():
    rows = load()
    kinds = {}
    for r in rows:
        kinds.setdefault(r["frame_type"], []).append(r)
    for k in sorted(kinds):
        n_ex = sum(1 for r in kinds[k] if is_excluded(r))
        tail = f"   ({n_ex} excluded)" if n_ex else ""
        print(f"    {k:8} {len(kinds[k]):3}{tail}")


if __name__ == "__main__":
    print(f"  manifest: {MANIFEST}")
    describe()
