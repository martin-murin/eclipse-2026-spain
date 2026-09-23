"""Calibrate each frame against the master that actually matches it.

Two different sets of frames, needing two different darks.

The 20:29 bracket is ISO 400 and its three exposures are e07a's ev-06, ev-03
and ev+00 exactly, so each rung takes the e07a dark master built at its own
shutter speed.

The 19:38 frame is ISO 100, and no e07a master matches it: those are all ISO
400, and a dark carries the sensor's offset, which is an ISO-dependent
quantity. e07b's bias is ISO 100, and at 1/1000 s dark current on this sensor
is negligible -- microseconds of accumulation against a read pedestal -- so
bias IS the dark at this exposure. Using an ISO 400 master here would subtract
the wrong pedestal.

All of them share e07a's flat. A flat is normalised, so it carries no ISO
dependence at all; what it must match is the optics, and it does -- same lens,
same f/8, same 500 mm, same session.

The masters are CFA, so calibration happens on the mosaic and debayering
follows it, never the other way round.

    python3 analysis/01_calibrate.py

Writes out/calibrated/<rung>.fit.
"""
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common
import siril


def dark_for(row):
    """The master that matches this frame's ISO and exposure, and its name.

    Returns (None, reason) when no master matches and none is warranted.
    """
    iso = int(row["iso"])
    if iso == 400 and row["ev_offset"]:
        rung = common.rung_name(int(row["ev_offset"]))
        return common.MASTERS / f"master_dark_{rung}.fit", f"e07a dark {rung} (ISO 400)"
    if iso == 100:
        return common.E07B_MASTERS / "master_bias.fit", "e07b bias (ISO 100)"
    # Nothing was shot at this ISO. Forcing a master from another one would
    # subtract the wrong pedestal; on a daylit scene metres above the noise
    # floor the pedestal is immaterial anyway, so the honest choice is to skip
    # it and say so rather than to borrow one and imply it fits.
    return None, f"none (ISO {iso}, no master; flat only)"


def label(row):
    if row["ev_offset"]:
        return common.rung_name(int(row["ev_offset"]))
    return Path(row["file"]).stem


def run(row):
    dark, which = dark_for(row)
    rung = label(row)
    flat = common.MASTERS / "master_flat.fit"
    for m in ([flat] if dark is None else [dark, flat]):
        if not m.exists():
            raise SystemExit(f"  missing {m}")

    work = common.OUT / "work" / rung
    if work.exists():
        shutil.rmtree(work)
    (work / "lights").mkdir(parents=True)
    shutil.copy(common.light(row), work / "lights" / common.light(row).name)

    # calibrate_single, not calibrate. Siril's sequence calibration will not
    # accept a one-frame sequence: it finds the sequence, reads its reference
    # HDU and then frees it as invalid. Each rung here is a single exposure, so
    # the single-image command is the right one -- and it avoids the separate
    # question of what Siril 1.4 calls a sequence built by `convert`.
    siril.run(["set32bits", "setext fit", "cd lights",
               "convert light -out=../proc", "cd ../proc",
               f"load light_00001",
               f"calibrate_single light_00001 "
               + (f"-dark={dark} -cc=dark " if dark else "")
               + f"-flat={flat} -cfa -equalize_cfa -debayer"],
              cwd=work, log="calibrate.log", quiet=True)

    out = sorted((work / "proc").glob("pp_light_*.fit"))
    if len(out) != 1:
        raise AssertionError(f"{rung}: expected 1 calibrated frame, got {len(out)}")

    dest = common.OUT / "calibrated" / f"{rung}.fit"
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.move(str(out[0]), dest)
    shutil.rmtree(work)
    return dest


if __name__ == "__main__":
    for row in common.rows():
        d = run(row)
        print(f"  {row['shutter']:>7} ISO{row['iso']:>3}  {dark_for(row)[1]:26}"
              f"  -> {d.relative_to(common.EXPERIMENT)}")
