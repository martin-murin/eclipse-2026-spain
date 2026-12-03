"""Stokes I, Q, U from the four polariser angles, and the polarisation they give.

Each set k, with polariser axis theta_k, records

    I_k = (I + Q cos 2 theta_k + U sin 2 theta_k) / 2

and the four are solved for I, Q, U by least squares, with the angles measured
in 02_lobes.py rather than the nominal 0/45/90/135. The fourth degree of
freedom is the null combination (common.null_vector): whatever lands in it is
noise, and its scatter sets the error bars.

The order of operations is fixed by the camera.

**Clipping.** The D3200 subtracts its black level in camera and clips at zero.
A pixel with no light reads 0 seventy per cent of the time, and the mean of a
faint pixel is not its signal: a clipped distribution's mean responds to the
signal at roughly half rate near zero. The model is a Gaussian, clipped at
zero and rounded, whose width is read noise plus photon noise: the read noise
and pedestal are fitted to the darks per Bayer plane, and the gain, 3.1 e-/DN,
is measured by photon transfer on the lights themselves (photon_transfer()).
Read noise alone over-corrects -- photon noise widens the distribution and
softens the clipping -- and the 1/30-against-1/60 check printed below is what
showed it. The model is inverted only on means over many pixels, since one
pixel's reading cannot be inverted. So each raw plane is shifted onto the Sun-centred grid,
binned BIN x BIN, and the bin means are linearised before anything is added,
subtracted or divided.

**Registration.** Each frame is moved so the Sun sits at the grid centre: the
Moon's fitted centre, less the Moon's offset from the Sun at that frame's time,
from 03_register.py.

**Sky.** After linearising, each bin row has the median of its bins beyond
2.6 lunar radii subtracted. That removes the sky, its gradient toward the
horizon, the sensor's horizontal banding, and the sky's own polarisation, each
frame through its own polariser angle.

**Rungs.** 1/30, 1/60 and 1/125 s each give a full I, Q, U. They are divided by
their nominal exposure, checked against each other for the real exposure
ratio, and combined by inverse variance.

The polarisation is reported in the frame of the Sun: Q_t, the component
tangential to the limb, and U_t, the component at 45 degrees to it. Electron
scattering puts the K-corona's polarisation entirely in Q_t, so Q_t is the
polarised brightness pB, and U_t should be zero everywhere -- the second null
test, after the four-angle one. p = Q_t / I is linear in the data, so unlike
sqrt(Q^2 + U^2) it carries no positive bias from noise.

    python3 analysis/04_stokes.py

Writes measurements/polarisation.json and out/stokes.npz.
"""
import datetime as dt
import json
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.ndimage import shift as nd_shift
from scipy.optimize import least_squares
from scipy.stats import norm

sys.path.insert(0, str(Path(__file__).parent))
import common

BIN = 8                                   # superpixels, 22 arcsec
RUNGS = ("7", "6", "5")
PLANES = {"R": (0, 0), "G1": (0, 1), "G2": (1, 0), "B": (1, 1)}     # camera orientation, RGGB
RINGS = np.round(np.arange(1.04, 2.48, 0.08), 2)                   # solar radii
SECTOR_DEG = 45


# --- clipping ------------------------------------------------------------------

def clipped_mean(s, mu, sigma, gain=np.inf):
    """Mean reading of a pixel with true signal s: max(0, round(s + mu + noise)).

    The noise is read noise plus photon noise, variance sigma^2 + s / gain.
    """
    s = np.atleast_1d(s).astype(float)
    sg = np.sqrt(sigma ** 2 + np.clip(s, 0, None) / gain)
    k = np.arange(1, 60)[:, None]
    m = np.sum(k * (norm.cdf((k + 0.5 - s - mu) / sg) - norm.cdf((k - 0.5 - s - mu) / sg)), axis=0)
    hi = s + mu > 30
    m[hi] = s[hi] + mu
    return m


