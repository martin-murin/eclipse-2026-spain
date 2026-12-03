"""Electron density and scale-height temperature, from the polarised brightness.

pB is the K-corona alone: dust-scattered F-corona light is unpolarised this
close to the Sun, and so is the sky. At projected distance rho, pB is the
line-of-sight integral of the electron density times Thomson scattering of
the limb-darkened photosphere (van de Hulst 1950):

    pB(rho) ~ rho^2 Int n(r) [(1 - u) A(r) + u B(r)] dr / (r sqrt(r^2 - rho^2))

with A and B the geometric factors of a disc of angular radius asin(1/r) seen
from the electron, and limb darkening u = 0.63. The density is written as a
sum of power laws, n(r) = sum c_k r^-k with c_k >= 0, and fitted to pB through
this integral -- the usual way, since the inversion itself is unstable.

There is no absolute calibration -- no D3200 frame of the uneclipsed Sun -- so
n(r) is relative. One scale is shared by every sector, so the sectors can be
compared with each other.

The shape alone gives a temperature. For a static, isothermal corona held up by
its own pressure,

    d ln n / d(1/r) = mu m_H G M_sun / (k T R_sun) = 1.387e7 K / T     (mu = 0.6)

so the slope of ln n against 1/r is a temperature. It is the scale-height
temperature: meaningful where the plasma is close to hydrostatic, in closed
streamers, and an upper limit on the electrons' own where it flows outward.

The whole-ring profile is the measurement. Per sector, pB carries the
redistributed corona light seen on the Moon's disc: it is polarised 14 per
cent at one fixed angle, which projects to +/-14 per cent of its intensity on
opposite sides of the Sun and cancels around a full ring.

    python3 analysis/05_density.py

Writes measurements/density.json.
"""
import json
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import nnls

sys.path.insert(0, str(Path(__file__).parent))
import common

U_LIMB = 0.63                          # visible-light limb darkening
T_CONST = 1.387e7                      # mu m_H G M_sun / (k R_sun), mu = 0.6, K
BASES = ((2, 4, 6, 8, 12, 16), (2, 3, 5, 7, 10, 14), (1, 3, 6, 9, 12, 18))
FIT_R = (1.06, 2.40)
REPORT_R = np.round(np.arange(1.10, 2.01, 0.1), 2)
SYS_FLOOR = 0.03                       # relative error floor on pB: the linearity systematic


def geometry(r):
    """van de Hulst's A(r) and B(r), for a uniform and a fully darkened disc."""
    s = 1.0 / r
    c = np.sqrt(1 - s ** 2)
    lg = np.log((1 + s) / c)
    A = c * s ** 2
    B = -0.125 * (1 - 3 * s ** 2 - (c ** 2 / s) * (1 + 3 * s ** 2) * lg)
    return A, B


def kernel(rho, k):
    """pB at each rho for n = r^-k, up to a constant: the line-of-sight integral over z."""
    z = np.concatenate([[0.0], np.geomspace(1e-4, 60.0, 4000)])
    out = []
    for p in np.atleast_1d(rho):
        r = np.sqrt(p ** 2 + z ** 2)
        A, B = geometry(r)
        f = r ** (-float(k)) * ((1 - U_LIMB) * A + U_LIMB * B) * (p / r) ** 2
        out.append(2 * np.trapezoid(f, z))
    return np.array(out)


def fit(rho, pB, err, basis):
    G = np.stack([kernel(rho, k) for k in basis], axis=1)
    w = 1.0 / err
    c, _ = nnls(G * w[:, None], pB * w)
    return c, G @ c


def density(r, c, basis):
    return sum(ci * r ** (-float(k)) for ci, k in zip(c, basis))


def temperature(r, c, basis):
    """T from d ln n / d(1/r) = -r^2 d ln n / dr."""
    n = density(r, c, basis)
    dn = sum(-k * ci * r ** (-float(k) - 1) for ci, k in zip(c, basis))
    return T_CONST / (-(r ** 2) * dn / n)


def profile_arrays(prof):
    rho = np.array([np.mean(x["r"]) for x in prof])
    pB = np.array([x["pB"] for x in prof])
    err = np.array([x["p_err"] * x["I"] for x in prof])
    err = np.sqrt(err ** 2 + (SYS_FLOOR * pB) ** 2)
    m = (rho >= FIT_R[0]) & (rho <= FIT_R[1]) & (pB > 0)
    return rho[m], pB[m], err[m]


def main():
    A, B = geometry(np.array([20.0]))
    assert abs(B[0] / A[0] - 2 / 3) < 0.01, "B/A must tend to 2/3 far from the Sun"
    P = json.loads((common.MEASURE / "polarisation.json").read_text())
    profiles = {"whole corona": P["profile"], **{f"PA {k}": v for k, v in P["sectors"].items()}}

    out = {"limb_darkening_u": U_LIMB, "mu": 0.6, "fit_r": FIT_R, "bases": BASES, "sys_floor": SYS_FLOOR,
           "profiles": {}}
    ref = None
    for name, prof in profiles.items():
        rho, pB, err = profile_arrays(prof)
        fits = []
        for basis in BASES:
            c, model = fit(rho, pB, err, basis)
            chi2 = float(np.sum(((pB - model) / err) ** 2) / max(len(rho) - np.count_nonzero(c), 1))
            fits.append((basis, c, model, chi2))
        basis, c, model, chi2 = fits[0]
        if ref is None:                                   # one density scale for every profile
            ref = density(1.1, c, basis)
        T = np.array([[temperature(r, cc, b) for r in REPORT_R] for b, cc, _, _ in fits])
        n = np.array([[density(r, cc, b) / ref for r in REPORT_R] for b, cc, _, _ in fits])
        out["profiles"][name] = {
            "rho": rho.round(3).tolist(), "pB": pB.round(3).tolist(), "pB_err": err.round(3).tolist(),
            "model": model.round(3).tolist(), "chi2_reduced": round(chi2, 2),
            "terms": {f"r^-{k}": float(ci) for k, ci in zip(basis, c) if ci > 0},
            "r": REPORT_R.tolist(), "n_rel": n[0].round(4).tolist(),
            "n_rel_range": [n.min(0).round(4).tolist(), n.max(0).round(4).tolist()],
            "T_MK": (T[0] / 1e6).round(2).tolist(),
            "T_MK_range": [(T.min(0) / 1e6).round(2).tolist(), (T.max(0) / 1e6).round(2).tolist()]}
        print(f"  {name:13} chi2 {chi2:5.2f}  terms {[k for k, ci in zip(basis, c) if ci > 0]}  "
              f"T(MK) at " + " ".join(f"{r:.1f}:{t / 1e6:.2f}" for r, t in zip(REPORT_R[::2], T[0][::2])) +
              f"   n(1.1)/n_whole(1.1) {n[0][0]:.2f}")
    (common.MEASURE / "density.json").write_text(json.dumps(out, indent=1) + "\n")
    print("  -> measurements/density.json")


if __name__ == "__main__":
    main()
