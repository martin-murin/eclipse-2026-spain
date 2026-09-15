"""Numbers the findings and READMEs quote, from measurements that need the data.

Both receipts here summarise something large: 37 per-frame disc fits, and an
azimuthal profile over a 500 MB merge. The working data lives in out/ and is not
tracked; these are the reduced forms, so a claim can re-derive without the
frames being present.

Findings F17, F20 and F23 currently state these values inline. That is prose
carrying a number, which is the thing this repo keeps eliminating -- a finding
should rest on a claim, not restate one. Naming the key beside the value is the
cheap half of the fix; a check that the two agree would be the rest.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
ALIGN = ROOT / "experiments" / "e07b-beads-a7r3" / "measurements" / "alignment.json"
PROFILE = ROOT / "experiments" / "e07a-corona-hdr" / "measurements" / "corona-profile.json"


def claims():
    out = {}
    if ALIGN.exists():
        d = json.loads(ALIGN.read_text())
        out.update({
            "beads.align.wander_x_px": d["wander_x_px"],
            "beads.align.wander_y_px": d["wander_y_px"],
            "beads.align.blur_px": d["blur_px"],
            "beads.disc_r_px": d["disc_r_px"],
            "beads.disc_fit_dev_px": d["fit_dev_median_px"],
        })
    if PROFILE.exists():
        d = json.loads(PROFILE.read_text())
        out.update({
            "corona.sky_crossover_rsun": d["sky_crossover_rsun"],
            "corona.falloff_to_crossover": d["falloff_to_crossover"],
            "corona.brightest_pa_deg": d["brightest_pa_deg"],
            "corona.asymmetry_ratio": d["asymmetry_ratio"],
        })
    return out
