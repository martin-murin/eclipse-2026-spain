"""What data exists: paths, the bracket definition, and frame selection.

MANIFEST.csv is the single source of truth for which files belong to this
experiment. Nothing in this pipeline globs a directory. That matters for one
concrete reason: it is what makes the `exclude` column real. Mark a frame
excluded in the CSV and it disappears from every stage -- masters, calibration,
stacking -- without editing any code.
"""
from pathlib import Path
import csv

import constants

# ---------------------------------------------------------------- locations

EXPERIMENT = Path(__file__).resolve().parent.parent
REPO       = EXPERIMENT.parent.parent
DATA       = EXPERIMENT / "data"          # symlink to ../../data/<experiment>
MANIFEST   = DATA / "MANIFEST.csv"

# out/ is ordered by processing stage, and the boundary that matters is between
# MERGED and ENHANCED: everything up to and including a merge is photometrically
# linear, and an enhancement applies a spatially varying gain, so it is not.
OUT      = EXPERIMENT / "out"
SCRATCH  = OUT / "scratch"                # Siril working dirs -- delete freely
MASTERS  = OUT / "masters"                # master dark / flat / bias
SINGLE   = OUT / "single"                 # individual calibrated frames, linear
STACKS   = OUT / "stacked"                # one FITS per rung, linear
MERGED   = OUT / "merged"                 # rung combinations, linear
ENHANCED = OUT / "enhanced"               # NOT linear -- gain varies per pixel
PREVIEW  = OUT / "preview"                # JPEGs, for browsing only
FIGURES  = OUT / "figures"                 # measured figures -- regenerated, never edited
FINAL    = OUT / "final"                  # editing space: stretch and GIMP
SHIFTS   = OUT / "shifts.json"            # cross-rung alignment
EXPORT   = REPO / "export" / EXPERIMENT.name

# ---------------------------------------------------------------- the bracket

# The bracket, from constants.py, which is generated from the claim registry,
# which reads it out of the frames' own EXIF. Hardcoding it here would let the
# ladder in code drift from the ladder that was actually shot.
RUNGS = [(str(constants.EV_OFFSET[r]), constants.SHUTTER[r]) for r in constants.RUNGS]


def rung_name(ev_offset):
    """'-6' -> 'ev-06', '0' -> 'ev+00'. Sorts correctly and reads unambiguously."""
    return f"ev{int(ev_offset):+03d}"


# ---------------------------------------------------------------- selection

def load():
    """Every row of the manifest, as dicts."""
    with open(MANIFEST, newline="") as fh:
        return list(csv.DictReader(fh))


def is_excluded(row):
    return (row.get("exclude") or "false").strip().lower() == "true"


def select_rows(frame_type=None, ev_offset=None, rows=None, include_excluded=False):
    """(path, row) pairs matching the criteria, sorted by path.

    Excluded frames are dropped here and nowhere else, so every caller gets the
    same answer. `ev_offset` applies to lights and darks alike -- the darks were
    shot with the same bracket, so each rung has its own matching dark.

    `include_excluded=True` returns everything regardless. That is for the
    manual workspaces: the judgement about which frames to use is made by eye
    in Siril, so every frame has to be present to be judged. The manifest then
    records the outcome rather than gating the input.
    """
    out = []
    for r in (rows if rows is not None else load()):
        if not include_excluded and is_excluded(r):
            continue
        if frame_type is not None and r["frame_type"] != frame_type:
            continue
        if ev_offset is not None and r["ev_offset"] != str(ev_offset):
            continue
        out.append(((DATA / r["file"]).resolve(), r))
    return sorted(out, key=lambda p: p[0])


def select(frame_type=None, ev_offset=None, rows=None):
    """Absolute paths of the matching frames."""
    return [p for p, _ in select_rows(frame_type, ev_offset, rows)]


def reference(ev_offset, rows=None):
    """The frame marked reference=true for this rung, or None.

    Chosen by eye in Siril -- a sharp, representative frame. It matters: a soft
    reference degrades every other frame's match to it, and an arbitrary
    middle-of-sequence pick produced a visible ring artefact in the merged
    result on two rungs. Recorded in the manifest so the choice survives.
    """
    for path, r in select_rows(frame_type="light", ev_offset=ev_offset, rows=rows):
        if (r.get("reference") or "").strip().lower() == "true":
            return path
    return None


def bursts(frame_type="light", ev_offset=None, rows=None):
    """The burst number of each selected frame, in the same order as select().

    Burst is the shared clock across rungs: the camera fired all five rungs of
    burst N within ~1.7 s, so frames with the same burst number are the same
    moment. Once frames are excluded unevenly, burst -- not list position -- is
    the only correct way to match a rung against another.
    """
    return [int(r["burst"]) if r.get("burst") else None
            for _, r in select_rows(frame_type, ev_offset, rows)]


def describe():
    """One line per frame type -- a cheap sanity check before a long run."""
    rows = load()
    kinds = {}
    for r in rows:
        kinds.setdefault(r["frame_type"], []).append(r)
    for k in sorted(kinds):
        evs = sorted({r["ev_offset"] for r in kinds[k] if r["ev_offset"]},
                     key=lambda v: int(v))
        tail = f"   EV {', '.join(evs)}" if evs else ""
        print(f"    {k:11} {len(kinds[k]):3}{tail}")


if __name__ == "__main__":
    print(f"  manifest: {MANIFEST}")
    describe()
