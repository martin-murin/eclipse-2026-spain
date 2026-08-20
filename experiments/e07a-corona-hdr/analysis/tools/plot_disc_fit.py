#!/usr/bin/env python3
"""Plot the fitted lunar disc over each rung, so the fit can be checked by eye.

    python3 analysis/tools/plot_disc_fit.py             the aligned r_light_ set
    python3 analysis/tools/plot_disc_fit.py --raw       the unaligned stacks

Writes out/disc-fit/<rung>_fit.png — one panel per rung showing:

    the image, log-stretched so the limb is visible
    the detected edge points, one per ray                    (small dots)
    the fitted circle                                        (solid)
    the mean fitted circle across all rungs                  (dashed)

and out/disc-fit/summary.png — radius and centre versus exposure, plus the
deviation of each edge point from its fitted circle as a function of angle.

That last panel is the one worth looking at. A flat scatter means the disc is
circular and the fit is honest. A two-lobed sine means it is elliptical -- and
since the Moon is not, that is glare eating the limb asymmetrically, more on
whichever side the corona is brighter.

Nothing here modifies any data. It only draws.
"""
import sys
from pathlib import Path as _P
sys.path.insert(0, str(_P(__file__).resolve().parent.parent))
from pathlib import Path

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import align
import discfit
import fitsio
import frames

RAYS = discfit.RAYS
OUT = frames.OUT / "disc-fit"
LABEL = {1: "ev-06  1/4000", 2: "ev-03  1/500", 3: "ev+00  1/60",
         4: "ev+03  1/8", 5: "ev+06  1s"}





def main(argv):
    raw = "--raw" in argv
    d = frames.OUT / "merge" / "inputs"
    files = [d / f"{frames.rung_name(ev)}_linear.fit" for ev, _ in frames.RUNGS]
    files = [f for f in files if f.exists()]
    if not files:
        raise SystemExit(f"  nothing found in {d} -- run 03_shifts.py first")
    # by default show the rungs AS THE MERGE SEES THEM, i.e. with shifts.json
    # applied; --raw shows them unaligned, which is what the spread looks like
    # before registration
    shifts = {}
    sj = frames.OUT / "merge" / "shifts.json"
    if not raw and sj.exists():
        import json
        shifts = json.loads(sj.read_text())["shifts_dy_dx"]
    OUT.mkdir(parents=True, exist_ok=True)

    step = 2
    res = []
    for i, f in enumerate(files, 1):
        full = fitsio.read(f)[0].mean(axis=0).astype(np.float32)
        s = shifts.get(f.stem.replace("_linear", ""))
        if s:
            full = align.move(full, *s)
        g = full[::step, ::step]
        pts, angs = discfit.edge_points(g, step)
        cx, cy, r, p, a, dev, dropped = discfit.robust(pts, angs)
        exp = float(fitsio.read(f)[1].get("EXPTIME", 0) or 0)
        res.append(dict(name=LABEL.get(i, f.name), exp=exp, cx=cx, cy=cy, r=r,
                        pts=p, ang=a, dev=dev, dropped=dropped, g=g, step=step))
        print(f"  {LABEL.get(i, f.name):16} centre=({cx:7.1f},{cy:7.1f})  r={r:6.1f}  "
              f"median|dev|={np.median(np.abs(dev)):5.2f}  dropped={dropped}")

    rmean = np.mean([x["r"] for x in res])
    cxm = np.mean([x["cx"] for x in res]); cym = np.mean([x["cy"] for x in res])

    for x in res:
        g = x["g"]; s = x["step"]
        fig, ax = plt.subplots(figsize=(9, 9))
        v = np.log1p(np.clip(g, 0, None))
        ax.imshow(v, cmap="gray", origin="upper",
                  vmin=np.percentile(v, 20), vmax=np.percentile(v, 99.9),
                  extent=[0, g.shape[1]*s, g.shape[0]*s, 0])
        ax.scatter(x["pts"][:, 0], x["pts"][:, 1], s=1.5, c="#ff4444",
                   label=f'edge points ({len(x["pts"])})')
        t = np.linspace(0, 2*np.pi, 400)
        ax.plot(x["cx"]+x["r"]*np.cos(t), x["cy"]+x["r"]*np.sin(t), "-",
                c="#33ddff", lw=1.4, label=f'fit  r={x["r"]:.1f}')
        ax.plot(cxm+rmean*np.cos(t), cym+rmean*np.sin(t), "--",
                c="#ffcc33", lw=1.0, label=f"mean of all rungs  r={rmean:.1f}")
        ax.plot([x["cx"]], [x["cy"]], "+", c="#33ddff", ms=12)
        m = x["r"]*2.2
        ax.set_xlim(x["cx"]-m, x["cx"]+m); ax.set_ylim(x["cy"]+m, x["cy"]-m)
        ax.set_title(f'{x["name"]}   centre=({x["cx"]:.1f}, {x["cy"]:.1f})  '
                     f'r={x["r"]:.1f} px', fontsize=11)
        ax.legend(loc="upper right", fontsize=8, framealpha=0.8)
        ax.set_xlabel("x (px)"); ax.set_ylabel("y (px)")
        p = OUT / f'{x["name"].split()[0]}_fit.png'
        fig.savefig(p, dpi=110, bbox_inches="tight"); plt.close(fig)
        print(f"    -> {p.name}")

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.6))
    e = [x["exp"] for x in res]
    axes[0].semilogx(e, [x["r"] for x in res], "o-")
    axes[0].set_xlabel("exposure (s)"); axes[0].set_ylabel("fitted radius (px)")
    axes[0].set_title("radius vs exposure\n(shrinking = glare, not scale)")
    axes[0].grid(alpha=.3)
    axes[1].plot([x["cx"] for x in res], [x["cy"] for x in res], "o-")
    for x in res:
        axes[1].annotate(x["name"].split()[0], (x["cx"], x["cy"]),
                         fontsize=7, xytext=(4, 4), textcoords="offset points")
    axes[1].set_xlabel("centre x (px)"); axes[1].set_ylabel("centre y (px)")
    axes[1].set_title("fitted centres\n(spread = residual misalignment)")
    axes[1].grid(alpha=.3); axes[1].invert_yaxis()
    for x in res:
        axes[2].plot(np.degrees(x["ang"]), x["dev"], ".", ms=1.5,
                     label=x["name"].split()[0])
    axes[2].axhline(0, c="k", lw=.6)
    axes[2].set_xlabel("angle (deg)"); axes[2].set_ylabel("deviation from circle (px)")
    axes[2].set_title("roundness\n(flat = circular, two lobes = elliptical)")
    axes[2].legend(fontsize=7, ncol=2); axes[2].grid(alpha=.3)
    fig.tight_layout()
    fig.savefig(OUT / "summary.png", dpi=110, bbox_inches="tight"); plt.close(fig)
    print(f"    -> summary.png\n\n  {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
