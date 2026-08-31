#!/usr/bin/env python3
"""Align, crop and stretch in one pass. The only images kept.

    python3 analysis/03_process.py
    python3 analysis/03_process.py --w 1600 --h 1200 --mid 0.0005

Reads out/calibrated/ and out/shifts.json, writes out/processed/. Full-frame
intermediates are never stored: each stage is 18 GB at full resolution and the
whole chain runs in a couple of minutes, so the crop is the only thing worth
keeping on disk. calibrated/ is a cache too -- ten minutes from the raws.

ORDER: SHIFT, CROP, THEN STRETCH

  The shift is sub-pixel, so it interpolates, and interpolation belongs in
  linear light. Stretching first would interpolate between values that have
  already been through a non-linear curve, which is not the same thing and is
  wrong in the direction that matters -- it biases the bright edges, which here
  is the entire subject.

WHAT THE CROP IS CENTRED ON

  The mean disc centre across the sequence, not the beads. The beads move as
  the Moon uncovers them -- that motion is the subject and must survive; the
  Moon is the thing that should hold still. Centring on the beads would remove
  the very thing being photographed.

  The window is offset toward the limb where the beads are, so they sit inside
  the frame rather than at its edge.

GREEN, AND WHY IT IS A CHOICE

  The flats were shot on blue twilight sky, which leaves a green cast. SCNR
  removes it by pulling any green above the red/blue average back down to that
  average -- Siril's `rmgreen` type 0, and the same filter as PixInsight's SCNR.

  It is applied AFTER the stretch, as SCNR normally is: the operation compares
  channels against each other, and the comparison that matters is the one you
  see, not the one in linear light.

  `--green 0` keeps the cast. That is not a mistake mode. The chromosphere is
  far redder than anything else here and SCNR takes some of that separation
  with it, so a version with the cast intact can hold colour the corrected one
  loses -- the same trade already made deliberately on some e07a frames.
"""
import json
import sys

import numpy as np
from scipy.ndimage import shift as ndshift, gaussian_filter, binary_dilation

import fitsio
import frames
import siril

DEFAULTS = dict(w=1200, h=900, mid=0.001, lo=0.0, hi=1.0, green=1.0,
                clean=0.0, bead_thr=0.004, halo_px=40.0, glare_blur=25.0,
                offset=1.0, ghs=0.0, ghs_d=10.0, ghs_b=0.04, ghs_sp=0.148,
                ghs_lp=0.0, ghs_hp=1.0)

# Frames with no bead at all: max <= 0.042 and not one pixel above 0.05. The
# photosphere first breaks through at DSC07242.
BEAD_FREE = 15


def static_corona(fs, shifts, box, n):
    """Average the frames taken before the first bead appeared.

    The corona does not change in 8 s, so averaging registered frames of it is
    free signal: n frames means sqrt(n) less noise, and every pixel still comes
    from this data.

    ONLY the bead-free frames, and that restriction is the whole point. The
    bead scatters light across the entire frame -- measured, its halo still
    exceeds the corona itself 1200 px out -- so a frame containing a bead
    carries that glow everywhere. Averaging all 37 would paint a halo into the
    early frames where physically there was none, which is a worse error than
    the noise it removes.
    """
    x0, y0, W, H = box
    acc = None
    for f in fs[:n]:
        dy, dx = shifts[f.stem]
        g = fitsio.read(f)[0].astype(np.float32)
        g = np.stack([ndshift(c, (dy, dx), order=1, mode="constant", cval=0.0)
                      for c in g])[:, y0:y0 + H, x0:x0 + W]
        acc = g if acc is None else acc + g
    return acc / n


def composite(frame, corona, p):
    """Clean corona underneath, this frame's own bead and glare on top.

    The frame is split into what changes and what does not:

      bead   bright, sharp, different every frame -- taken from the frame as-is
      glare  the bead's scattered light: broad, smooth, and REAL for this frame,
             so it must not be removed. Being smooth, it survives a heavy blur
             while the per-pixel noise does not
      rest   corona and sky, identical in every frame -- taken from the stack

    Blurring the difference rather than the frame is what keeps this honest:
    nothing is invented, the smooth component is simply measured with the noise
    averaged out of it.
    """
    d = frame - corona
    lum = d.mean(axis=0)
    bead = binary_dilation(lum > p["bead_thr"],
                           iterations=int(p["halo_px"]))
    # Estimate the smooth glare from outside the bead only, so the bead's own
    # brightness cannot bleed into the estimate and inflate the halo.
    keep = (~bead).astype(np.float32)
    num = gaussian_filter(d * keep[None], (0, p["glare_blur"], p["glare_blur"]))
    den = gaussian_filter(keep, p["glare_blur"])
    glare = num / np.maximum(den, 1e-6)
    out = corona + glare
    # Feather the bead back in, so the join is not a visible edge.
    soft = gaussian_filter(bead.astype(np.float32), p["halo_px"] / 3)
    soft = np.clip(soft, 0, 1)[None]
    return out * (1 - soft) + frame * soft


def scnr(rgb, amount=1.0):
    """SCNR average neutral: pull green down to the mean of red and blue.

    Reimplemented rather than shelled out to Siril's `rmgreen` so the whole
    chain stays one pass over the array -- writing 37 frames out and back for
    one channel operation would cost more than the operation.

    Lightness is preserved the way Siril does it by default: the pixel is
    rescaled so its luminance is unchanged, otherwise removing green also
    darkens everything that had any.
    """
    r, g, b = rgb
    lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
    capped = np.minimum(g, 0.5 * (r + b))
    g2 = g + amount * (capped - g)
    out = np.stack([r, g2, b])
    lum2 = 0.2126 * out[0] + 0.7152 * out[1] + 0.0722 * out[2]
    return out * np.where(lum2 > 1e-9, lum / np.maximum(lum2, 1e-9), 1.0)


