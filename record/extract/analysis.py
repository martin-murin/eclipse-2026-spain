"""Claims that came out of processing the images, not out of capturing them.

The first analysis-phase extractor in this repo. Everything else here is about
the camera and the run; this is about what the pixels turned out to say.

WHY THE MEASUREMENT IS COMMITTED RATHER THAN RECOMPUTED

  The C3 timing comes from the bead map, which reads 18 GB of calibrated frames
  and takes minutes. A claim cannot depend on that being re-run on demand, so
  the measurement is reduced to its numbers and tracked -- the same bargain the
  camera probes make with their logs. Re-extraction is cheap; re-measurement
  needs the data back.

WHAT THE CLOCK CLAIM SETTLES

  D04 set the camera clock offset by taking e07a's first light frame as C2.
  That is an anchor, not a measurement: it cannot then be used to argue when
  the run started, because it assumed the answer.

  e07b breaks that circle. It caught C3, and C3 is predicted independently from
  the site's own coordinates. Comparing the two gives the offset by a route
  that never touches the C2 assumption, and the two agree.

  The comparison uses the SMOOTH-LIMB tangency, not the first bead. Light
  through a deep valley arrives before contact -- 0.78 s before, here -- while
  a predicted contact time refers to a mean limb. Using the first bead would
  bias the offset by most of a second in a known direction.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
MEAS = ROOT / "experiments" / "e07b-beads-a7r3" / "measurements" / "c3-timing.json"
SETTINGS = ROOT / "experiments" / "e07a-corona-hdr" / "capture" / "settings.md"


def _seconds(hhmmss):
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 3600 + m * 60 + s


def predicted_c3():
    """C3 for the observing site, read out of capture/settings.md."""
    m = re.search(r"TOTALITY ends\s+(\d{2}:\d{2}:\d{2})", SETTINGS.read_text())
    return m.group(1) if m else None


def claims():
    if not MEAS.exists() or not SETTINGS.exists():
        return {}
    d = json.loads(MEAS.read_text())
    c3 = predicted_c3()
    if c3 is None:
        return {}

    # The predicted C3 is read here and owned by circumstances.py as eclipse.c3.
    out = {
        "clock.c3_measured_after_first_frame_s": d["c3_smooth_limb_s"],
        "limb.relief_rms_ms": d["limb_relief_rms_ms"],
        "limb.arc_measured_deg": d["limb_arc_deg"],
        "limb.first_bead_lead_s": round(
            d["c3_smooth_limb_s"] - d["first_bead_s"], 2),
    }

    # The camera stamps whole seconds, so the first frame's true position is
    # somewhere in a one-second window. That window is the dominant term in the
    # uncertainty and is quoted rather than hidden.
    f1 = _seconds(d["first_frame_camera_clock"].split("T")[1])
    hi = _seconds(c3) - (f1 + d["c3_smooth_limb_s"])        # frame 1 at .000
    lo = hi - 1.0                                           # frame 1 at .999
    out["clock.offset_measured_s"] = round((lo + hi) / 2, 1)
    out["clock.offset_measured_pm_s"] = 0.5
    return out