def photon_transfer(rows):
    """Gain in e-/DN, from the two green pixels of each Bayer cell.

    G1 - G2 cancels the scene and doubles the noise variance; against the mean
    level, the variance per pixel is read^2 + signal / gain. Fitted over
    6-40 DN, above where clipping bends it.
    """
    lv, vr = [], []
    for r in rows:
        x = common.cfa(r)
        g1, g2 = x[0::2, 1::2], x[1::2, 0::2]
        ny, nx = g1.shape[0] // BIN, g1.shape[1] // BIN
        blk = lambda a: a[:ny * BIN, :nx * BIN].reshape(ny, BIN, nx, BIN).transpose(0, 2, 1, 3).reshape(ny, nx, -1)
        lv.append(blk((g1 + g2) / 2).mean(-1).ravel())
        vr.append(blk(g1 - g2).var(-1).ravel() / 2)
    lv, vr = np.concatenate(lv), np.concatenate(vr)
    m = (lv > 6) & (lv < 40)
    a, b = np.linalg.lstsq(np.c_[np.ones(m.sum()), lv[m]], vr[m], rcond=None)[0]
    return float(1 / b), float(a)


def noise_model(master_rows, gain):
    """Pedestal and read noise per Bayer plane, from every dark, hot pixels excluded."""
    d = np.array([common.cfa(r) for r in master_rows])
    hot = d.mean(0) > 5.0
    out = {}
    for nm, (dy, dx) in PLANES.items():
        v = d[:, dy::2, dx::2][:, ~hot[dy::2, dx::2]].ravel()
        p0, mean = float(np.mean(v == 0)), float(v.mean())

        def resid(x):
            mu, sg = x
            return [norm.cdf((0.5 - mu) / sg) - p0, clipped_mean(0.0, mu, sg)[0] - mean]
        mu, sg = least_squares(resid, [0.1, 0.7], bounds=([-2, 0.2], [2, 3])).x
        grid = np.concatenate([np.linspace(-3, 30, 3301), [5000.0]])
        out[nm] = {"mu": float(mu), "sigma": float(sg), "p0": p0, "mean": mean,
                   "s": grid, "m": clipped_mean(grid, mu, sg, gain)}
    return out


def linearise(model, M):
    """True mean signal for a bin mean M of raw readings."""
    return np.interp(M, model["m"], model["s"])


# --- frames --------------------------------------------------------------------

def binsum(a, ny, nx):
    return a[:ny * BIN, :nx * BIN].reshape(ny, BIN, nx, BIN).sum(axis=(1, 3))


def frame(row, ctx):
    """One light, linearised and sky-subtracted on the Sun-centred bin grid, in DN/s.

    Also returns the same without linearisation, for the check in main().
    """
    rung = row["rung"]
    x = common.cfa(row)
    L = common.luminance(row, ctx["master"], ctx["hot"])
    cx, cy, R, rms = common.moon(L)
    t = (dt.datetime.fromisoformat(row["timestamp_true"]) - ctx["tc"]).total_seconds()
    d = ctx["speed_px"] * t * ctx["u"]                    # Moon centre minus Sun centre
    sun = np.array([cx, cy]) - d
    sh = (ctx["C"][1] - sun[1], ctx["C"][0] - sun[0])
    ny, nx = ctx["nbins"]
    lin, raw = {}, {}
    for nm, (dy, dx) in PLANES.items():
        w = (~ctx["hot"][dy::2, dx::2]).astype(np.float32)
        P = binsum(nd_shift(x[dy::2, dx::2] * w, sh, order=1, cval=0), ny, nx)
        D = binsum(nd_shift(ctx["master"][rung][dy::2, dx::2] * w, sh, order=1, cval=0), ny, nx)
        Wt = binsum(nd_shift(w, sh, order=1, cval=0), ny, nx)
        ok = Wt > 0.9 * BIN * BIN
        M = np.where(ok, P / np.maximum(Wt, 1), np.nan)
        Md = np.where(ok, D / np.maximum(Wt, 1), np.nan)
        lin[nm] = linearise(ctx["model"][nm], M) - linearise(ctx["model"][nm], Md)
        raw[nm] = M - Md
    out = []
    for p in (lin, raw):
        Lb = p["R"] + 0.5 * (p["G1"] + p["G2"]) + p["B"]
        sky_cols = np.abs(ctx["xb"] - ctx["C"][0]) > common.SKY_R * R
        Lb = Lb - np.nanmedian(Lb[:, sky_cols], axis=1)[:, None]
        out.append(Lb / float(row["shutter_s"]))
    return out[0], out[1], {"moon": (ctx["C"] + d).tolist(), "R": R, "edge_rms": rms, "t": t}


