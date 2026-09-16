"""Collapse each deskewed band into one intensity profile per frame.

After 02_crop the spectrum is horizontal, so dispersion runs along the x axis
and the collapse is a plain column sum. The band's outer rows carry no
spectrum and are used as the local background, which removes both the sky and
the broad lens flare that appears after third contact.

Every profile is divided by the gain curve from 00_gain, which makes frames
within a window comparable to each other. Nothing here makes them comparable
to the outside world: the camera's absolute response is unknown and
unrecoverable.

    python3 analysis/03_extract.py

Writes out/profiles-<window>.npy, shape [frames, pixels], and a companion
JSON carrying the time of each frame and which frames are saturated.
"""
import json
import sys
import numpy as np

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import common

EDGE = 8        # rows at each margin treated as background
CORE = 10       # rows either side of centre that are summed


def extract(window):
    luma = np.load(common.OUT / "cropped" / f"{window}-luma.npy")
    n, h, w = luma.shape
    mid = h // 2

    bg = np.concatenate([luma[:, :EDGE], luma[:, h - EDGE:]], axis=1)
    sky = np.median(bg, axis=1)                        # [n, w], per column
    core = luma[:, mid - CORE: mid + CORE + 1]
    prof = (core - sky[:, None, :]).sum(axis=1)

    gain = np.array(json.loads(
        (common.OUT / f"gain-{window}.json").read_text())["gain"])[:n]
    prof = prof / gain[:, None]

    saturated = (luma.max(axis=(1, 2)) >= 254)
    return prof.astype(np.float32), common.times(window, n), saturated


if __name__ == "__main__":
    for window in common.WINDOWS:
        prof, t, sat = extract(window)
        np.save(common.OUT / f"profiles-{window}.npy", prof)
        meta = {
            "window": window,
            "frames": int(len(t)),
            "pixels": int(prof.shape[1]),
            "t_start": float(t[0]),
            "t_end": float(t[-1]),
            "fps": common.FPS,
            "saturated_frames": int(sat.sum()),
            "saturated_until_s": float(t[sat][-1]) if sat.any() and window == "c2" else None,
            "saturated_from_s": float(t[sat][0]) if sat.any() and window == "c3" else None,
            # Per-frame, because a clipped frame carries no usable intensity and
            # must be dropped from every light curve rather than averaged in.
            "saturated": [bool(s) for s in sat],
        }
        (common.OUT / f"profiles-{window}.json").write_text(json.dumps(meta, indent=1) + "\n")
        print(f"  {window}  {prof.shape[0]} x {prof.shape[1]}  "
              f"t {t[0]:.1f}-{t[-1]:.1f}s  {sat.sum()} saturated frames")
