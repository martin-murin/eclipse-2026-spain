"""Claims measured from the camera, read from the probe logs.

Extracted, in the strict sense the registry means: re-read from an archived
artefact rather than recomputed. The artefacts are under
`method/cameras/sony-a7r3/probes/logs/`, written by the probes next to them.

Unlike the eclipse logs, these can be regenerated -- plug the camera in and
re-run the probe. That makes them the strongest evidence in the record: not
only re-readable but re-measurable, so a claim that quietly stopped being true
can be caught rather than merely trusted.

Nothing here parses prose. If a probe has never been run, its claims are simply
absent, and the finding that wants them says `status: open`.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOGS = ROOT / "method" / "cameras" / "sony-a7r3" / "probes" / "logs"

# Probes whose newest log defines the current answer. A probe absent from disk
# contributes nothing rather than failing -- an unrun probe is a gap, not an
# error. Claim names come from the log's own RESULT keys, so a probe that has
# never run simply has no claims, and the finding waiting on it says `open`.
PROBES = ["ptp-storage", "setconfig-timing", "capture-timing", "set-then-capture",
          "usb-lens-visibility", "usb-aperture-vs-zoom",
          "menu-lock", "ble-link"]


def parse(path):
    """The `key = value` block below `= RESULT =`."""
    out, seen = {}, False
    for line in path.read_text().splitlines():
        if line.strip() == "= RESULT =":
            seen = True
            continue
        if not seen:
            continue
        m = re.match(r"^([A-Za-z0-9_.]+)\s*=\s*(.+?)\s*$", line)
        if m:
            out[m.group(1)] = m.group(2)
    return out


def typed(v):
    if v in ("true", "false"):
        return v == "true"
    try:
        return int(v) if re.fullmatch(r"-?\d+", v) else float(v)
    except ValueError:
        return v


def newest(probe):
    """The most recent log for a probe. Older ones stay as history."""
    found = sorted(LOGS.glob(f"{probe}-*.log"))
    return found[-1] if found else None


def claims():
    out = {}
    for probe in PROBES:
        log = newest(probe)
        if log is None:
            continue
        results = parse(log)
        # A log with no RESULT block is a run that died partway. Pointing a
        # claim at it says a measurement exists when none does -- so an empty
        # result contributes nothing at all, not even provenance.
        if not results:
            continue
        for k, v in results.items():
            out[f"camera.{k}"] = typed(v)
        out[f"camera.{probe.replace('-', '_')}.log"] = log.name
    return out
