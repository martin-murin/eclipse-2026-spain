"""Fit the lunar disc: centre and radius, by least squares on the limb.

USED FOR TWO THINGS

  1. The merge masks the disc out. The rungs disagree about where the limb is --
     glare shrinks the apparent disc by 17 px between 1/4000 and 1 s, and it is
     about 1% elliptical -- so the merged edge is a blend of five boundaries
     and shows as a rim of junk after detail enhancement. Pellett's recipe says
     it plainly: "add a black disk to mask misalignments."

  2. Grading alignment. A correlation-based method cannot grade itself: the
     residual test is circular, because the shift was chosen to minimise it.
     Fitting discs and asking whether their centres agree is independent of how
     the shift was found, and it is what caught two wrong conclusions here.

  Registration itself does NOT use this -- see align.py.

RELIABILITY

  Report the MEDIAN deviation, not the RMS. One failed ray put a 667 px outlier
  into an otherwise 2.6 px fit and made the best rung look like the worst.
  robust() drops outliers and refits.
"""

import numpy as np

RAYS = 720          # rays cast outward from the estimated centre to find the limb


def fit_circle(x, y):
    A = np.c_[2 * x, 2 * y, np.ones(len(x))]
    sol, *_ = np.linalg.lstsq(A, x ** 2 + y ** 2, rcond=None)
    cx, cy = sol[0], sol[1]
    return cx, cy, np.sqrt(sol[2] + cx ** 2 + cy ** 2)


def edge_points(g, step):
    thr = np.percentile(g, 99.5)
    ys, xs = np.nonzero(g > thr)
    cy0, cx0 = ys.mean(), xs.mean()
    maxr = int(min(cy0, cx0, g.shape[0] - cy0, g.shape[1] - cx0)) - 2
    rr = np.arange(10, maxr)
    pts, angs = [], []
    for a in np.linspace(0, 2 * np.pi, RAYS, endpoint=False):
        yy = (cy0 + rr * np.sin(a)).astype(int)
        xx = (cx0 + rr * np.cos(a)).astype(int)
        d = np.diff(g[yy, xx])
        k = int(np.argmax(d[:len(d) // 2]))
        if d[k] > 0:
            pts.append((xx[k] * step, yy[k] * step))
            angs.append(a)
    return np.array(pts, float), np.array(angs)


def robust(pts, angs, iters=3, keep=3.0):
    """Fit, drop points far from the circle, refit. One failed ray otherwise
    drags the whole fit -- ev-06 had a single 667 px outlier against a median
    deviation of 2.6 px."""
    p, a = pts, angs
    for _ in range(iters):
        cx, cy, r = fit_circle(p[:, 0], p[:, 1])
        dev = np.hypot(p[:, 0] - cx, p[:, 1] - cy) - r
        s = 1.4826 * np.median(np.abs(dev - np.median(dev))) + 1e-9
        m = np.abs(dev) < keep * s
        if m.all() or m.sum() < 100:
            break
        p, a = p[m], a[m]
    cx, cy, r = fit_circle(p[:, 0], p[:, 1])
    dev = np.hypot(p[:, 0] - cx, p[:, 1] - cy) - r
    return cx, cy, r, p, a, dev, len(pts) - len(p)

