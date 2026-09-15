"""Claims about capture timing, extracted from the run logs.

These are measurements of hardware behaviour on the day. They cannot be
recomputed -- only re-extracted from the archived logs, which is why the logs
are tracked in git while everything else large is not.
"""
import csv
import re
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "experiments" / "e07a-corona-hdr" / "logs"
MANIFEST = ROOT / "data" / "e07a-corona-hdr" / "MANIFEST.csv"


def _bursts(path):
    """(start_offsets, header settings) from one capture log."""
    txt = path.read_text()
    offs = [float(m) for m in re.findall(r"burst\s+\d+\s+t\+([\d.]+)s", txt)]
    hold = re.search(r"hold=([\d.]+)", txt)
    cad = re.search(r"cadence=([\d.]+)", txt)
    dur = re.search(r"dur=([\d.]+)", txt)
    return offs, (float(hold.group(1)) if hold else None,
                  float(cad.group(1)) if cad else None,
                  float(dur.group(1)) if dur else None)


def capture_window():
    """First and last light frame on the corrected clock, and the span.

    READ D04 BEFORE USING THE ABSOLUTE TIMES. The clock offset was chosen so
    that the first light frame lands on C2, so `first_light` equals C2 by
    construction -- it is an anchor, not a measurement, and proves nothing
    about when the run started.

    `window_s` is a real measurement. The camera's clock rate is sound; only
    its zero point was assumed, and a span is independent of the zero point.
    """
    with open(MANIFEST, newline="") as fh:
        ts = sorted(r["timestamp_true"] for r in csv.DictReader(fh)
                    if r["frame_type"] == "light" and r.get("timestamp_true"))
    if not ts:
        return {}
    fmt = "%Y-%m-%dT%H:%M:%S"
    span = (datetime.strptime(ts[-1], fmt) - datetime.strptime(ts[0], fmt))
    return {
        "timing.capture.first_light": ts[0],
        "timing.capture.last_light": ts[-1],
        "timing.capture.window_s": span.total_seconds(),
    }


def claims():
    out = dict(capture_window())
    reh = LOGS / "run-20260810-145601.log"
    ecl = LOGS / "run-20260812-202950.log"
    if reh.exists():
        offs, (hold, cad, dur) = _bursts(reh)
        out["timing.rehearsal.bursts"] = len(offs)
        out["timing.rehearsal.duration_s"] = dur
        if len(offs) > 1:
            gaps = [b - a for a, b in zip(offs, offs[1:])]
            out["timing.rehearsal.burst_interval_s"] = round(
                sum(gaps) / len(gaps), 2)
        out["timing.ble.hold_s"] = hold
        out["timing.ble.cadence_s"] = cad
    if ecl.exists():
        offs, (hold, cad, dur) = _bursts(ecl)
        out["timing.eclipse.bursts"] = len(offs)
        out["timing.eclipse.duration_s"] = dur
    return out
