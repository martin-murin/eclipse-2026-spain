#!/usr/bin/env python3
"""Tile the sequence into one image: the beads appearing, frame by frame.

    python3 analysis/renders/montage.py                     from first light, 6 wide
    python3 analysis/renders/montage.py --every 2 --cols 5
    python3 analysis/renders/montage.py --from DSC07227     include the dark lead-in
    python3 analysis/renders/montage.py --tile 500 --no-labels

Writes out/montage/beads_<n>x<m>.jpg and .png.

WHY A GRID AND NOT AN ARC

  The familiar eclipse composite arranges phases along a curve, because during
  the partial phases the Sun moves across the sky and each frame belongs at a
  different place. Nothing moves here: 8 seconds, one tracked field, and the
  frames are registered on the Moon. Laying them on an arc would invent a
  geometry the data does not have.

  A maximum-value composite is out for the same reason. The beads do not appear
  at scattered points around the limb -- they grow as one arc lengthening along
  it -- so the union of all frames is just the last frame.

  What actually changes is the arc, and a grid in reading order shows it
  changing. That is the whole content.

WHERE IT STARTS

  The last --count frames, 24 by default, which fills a 6x4 sheet exactly and
  happens to begin two frames before the first bead. The 13 dropped frames are
  real but identical: dark limb, nothing happening.

THE SUB-SECOND PART OF EACH LABEL IS INTERPOLATED

  EXIF records whole seconds only -- 9 distinct values across 37 frames -- so
  four consecutive frames all claim the same time. The decimals come from the
  frame cadence instead: the rate is fitted from where the second-boundaries
  fall in the sequence, and each frame is placed at index/rate from there.

  That is an assumption of constant frame rate, which continuous drive on Lo
  satisfies well but does not guarantee. The whole-second part is measured; the
  decimals are derived.
"""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import fitsio
import frames

DEFAULTS = dict(cols=6, every=1, tile=420, gap=6, labels=1, count=24,
                square=0.0, xoff=0.5)
BEAD_LEVEL = 0.5          # in stretched units: a tile counts as having a bead


def interpolated_times(stems, stamps):
    """Whole seconds from EXIF, decimals from the cadence.

    The frames where the second ticks over give (index, second) pairs; a line
    through them is the frame rate, and every frame is then placed on it.
    """
    pairs = []
    seen = {}
    for i, s in enumerate(stems):
        v = stamps.get(s)
        if v and v not in seen:
            seen[v] = i
            pairs.append((i, v))
    if len(pairs) < 2:
        return {s: stamps.get(s, "") for s in stems}
    base_i, base_t = pairs[0]
    h, m, sec = (int(x) for x in base_t.split(":"))
    t0 = h * 3600 + m * 60 + sec
    # seconds elapsed at each tick, against frame index -> rate
    idx = np.array([i for i, _ in pairs], float)
    secs = np.array([sum(int(x) * f for x, f in
                         zip(v.split(":"), (3600, 60, 1))) - t0
                     for _, v in pairs], float)
    rate = np.polyfit(idx, secs, 1)[0]          # seconds per frame
    out = {}
    for i, s in enumerate(stems):
        tt = t0 + (i - base_i) * rate
        hh, rem = divmod(tt, 3600); mm, ss = divmod(rem, 60)
        out[s] = f"{int(hh):02d}:{int(mm):02d}:{ss:05.2f}"
    return out


def load_rgb(path):
    g = fitsio.read(path)[0].astype(np.float32)
    return np.clip(np.moveaxis(g, 0, -1), 0, 1)


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        f = "--" + k
        if f in argv:
            p[k] = float(argv[argv.index(f) + 1])
    if "--no-labels" in argv:
        p["labels"] = 0
    src = frames.OUT / (argv[argv.index("--src") + 1] if "--src" in argv
                        else "processed/default")
    fs = sorted(src.glob("*.fit"))
    if not fs:
        raise SystemExit(f"  nothing in {src}")

    raw_stamps = {r["file"].split("/")[-1].replace(".ARW", ""):
                  (r.get("timestamp_true") or "")[-8:] for r in frames.load()}
    stamps = interpolated_times([f.stem for f in fs], raw_stamps)

    first = argv[argv.index("--from") + 1] if "--from" in argv else None
    if first:
        fs = [f for f in fs if f.stem >= first]
    elif p["count"]:
        n = int(p["count"])
        # Spread evenly over the tail rather than taking the last n. Trimming
        # from the end would cut the diamond ring, which is the payoff; taking
        # every second frame over a shorter window would cut the span. Even
        # sampling keeps both ends and thins the middle, where consecutive
        # frames differ least.
        tail = fs[-max(n, 24):]
        if n < len(tail):
            idx = np.unique(np.round(np.linspace(0, len(tail) - 1, n)).astype(int))
            fs = [tail[i] for i in idx]
        else:
            fs = tail
    fs = fs[::int(p["every"])]

    tw = int(p["tile"])
    h0, w0 = fitsio.read(fs[0])[0].shape[1:]
    # --square crops each frame to 1:1 before tiling, so a 4x4 sheet is square.
    # The window slides horizontally with --xoff because the beads sit off
    # centre; the default keeps the arc and the limb below it.
    crop = None
    if p["square"]:
        side = min(w0, h0)
        x0c = int(round((w0 - side) * np.clip(p["xoff"], 0, 1)))
        y0c = (h0 - side) // 2
        crop = (x0c, y0c, x0c + side, y0c + side)
        h0 = w0 = side
    th = int(round(tw * h0 / w0))
    cols = int(p["cols"]); rows = (len(fs) + cols - 1) // cols
    gap = int(p["gap"])
    W = cols * tw + (cols - 1) * gap
    H = rows * th + (rows - 1) * gap
    print(f"  {len(fs)} tiles, {cols}x{rows}, {tw}x{th} each -> {W}x{H}")

    sheet = Image.new("RGB", (W, H), (0, 0, 0))
    try:
        font = ImageFont.truetype(
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", max(11, tw // 30))
    except OSError:
        font = ImageFont.load_default()

    for i, f in enumerate(fs):
        im = Image.fromarray((load_rgb(f) * 255 + 0.5).astype(np.uint8))
        if crop:
            im = im.crop(crop)
        im = im.resize((tw, th), Image.LANCZOS)
        if p["labels"]:
            d = ImageDraw.Draw(im)
            t = stamps.get(f.stem, f.stem)
            # drawn twice, offset, so it stays readable over a bright bead
            d.text((9, th - 26), t, font=font, fill=(0, 0, 0))
            d.text((8, th - 27), t, font=font, fill=(255, 210, 140))
        sheet.paste(im, ((i % cols) * (tw + gap), (i // cols) * (th + gap)))

    out = frames.MONTAGE
    out.mkdir(parents=True, exist_ok=True)
    stem = out / f"beads_{cols}x{rows}"
    sheet.save(stem.with_suffix(".jpg"), quality=94, subsampling=0)
    sheet.save(stem.with_suffix(".png"))
    print(f"  -> {stem}.jpg  ({stem.with_suffix('.jpg').stat().st_size/1e6:.1f} MB)"
          f"  and .png")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
