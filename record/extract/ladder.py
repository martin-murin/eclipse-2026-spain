"""Claims about the bracket ladder, read from the manifest's EXIF columns.

Extracted, not asserted: the shutter times are what the camera actually
recorded, so the ladder in code cannot drift from the ladder that was shot.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / "data" / "e07a-corona-hdr" / "MANIFEST.csv"
ORDER = ["-6", "-3", "0", "3", "6"]


def rung_name(ev):
    return f"ev{int(ev):+03d}"


def claims():
    rows = [r for r in csv.DictReader(open(MANIFEST))]
    lights = [r for r in rows if r["frame_type"] == "light"]
    out = {}
    for ev in ORDER:
        grp = [r for r in lights if r["ev_offset"] == ev]
        if not grp:
            continue
        name = rung_name(ev)
        out[f"ladder.{name}.shutter_s"] = float(grp[0]["shutter_s"])
        out[f"ladder.{name}.shutter"] = grp[0]["shutter"]
        kept = [r for r in grp
                if (r.get("exclude") or "false").lower() != "true"]
        out[f"ladder.{name}.frames_kept"] = len(kept)
        ref = [r for r in kept if (r.get("reference") or "").lower() == "true"]
        if ref:
            out[f"ladder.{name}.reference_frame"] = ref[0]["file"].split("/")[-1]
    out["ladder.rungs"] = [rung_name(e) for e in ORDER]
    out["ladder.ev_step"] = 3.0
    out["capture.aperture"] = float(lights[0]["aperture"])
    out["capture.iso"] = int(lights[0]["iso"])
    out["capture.focal_mm"] = float(lights[0]["focal_mm"])
    out["capture.camera"] = lights[0]["camera"]
    out["capture.bursts"] = len({r["burst"] for r in lights if r["burst"]})
    return out
