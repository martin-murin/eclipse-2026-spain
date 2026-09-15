"""Every camera's clock offset, and how each was measured.

WHY THESE ARE HERE WHEN THE OTHER EXPERIMENTS ARE NOT

  record/ holds what we established and can attest to. The other experiments
  were run by other people, so their decisions and findings are not ours to
  write -- a decision carries a name, and inventing one for somebody else's
  reasoning is fabrication rather than record-keeping.

  A clock offset is different. It is OUR measurement of THEIR data: nobody
  recorded the discrepancy on the day, it was derived afterwards from where
  totality falls in each sequence. So the number belongs here with its working,
  while the experiments themselves stay outside the registry.

WHY IT MATTERS MORE THAN IT LOOKS

  Four cameras, four wrong clocks, none agreeing -- from +2 s to -3072 s. Every
  timestamp in this expedition is wrong by a different amount, so nothing can be
  matched across experiments without these. The offsets are the only thing that
  puts five datasets on one timeline.

HOW EACH WAS DERIVED

  A run of frames known to lie inside totality bounds the offset: the run cannot
  start before C2 nor end after C3, so a span of N seconds inside a 102 s window
  leaves 102-N seconds of freedom. The narrower the gap, the tighter the bound --
  which is why the 600D (94 s of run) is good to +/-4 s and the polarimeter
  (59 s) only to +/-21 s.

  The judgement in each case is which frames show the corona. That is recorded in
  the receipt alongside the arithmetic, so a reader can disagree with it.

  e05 is a video and gets its contacts from brightness steps in the footage
  instead, which is why it is the tightest of all.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
EXP = ROOT / "experiments"

RECEIPTS = {
    "e01": "e01-polarimetry/measurements/clock.json",
    "e02_550d": "e02-thermography/measurements/clock-550d.json",
    "e02_600d": "e02-thermography/measurements/clock-600d.json",
    "e05": "e05-flash-spectrum/measurements/clock.json",
    "e06": "e06-timelapse/measurements/clock.json",
}


def claims():
    out = {}
    for key, rel in RECEIPTS.items():
        p = EXP / rel
        if not p.exists():
            continue
        d = json.loads(p.read_text())
        out[f"clock.{key}.offset_s"] = d["offset_s"]
        out[f"clock.{key}.uncertainty_s"] = d["uncertainty_s"]
    return out
