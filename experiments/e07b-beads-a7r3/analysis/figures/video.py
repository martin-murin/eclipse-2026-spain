#!/usr/bin/env python3
"""Render the processed frames to a video.

    python3 analysis/figures/video.py                 half speed, 1200x900
    python3 analysis/figures/video.py --speed 1       real time
    python3 analysis/figures/video.py --speed 0.25    quarter speed
    python3 analysis/figures/video.py --fps 25 --crf 14

Writes out/video/beads_<speed>.mp4 and the 16-bit PNGs it was built from.

TIMING

  37 frames over 8.0 s is 4.6 fps -- too few to play as-is without looking like
  a slideshow. So each frame is held for several output frames instead of being
  interpolated: interpolation would invent intermediate bead shapes, and the
  shapes are the subject. Holding is honest; it just looks like what it is.

  --speed 1 gives real time, so the clip lasts as long as the event did.

NO INTERMEDIATE FILES

  Frames are piped to ffmpeg as raw 16-bit RGB. Writing PNGs first would cost a
  round trip to disk for no gain, and writing JPEGs would compress once on the
  way in and again in the encoder -- visible exactly at a hard bright edge,
  which is the whole subject here.

  16 bits in, even though H.264 at yuv420p is 8 bits out: the conversion is then
  ffmpeg's to do with dithering, rather than ours to do by truncation.
"""
import subprocess
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import numpy as np

import fitsio
import frames

DEFAULTS = dict(fps=25.0, speed=0.5, crf=16.0)
SPAN_S = 8.0            # measured from timestamp_true across the 37 lights


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        f = "--" + k
        if f in argv:
            p[k] = float(argv[argv.index(f) + 1])

    src = frames.OUT / (argv[argv.index("--src") + 1] if "--src" in argv
                        else "processed")
    fs = sorted(src.glob("*.fit"))
    if not fs:
        raise SystemExit(f"  nothing in {src} -- run 03_process.py")
    name = "beads" if src.name == "processed" else f"beads_{src.name.split('-',1)[1]}"

    out = frames.OUT / "video"
    out.mkdir(parents=True, exist_ok=True)
    h, w = fitsio.read(fs[0])[0].shape[1:]
    print(f"  {len(fs)} frames, {w}x{h}, {SPAN_S:g} s of real time")

    # The input rate is the true frame rate of the run, scaled by --speed, and
    # ffmpeg duplicates to reach the output rate. Rounding a whole-number hold
    # instead cannot hit the right duration: 37 frames over 8 s at 25 fps wants
    # each held 5.405 times, and rounding that to 5 loses 0.6 s -- 7% short on
    # a clip whose whole point is how long the event took.
    dur = SPAN_S / p["speed"]
    in_rate = len(fs) / dur
    print(f"  {p['speed']:g}x speed -> {dur:.2f} s, input {in_rate:.3f} fps, "
          f"output {p['fps']:g} fps")

    tag = f"{p['speed']:g}x".replace(".", "p")
    mp4 = out / f"{name}_{tag}.mp4"
    cmd = ["ffmpeg", "-y",
           "-f", "rawvideo", "-pix_fmt", "rgb48le", "-s", f"{w}x{h}",
           "-framerate", f"{in_rate:.6f}", "-i", "-",
           "-c:v", "libx264", "-crf", f"{p['crf']:g}", "-preset", "slow",
           # yuv420p for players that will not touch anything else; the beads
           # are near-white so the chroma loss lands where nothing is happening
           "-pix_fmt", "yuv420p", "-r", f"{p['fps']:g}",
           "-vf", "scale=out_color_matrix=bt709", "-colorspace", "bt709",
           str(mp4)]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    for f in fs:
        g = fitsio.read(f)[0].astype(np.float32)
        rgb = np.clip(np.moveaxis(g, 0, -1), 0, 1)
        proc.stdin.write((rgb * 65535 + 0.5).astype("<u2").tobytes())
    proc.stdin.close()
    err = proc.stderr.read().decode()
    if proc.wait():
        raise SystemExit("  ffmpeg failed:\n" + err[-1500:])
    print(f"  -> {mp4}  ({mp4.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
