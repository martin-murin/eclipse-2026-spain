"""The solar disc at first bite, with its sunspots.

19:38:43 -- under three minutes after first contact. The Moon has taken a small
bite from the limb and the rest of the disc is still there, which is the only
frame in this set where the photosphere can be seen as a surface rather than as
an edge.

Sunspots are low contrast against it, a few per cent, so the disc is rendered
twice: once as it is, and once with the limb darkening divided out. Removing
limb darkening is what makes spots near the edge visible at all -- otherwise
the eye follows the brightness gradient instead of the spots.

    python3 analysis/renders/sunspots.py
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, label

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import common
import fitsio
import discfit

PAD = 60             # margin around the fitted disc, px
WARM = np.array([1.00, 0.78, 0.46])   # the filter renders green; this is a choice
R_SUN_KM = 696_000
R_EARTH_KM = 6_371


def fit_disc(lum):
    """Centre and radius of the solar disc, from its outer edge."""
    g = gaussian_filter(lum, 4)
    thr = np.percentile(g, 99.5) * 0.5
    ys, xs = np.nonzero(g > thr)
    cy, cx = ys.mean(), xs.mean()
    pts = []
    for a in np.linspace(0, 2 * np.pi, 1440, endpoint=False):
        rr = np.arange(min(lum.shape) // 2, 40, -2)
        yy = (cy + rr * np.sin(a)).astype(int)
        xx = (cx + rr * np.cos(a)).astype(int)
        ok = (yy >= 0) & (yy < lum.shape[0]) & (xx >= 0) & (xx < lum.shape[1])
        v = np.where(ok, g[np.clip(yy, 0, lum.shape[0] - 1),
                           np.clip(xx, 0, lum.shape[1] - 1)], 0)
        hit = np.nonzero(v > thr)[0]
        if len(hit):
            pts.append((xx[hit[0]], yy[hit[0]]))
    p = np.array(pts, float)
    return discfit.fit_circle(p[:, 0], p[:, 1])


def main():
    rgb = common.load("calibrated/DSC07042.fit")
    lum = rgb.mean(axis=2)

    cx, cy, r = fit_disc(lum)
    print(f"  disc centre ({cx:.1f}, {cy:.1f})  radius {r:.1f} px")

    h = int(r + PAD)
    crop = rgb[int(cy) - h:int(cy) + h, int(cx) - h:int(cx) + h]
    cl = crop.mean(axis=2)
    yy, xx = np.mgrid[0:crop.shape[0], 0:crop.shape[1]]
    rad = np.hypot(xx - h, yy - h)
    disc = rad < r * 0.995

    out = common.OUT / "figures"
    out.mkdir(parents=True, exist_ok=True)

    km_px = R_SUN_KM / r
    print(f"  plate scale {954 / r:.2f} arcsec/px = {km_px:.0f} km/px")

    # The solar filter leaves a strong green cast with no physical meaning, so
    # the disc is built from luminance and given a colour, as e06's discs are.
    hi = np.percentile(cl[disc], 99.5)
    v = np.clip(cl / hi, 0, 1)[..., None] ** (1 / 2.2) * WARM
    Image.fromarray((np.clip(v, 0, 1) * 255).astype(np.uint8)).save(out / "firstbite.png")

    # Limb darkening removed: divide by the azimuthal median at each radius, so
    # the disc flattens and only what varies WITH azimuth is left -- the spots.
    prof = np.zeros_like(cl)
    step = 2.0
    for r0 in np.arange(0, r, step):
        ring = (rad >= r0) & (rad < r0 + step) & disc
        if ring.sum() > 50:
            prof[ring] = np.median(cl[ring])
    flat = np.where((prof > 0) & disc, cl / np.maximum(prof, 1e-12), np.nan)

    good = np.isfinite(flat)
    lo, hig = np.nanpercentile(flat[good], [0.5, 99.5])
    f = np.clip((flat - lo) / (hig - lo), 0, 1)
    # Outside the disc there is no measurement. Filling it black drew a heavy
    # frame around the picture and pulled the eye to the edge; filling it with
    # the disc's own level leaves the spots as the only thing to look at.
    f[~good] = float(np.nanmedian(f[good]))
    Image.fromarray((f * 255).astype(np.uint8)).save(out / "firstbite-flattened.png")

    # Spot groups. The Moon's bite is also dark, so any region reaching the
    # outer disc is discarded -- a bite is contiguous with the limb, a spot is
    # not.
    lab, n = label(good & (flat < 0.94))
    groups = []
    for i in range(1, n + 1):
        m = lab == i
        if m.sum() < 6:
            continue
        if rad[m].max() > r * 0.95:
            continue
        ys, xs = np.nonzero(m)
        groups.append({"px": int(m.sum()),
                       "x": float(xs.mean()), "y": float(ys.mean()),
                       "extent_km": float(max(np.ptp(xs), np.ptp(ys)) * km_px),
                       "depth": float(1 - flat[m].min())})
    groups.sort(key=lambda g: -g["px"])

    print(f"  {crop.shape[1]}x{crop.shape[0]} crop, {len(groups)} spot groups")
    for g in groups[:6]:
        print(f"      {g['px']:5d} px   {g['extent_km']:7.0f} km across "
              f"({g['extent_km'] / (2 * R_EARTH_KM):4.2f} Earth diameters)"
              f"   {g['depth'] * 100:4.1f}% below the disc")

    if groups:
        big = groups[0]
        half = int(max(110, big["extent_km"] / km_px * 4))
        y0, x0 = int(big["y"]) - half, int(big["x"]) - half
        det = f[max(0, y0):y0 + 2 * half, max(0, x0):x0 + 2 * half]
        det = np.stack([det] * 3, axis=-1)
        # Earth, to scale, drawn beside the group
        er = R_EARTH_KM / km_px
        yy2, xx2 = np.mgrid[0:det.shape[0], 0:det.shape[1]]
        # Upper right, which is disc rather than sky at this crop -- a marker
        # on the black background reads as an object in space.
        ring = np.abs(np.hypot(xx2 - det.shape[1] * 0.84,
                               yy2 - det.shape[0] * 0.16) - er) < 1.2
        det[ring] = [0.15, 0.45, 0.95]
        im = Image.fromarray((np.clip(det, 0, 1) * 255).astype(np.uint8)).resize(
            (det.shape[1] * 4, det.shape[0] * 4), Image.LANCZOS)
        d = ImageDraw.Draw(im)
        d.text((im.width * 0.84 - 16, im.height * 0.16 + er * 4 + 7),
               "Earth", fill=(30, 110, 235))
        im.save(out / "sunspot-detail.png")
        print(f"  -> firstbite.png, firstbite-flattened.png, sunspot-detail.png"
              f"   (Earth drawn at {2 * er:.0f} px)")


if __name__ == "__main__":
    main()
