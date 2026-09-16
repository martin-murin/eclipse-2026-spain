"""Recover the camera's gain curve from a patch of sky.

The camera ran on auto-exposure, so the recorded brightness of anything is the
product of its true brightness and a gain the camera chose. That gain is not
recorded anywhere in the file.

It can be recovered because the sky is a slowly varying source. Over the six
seconds of a contact window the true sky brightness changes smoothly and by a
small amount, while the camera's response to the sudden return of the
photosphere is abrupt. Any fast change in the sky patch is therefore the
camera, and dividing by it restores comparability between frames.

    python3 analysis/00_gain.py

Writes out/gain-<window>.json. The correction is meaningful only within a
window; nothing here recovers absolute photometry.
"""
import json
import sys
import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common


def curve(window):
    w = common.WINDOWS[window]
    fr = common.frames(w["start"], w["end"])
    sky = np.array([common.sky_level(f) for f in fr])
    t = common.times(window, len(fr))

    # The quiescent level is what the camera settled on before the transition:
    # the median of the first second, where nothing is changing fast.
    base = float(np.median(sky[: common.FPS]))
    gain = sky / base

    return {
        "window": window,
        "frames": len(fr),
        "t_start": float(t[0]),
        "t_end": float(t[-1]),
        "baseline_level": base,
        "gain_min": float(gain.min()),
        "gain_max": float(gain.max()),
        "gain": [round(float(g), 5) for g in gain],
    }


if __name__ == "__main__":
    common.OUT.mkdir(parents=True, exist_ok=True)
    for window in common.WINDOWS:
        c = curve(window)
        path = common.OUT / f"gain-{window}.json"
        path.write_text(json.dumps(c, indent=1) + "\n")
        span = (c["gain_max"] - c["gain_min"]) * 100
        print(f"  {window}  {c['frames']} frames  "
              f"gain {c['gain_min']:.3f}-{c['gain_max']:.3f}  ({span:.0f}% swing)")
        print(f"       -> {path.relative_to(common.EXPERIMENT)}")