def mtf(x, lo, mid, hi):
    """Siril's midtone transfer function, so the result matches `mtf` exactly."""
    x = np.clip((x - lo) / (hi - lo), 0.0, 1.0)
    return np.where(x <= 0, 0.0, ((mid - 1) * x) / ((2 * mid - 1) * x - mid))


def main(argv):
    p = dict(DEFAULTS)
    for k in p:
        f = "--" + k
        if f in argv:
            p[k] = float(argv[argv.index(f) + 1])
    W, H = int(p["w"]), int(p["h"])

    if not frames.SHIFTS.exists():
        raise SystemExit(f"  {frames.SHIFTS} missing -- run 02_align.py")
    S = json.loads(frames.SHIFTS.read_text())
    shifts, cxm, cym = S["shifts_dy_dx"], *S["centre_mean"]
    rad = S["radius_mean"]

    # The beads sit up and to the right of centre; put the window over them
    # while keeping a good arc of limb in view.
    # --offset 0 centres on the disc instead of on the beads. A bead-centred
    # window is right for a picture of the beads; a disc-centred one is right
    # when the whole Moon has to be in frame, as it does for a composite that
    # puts the eclipse at its centre.
    bx, by = 4120.0, 2140.0
    ox = np.clip(bx - cxm, -W / 3, W / 3) * p["offset"]
    oy = np.clip(by - cym, -H / 3, H / 3) * p["offset"]
    x0, y0 = int(round(cxm + ox - W / 2)), int(round(cym + oy - H / 2))
    print(f"  disc centre (mean) ({cxm:.0f}, {cym:.0f})  r={rad:.0f}")
    print(f"  crop {W}x{H} at ({x0}, {y0}) -- offset ({ox:+.0f}, {oy:+.0f}) "
          f"toward the beads")
    print(f"  mtf {p['lo']:g} {p['mid']:g} {p['hi']:g}")
    print(f"  green: {'SCNR average neutral, amount ' + format(p['green'], 'g')
                     if p['green'] > 0 else 'left as shot'}\n")

    fs = sorted(frames.CALIBRATED.glob("*.fit"))
    name = (argv[argv.index("--name") + 1] if "--name" in argv
            else ("processed-clean" if p["clean"] else "processed"))
    dest = frames.OUT / name
    dest.mkdir(parents=True, exist_ok=True)
    corona = None
    if p["clean"]:
        print(f"  static corona from the first {BEAD_FREE} (bead-free) frames"
              f" -- sqrt({BEAD_FREE}) = {BEAD_FREE ** 0.5:.1f}x less noise")
        corona = static_corona(fs, shifts, (x0, y0, W, H), BEAD_FREE)
    for f in fs:
        if f.stem not in shifts:
            raise SystemExit(f"  no shift recorded for {f.stem}")
        dy, dx = shifts[f.stem]
        g = fitsio.read(f)[0].astype(np.float32)
        # order=1 keeps it honest: a cubic kernel can overshoot at the bead's
        # edge, inventing a dark rim around the brightest thing in the frame.
        g = np.stack([ndshift(c, (dy, dx), order=1, mode="constant", cval=0.0)
                      for c in g])
        g = g[:, y0:y0 + H, x0:x0 + W]
        if g.shape[1:] != (H, W):
            raise SystemExit(f"  crop fell outside the frame for {f.stem}")
        if corona is not None:
            g = composite(g, corona, p)
        if p["ghs"]:
            # Written linear; Siril applies the whole stretch chain below.
            fitsio.write(dest / f"{f.stem}.fit", g.astype(np.float32))
        else:
            out = mtf(g, p["lo"], p["mid"], p["hi"])
            if p["green"] > 0:
                out = np.clip(scnr(out, p["green"]), 0.0, 1.0)
            fitsio.write(dest / f"{f.stem}.fit", out.astype(np.float32))

    if p["ghs"]:
        # mtf -> GHS -> SCNR, in Siril, because GHS is Siril's own transform and
        # reimplementing it here would be a second implementation to keep in
        # step with the first. One invocation for all frames: the per-frame cost
        # is the file, not the process.
        print(f"  stretch: mtf 0 {p['mid']:g} 1 -> ght D={p['ghs_d']:g} "
              f"B={p['ghs_b']:g} SP={p['ghs_sp']:g} -> rmgreen")
        cmds = ["set32bits", "setext fit"]
        for f in sorted(dest.glob("*.fit")):
            cmds += [f"load {f}",
                     f"mtf {p['lo']:g} {p['mid']:g} {p['hi']:g}",
                     f"ght -D={p['ghs_d']:g} -B={p['ghs_b']:g} "
                     f"-SP={p['ghs_sp']:g} -LP={p['ghs_lp']:g} -HP={p['ghs_hp']:g}"]
            if p["green"] > 0:
                cmds.append("rmgreen 0")
            cmds.append(f"save {f.with_suffix('')}")
        siril.run(cmds, cwd=frames.SCRATCH, log="ghs.log", quiet=True)
    (dest / "params.txt").write_text(
        "\n".join(f"{k} = {v}" for k, v in p.items())
        + f"\ncrop_x0 = {x0}\ncrop_y0 = {y0}\n"
          f"aligned_on = lunar disc, centre {cxm:.1f},{cym:.1f}\n")
    print(f"  -> {dest}  ({len(fs)} frames, {W}x{H})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
