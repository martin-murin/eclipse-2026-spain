"""What the eclipse did, at the site D10 chose.

Named circumstances rather than site because `site` is a Python standard-library
module, already imported before anything here runs -- an extractor called that
would silently resolve to the stdlib and emit nothing.

The most expedition-wide facts in the repo, and until now the most copied: the
coordinates appeared in four places and the contact times in two, all typed by
hand. They belong to the event, not to any one experiment -- when another
experiment's data arrives it will want exactly these and should not have to
reach into e07a to find them.

The evidence stays where it was written down, in e07a's capture/settings.md,
because that is the file that recorded the circumstances on the day. This makes
it readable as claims from anywhere. Evidence lives where it was produced; the
registry is the index over it.

  Local circumstances, not the city's. Totality length varies by tens of seconds
  across a few kilometres, which is the whole reason the site is recorded to
  arcseconds rather than as a place name.
"""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SETTINGS = ROOT / "experiments" / "e07a-corona-hdr" / "capture" / "settings.md"


def _seconds(hhmmss):
    h, m, s = (int(x) for x in hhmmss.split(":"))
    return h * 3600 + m * 60 + s


def circumstances():
    """Site and contact times, parsed from the settings block."""
    if not SETTINGS.exists():
        return {}
    t = SETTINGS.read_text()
    out = {}

    # site.* is NOT emitted here. The coordinates are what D10 chose, so the
    # decision owns them and extract/decisions.py projects them -- truth flows
    # down from the choice. What is parsed here are the contact times, which are
    # computed FROM those coordinates by an external ephemeris: downstream of the
    # decision, not part of it.

    for label, key in (("partial begins", "c1"), ("TOTALITY begins", "c2"),
                       ("maximum", "max"), ("TOTALITY ends", "c3"),
                       ("sunset", "sunset")):
        m = re.search(rf"^{label}\s+(\d{{2}}:\d{{2}}:\d{{2}})", t, re.M)
        if m:
            out[f"eclipse.{key}"] = m.group(1)

    if "eclipse.c2" in out and "eclipse.c3" in out:
        out["eclipse.totality_s"] = _seconds(out["eclipse.c3"]) - _seconds(out["eclipse.c2"])

    m = re.search(r"magnitude\s+([\d.]+)", t)
    if m:
        out["eclipse.magnitude"] = float(m.group(1))
    m = re.search(r"Obscuration\s+([\d.]+)%", t)
    if m:
        out["eclipse.obscuration_pct"] = float(m.group(1))
    return out


def claims():
    return circumstances()