def main():
    reg = json.loads((common.MEASURE / "registration.json").read_text())
    theta = common.axes()
    n, M = common.null_vector([theta[k] for k in (1, 2, 3, 4)])
    pinv = np.linalg.pinv(M)
    master, hot = common.masters()
    gain, read_var = photon_transfer([r for r in common.lights() if r["rung"] in ("7", "6")])
    print(f"  photon transfer: gain {gain:.2f} e-/DN, read variance {read_var:.3f} DN^2")
    model = noise_model(common.rows("dark"), gain)
    for nm, m in model.items():
        print(f"  clipping {nm:2}: pedestal {m['mu']:+.3f} DN, read noise {m['sigma']:.3f} DN "
              f"(darks: {m['p0']:.3f} at zero, mean {m['mean']:.3f})")

    H, W = 4012 // 2, 6034 // 2
    nbins = (H // BIN, W // BIN)
    C = np.array([BIN * (nbins[1] // 2), BIN * (nbins[0] // 2)], float)    # a bin corner
    xb = (np.arange(nbins[1]) + 0.5) * BIN
    yb = (np.arange(nbins[0]) + 0.5) * BIN
    b = np.radians(reg["motion_pa"])
    ctx = {"master": master, "hot": hot, "model": model, "C": C, "nbins": nbins, "xb": xb,
           "tc": dt.datetime.fromisoformat(common.MID_ECLIPSE),
           "speed_px": common.MOON_SPEED_ARCSEC_S / reg["arcsec_per_px"],
           "u": np.array([-np.sin(b), -np.cos(b)])}

    XB, YB = np.meshgrid(xb, yb)
    rpx, pa = np.hypot(XB - C[0], YB - C[1]), np.degrees(np.arctan2(-(XB - C[0]), -(YB - C[1]))) % 360

    by = defaultdict(dict)
    for r in common.lights():
        if r["rung"] in RUNGS:
            by[r["rung"]][int(r["pol_set"])] = r

    stokes, moons, rawL, linL = {}, [], {}, {}
    for rung in RUNGS:
        Ls, Lraw = [], []
        for k in (1, 2, 3, 4):
            lin, raw, info = frame(by[rung][k], ctx)
            Ls.append(lin); Lraw.append(raw); moons.append(info)
        Ls = np.array(Ls)
        I, Q, U = np.einsum("ij,jyx->iyx", pinv, Ls)
        res = np.einsum("j,jyx->yx", n, Ls)
        stokes[rung] = {"I": I, "Q": Q, "U": U, "res": res}
        linL[rung], rawL[rung] = Ls, np.array(Lraw)
        print(f"  rung {rung} ({by[rung][1]['shutter']}) solved")

    # Moon discs, every frame, on the grid
    Rm = np.mean([m["R"] for m in moons])
    inside_any = np.zeros(nbins, bool)
    inside_all = np.ones(nbins, bool)
    for m in moons:
        dist = np.hypot(XB - m["moon"][0], YB - m["moon"][1])
        inside_any |= dist < m["R"] + 3 + 0.71 * BIN
        inside_all &= dist < m["R"] - 10
    r_sun_px = Rm * common.SUN_RADIUS_ARCSEC / common.MOON_RADIUS_ARCSEC
    rs = rpx / r_sun_px                                   # solar radii from the Sun's centre

    # linearisation check: 1/30 over 1/60, per set, against signal level
    check = []
    level = linL["7"].mean(0) * float(by["7"][1]["shutter_s"]) / 3      # DN per raw pixel at 1/30
    for lo, hi in ((0.1, 0.3), (0.3, 0.6), (0.6, 1.2), (1.2, 2.5), (2.5, 5), (5, 20)):
        m = (level >= lo) & (level < hi) & ~inside_any & (rs < 2.6)
        rl = np.nanmedian(linL["7"][:, m].sum(0)) / np.nanmedian(linL["6"][:, m].sum(0))
        rr = np.nanmedian(rawL["7"][:, m].sum(0)) / np.nanmedian(rawL["6"][:, m].sum(0))
        check.append({"dn_per_pixel": [lo, hi], "bins": int(m.sum()), "ratio_linearised": round(float(rl), 3),
                      "ratio_raw": round(float(rr), 3)})
        print(f"  1/30 vs 1/60 per unit time, {lo:4.1f}-{hi:4.1f} DN/pixel ({m.sum():5d} bins): "
              f"linearised {rl:.3f}, unlinearised {rr:.3f}   (1.000 if linear and exposures exact)")

    # noise per rung from the null combination, by ring; exposure scale vs 1/30
    edges = np.arange(1.0, 3.2, 0.1)
    def ring_sigma(res):
        sig = np.full(nbins, np.nan)
        for lo, hi in zip(edges[:-1], edges[1:]):
            m = (rs >= lo) & (rs < hi) & ~inside_any & np.isfinite(res)
            if m.sum() > 20:
                sig[(rs >= lo) & (rs < hi)] = 1.4826 * np.nanmedian(np.abs(res[m] - np.nanmedian(res[m])))
        return sig
    bright = (~inside_any) & (rs < 1.5) & (rs > 1.06)
    scale = {}
    for rung in RUNGS:
        s = stokes[rung]
        scale[rung] = float(np.nanmedian(s["I"][bright] / stokes["7"]["I"][bright]))
        for kk in ("I", "Q", "U", "res"):
            s[kk] = s[kk] / scale[rung]
        s["sigma_L"] = ring_sigma(s["res"])
        print(f"  rung {rung}: exposure relative to nominal, vs 1/30 s: {scale[rung]:.3f}")

    # combine rungs by inverse variance; cov(I,Q,U) = sigma_L^2 pinv pinv^T
    cov = pinv @ pinv.T
    w = {r: 1.0 / stokes[r]["sigma_L"] ** 2 for r in RUNGS}
    wsum = sum(np.nan_to_num(w[r]) for r in RUNGS)
    comb = {kk: sum(np.nan_to_num(w[r] * stokes[r][kk]) for r in RUNGS) / wsum for kk in ("I", "Q", "U", "res")}
    sigL = 1.0 / np.sqrt(wsum)
    sig = {kk: sigL * np.sqrt(cov[i, i]) for i, kk in enumerate(("I", "Q", "U"))}
    # bins no rung covers (beyond the sensor's edge) are no data, not zero
    covered = np.any([np.isfinite(stokes[r]["I"]) for r in RUNGS], axis=0)
    for kk in comb:
        comb[kk][inside_any | ~covered] = np.nan

    ph = np.radians(pa)
    Qt = -(comb["Q"] * np.cos(2 * ph) + comb["U"] * np.sin(2 * ph))
    Ut = -comb["Q"] * np.sin(2 * ph) + comb["U"] * np.cos(2 * ph)
    sQt = np.sqrt((sig["Q"] * np.cos(2 * ph)) ** 2 + (sig["U"] * np.sin(2 * ph)) ** 2)

    # profiles
    def profile(sel):
        rows_ = []
        for lo, hi in zip(RINGS[:-1], RINGS[1:]):
            m = sel & (rs >= lo) & (rs < hi) & np.isfinite(comb["I"])
            if m.sum() < 5:
                continue
            I_, Qt_, Ut_ = comb["I"][m].sum(), Qt[m].sum(), Ut[m].sum()
            e = np.sqrt((sQt[m] ** 2).sum())
            rows_.append({"r": [float(lo), float(hi)], "bins": int(m.sum()), "I": float(I_ / m.sum()),
                          "pB": float(Qt_ / m.sum()), "p": float(Qt_ / I_), "u": float(Ut_ / I_),
                          "p_err": float(e / I_), "null4": float(np.nansum(comb["res"][m]) / I_)})
        return rows_
    allp = profile(np.ones(nbins, bool))
    sectors = {}
    for s0 in range(0, 360, SECTOR_DEG):
        sectors[f"{s0}-{s0 + SECTOR_DEG}"] = profile((pa >= s0) & (pa < s0 + SECTOR_DEG))

    print("  r (R_sun)    I (DN/s)   pB (DN/s)   p = Qt/I        Ut/I     null/I")
    for x in allp:
        print(f"  {x['r'][0]:.2f}-{x['r'][1]:.2f}  {x['I']:9.1f}  {x['pB']:9.1f}   {x['p']:.3f} ± {x['p_err']:.3f}   "
              f"{x['u']:+.3f}   {x['null4']:+.3f}")

    disc = {kk: float(np.nanmean(stokes["7"][kk][inside_all])) for kk in ("I", "Q", "U")}
    near = allp[0]["I"]
    print(f"  Moon's disc (1/30 s): I {disc['I']:.1f} DN/s = {disc['I'] / near:.3f} of the corona at "
          f"{allp[0]['r'][0]}-{allp[0]['r'][1]} R_sun; Q {disc['Q']:+.1f}, U {disc['U']:+.1f} DN/s")

    out = {"bin_superpixels": BIN, "arcsec_per_bin": round(BIN * reg["arcsec_per_px"], 2),
           "sun_radius_px": round(r_sun_px, 2), "axes_deg": theta, "null_vector": n.round(4).tolist(),
           "gain_e_per_dn": round(gain, 3),
           "clipping": {k: {"pedestal_dn": round(v["mu"], 3), "read_noise_dn": round(v["sigma"], 3)} for k, v in model.items()},
           "linearity_check": check, "exposure_scale_vs_1_30": scale,
           "moon_disc_dn_s": disc, "moon_disc_over_inner_corona": round(disc["I"] / near, 4),
           "profile": allp, "sectors": sectors,
           "position_angle": "image, counterclockwise from up; p and pB are the tangential component"}
    (common.MEASURE / "polarisation.json").write_text(json.dumps(out, indent=1) + "\n")
    np.savez_compressed(common.OUT / "stokes.npz", I=comb["I"], Q=comb["Q"], U=comb["U"], Qt=Qt, Ut=Ut,
                        null=comb["res"], sigma_I=sig["I"], sigma_Qt=sQt, rs=rs, pa=pa,
                        moon=inside_any, moon_all=inside_all, bin=BIN, sun_radius_px=r_sun_px,
                        # 1/30 s alone, Moon not masked: the light on the disc, for 05_halo.py
                        I7=stokes["7"]["I"], Q7=stokes["7"]["Q"], U7=stokes["7"]["U"],
                        moon7=np.array([m["moon"] for m in moons[:4]]), moon_r=Rm,
                        sky_x_px=common.SKY_R * Rm, centre=C, arcsec_per_px=reg["arcsec_per_px"])
    print("  -> measurements/polarisation.json, out/stokes.npz")


if __name__ == "__main__":
    main()
