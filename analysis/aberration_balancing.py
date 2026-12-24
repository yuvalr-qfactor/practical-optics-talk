#!/usr/bin/env python3
"""Aberration balancing with catalogue singlets: exact on-axis ray trace.

The idea: at a given f-number the third-order longitudinal spherical aberration of
a thin lens in collimated light is  LSA = k f / N²,  with k set by the shape and
orientation and the sign following the sign of f. Lenses that all work at the same
f-number (a beam expander, or an objective built so) cancel when  Σ k_i f_i = 0.

This script, for N-BK7 at 852 nm:
  1. finds k for six shapes by exact trace at f/20 (and at 546.1 nm, as a check
     against the classic thin-lens values 0.272 / 0.403 / 1.069);
  2. scans the focal-length ratio of a Galilean expander (plano-concave flat side
     first, then plano-convex convex side out) and finds where W040 changes sign;
  3. traces three systems built from catalogue-type singlets:
        a) 4x expander:   -20 mm plano-concave + 80 mm plano-convex, out Ø20 mm (f/4)
        b) 2.7x expander: -20 mm plano-concave + 54 mm biconvex,     out Ø16.4 mm (f/3.3)
        c) f/2 objective, EFL 25 mm: -25 mm plano-concave + two 50 mm plano-convex
     and, for comparison, the same lenses in the wrong orientation and a single
     plano-convex lens of the same focal length and f-number.

Wavefront error: for focusing systems, optical path to the paraxial focus through
each ray's exit point (exact to second order in the ray error); for afocal systems,
the eikonal on a plane after the last surface. W(ρ) is fitted with even powers of ρ
up to ρ¹⁰ over the pupil (area-weighted); "RMS" removes piston and ρ² (best focus,
or best collimation by adjusting the spacing). Values in waves at 852 nm.

Run: python3 analysis/aberration_balancing.py
"""
import numpy as np


def n_bk7(lam_um):
    l2 = lam_um ** 2
    return np.sqrt(1 + 1.03961212 * l2 / (l2 - 0.00600069867) + 0.231792344 * l2 / (l2 - 0.0200179144)
                   + 1.01046945 * l2 / (l2 - 103.560653))


LAM = 0.852e-3  # mm


# ---------- elements: each returns a list of (curvature, thickness after, index after) ----------
def sag(R, r):
    return abs(R) - np.sqrt(R * R - r * r)


def pcx(f, n, D, curved_first=True, edge=1.5):
    R = (n - 1) * f
    t = sag(R, D / 2) + edge
    return [(1 / R, t, n), (0.0, None, 1.0)] if curved_first else [(0.0, t, n), (-1 / R, None, 1.0)]


def pcc(f, n, D, curved_first=True, t=2.0):
    R = (n - 1) * f  # f < 0 → R < 0 for curved-first (concave toward the light)
    return [(1 / R, t, n), (0.0, None, 1.0)] if curved_first else [(0.0, t, n), (-1 / R, None, 1.0)]


def bicx(f, n, D, edge=1.5):
    # symmetric biconvex with exact thick-lens EFL f
    R = 2 * (n - 1) * f
    for _ in range(50):
        t = 2 * sag(R, D / 2) + edge
        # 1/f = (n-1)(2/R - (n-1) t / (n R²)); solve for R
        a, b, c = 1 / f, -2 * (n - 1), (n - 1) ** 2 * t / n
        R = (-b + np.sqrt(b * b - 4 * a * c)) / (2 * a)
    t = 2 * sag(R, D / 2) + edge
    return [(1 / R, t, n), (-1 / R, None, 1.0)]


def bicc(f, n, D, t=2.0):
    R = 2 * (n - 1) * f  # negative
    return [(1 / R, t, n), (-1 / R, None, 1.0)]


def system(*parts):
    """parts: element lists separated by air gaps (floats). Returns surfaces (z, c, n_before, n_after)."""
    surfs, z, n = [], 0.0, 1.0
    for p in parts:
        if isinstance(p, (int, float)):
            z += p
            continue
        for c, t, n2 in p:
            surfs.append((z, c, n, n2))
            n = n2
            if t is not None:
                z += t
    return surfs


# ---------- meridional trace of collimated rays at heights h ----------
def trace(surfs, h):
    y = np.asarray(h, float).copy()
    z = np.full_like(y, -1.0)
    dy, dz = np.zeros_like(y), np.ones_like(y)
    opl = np.zeros_like(y)
    for zv, c, n1, n2 in surfs:
        if c == 0:
            s = (zv - z) / dz
        else:
            R = 1 / c
            zc = zv + R
            # |(y, z) + s d - (0, zc)| = |R|
            oy, oz = y, z - zc
            b = oy * dy + oz * dz
            q = oy * oy + oz * oz - R * R
            disc = np.sqrt(b * b - q)
            s = -b - disc if R > 0 else -b + disc
        y, z = y + s * dy, z + s * dz
        opl += n1 * s
        if c == 0:
            ny, nz = 0.0 * y, -np.ones_like(y)
        else:
            ny, nz = y * c, (z - (zv + 1 / c)) * c
            sgn = np.sign(ny * dy + nz * dz)
            ny, nz = -ny * sgn, -nz * sgn  # against the ray
        ci = -(dy * ny + dz * nz)
        r = n1 / n2
        k = 1 - r * r * (1 - ci * ci)
        dy, dz = r * dy + (r * ci - np.sqrt(k)) * ny, r * dz + (r * ci - np.sqrt(k)) * nz
    return y, z, dy, dz, opl


def paraxial_focus(surfs, a):
    y, z, dy, dz, _ = trace(surfs, np.array([a * 1e-4]))
    return (z - y * dz / dy)[0]


def efl(surfs, a):
    y, z, dy, dz, _ = trace(surfs, np.array([a * 1e-4]))
    return -(a * 1e-4) / (dy[0] / dz[0])


def fit_rms(rho, W):
    """Area-weighted (rho sampled uniformly in rho²) fit with even powers; RMS after piston and rho²."""
    A = np.stack([rho ** (2 * j) for j in range(6)], 1)
    coef = np.linalg.lstsq(A, W, rcond=None)[0]
    resid_basis = A[:, 2:] @ coef[2:]
    A2 = np.stack([np.ones_like(rho), rho ** 2], 1)
    c2 = np.linalg.lstsq(A2, resid_basis, rcond=None)[0]
    r = resid_basis - A2 @ c2
    return coef[2], np.sqrt(np.mean(r ** 2)), r.max() - r.min()


def focusing(surfs, a, nr=400):
    rho = np.sqrt((np.arange(nr) + 0.5) / nr)
    zf = paraxial_focus(surfs, a)
    y, z, dy, dz, opl = trace(surfs, a * rho)
    W = -(opl + np.hypot(y, zf - z)) / LAM
    W -= W[0]
    return fit_rms(rho, W)


def afocal(surfs, a, nr=400):
    rho = np.sqrt((np.arange(nr) + 0.5) / nr)
    y, z, dy, dz, opl = trace(surfs, a * rho)
    zp = z.max() + 10
    s = (zp - z) / dz
    yo, W = y + s * dy, -(opl + s) / LAM
    W -= W[0]
    return fit_rms(yo / yo.max(), W)


def afocal_gap(make, a, lo, hi):
    """Air gap that makes the paraxial output collimated."""
    for _ in range(100):
        mid = (lo + hi) / 2
        y, z, dy, dz, _ = trace(make(mid), np.array([a * 1e-4]))
        if dy[0] > 0:  # still diverging: lenses too close
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def lsa_k(elem, f, n, N=20.0):
    D = abs(f) / N
    s = system(elem)
    zp = paraxial_focus(s, D / 2)
    y, z, dy, dz, _ = trace(s, np.array([D / 2]))
    zm = (z - y * dz / dy)[0]
    return (zp - zm) * N * N / f * np.sign(f) * np.sign(f)  # LSA positive = marginal focus short of paraxial (for f>0)


if __name__ == "__main__":
    for lam_um in (0.5461, 0.852):
        n = n_bk7(lam_um)
        f = 100.0
        thin = dict(edge=0.0)
        rows = {
            "plano-convex, curved side first": lsa_k(pcx(f, n, f / 20, True, edge=0.05), f, n),
            "plano-convex, flat side first": lsa_k(pcx(f, n, f / 20, False, edge=0.05), f, n),
            "biconvex": lsa_k(bicx(f, n, f / 20, edge=0.05), f, n),
            "plano-concave, curved side first": lsa_k(pcc(-f, n, f / 20, True, t=0.05), -f, n),
            "plano-concave, flat side first": lsa_k(pcc(-f, n, f / 20, False, t=0.05), -f, n),
            "biconcave": lsa_k(bicc(-f, n, f / 20, t=0.05), -f, n),
        }
        print(f"\nk in LSA = k f / N² at {lam_um*1e3:.1f} nm (n = {n:.4f}), exact trace at f/20, thin lenses")
        for k, v in rows.items():
            print(f"  {k:34s} {v:+.3f}")

    n = n_bk7(LAM * 1e3)
    print("\nGalilean expander, -25 mm plano-concave flat side first, plano-convex convex side out, each lens at f/4")
    print("  ratio   W040 (waves)   RMS (waves)")
    res = []
    for m in np.arange(2.0, 6.01, 0.25):
        f1, f2 = -25.0, 25.0 * m
        Dout = f2 / 4
        a = Dout / 2 / m
        mk = lambda g: system(pcc(f1, n, 2 * a + 2, False), g, pcx(f2, n, Dout + 2, False))
        g = afocal_gap(mk, a, 0, 2 * f2)
        w4, rms, pv = afocal(mk(g), a)
        res.append((m, w4, rms))
        print(f"  {m:4.2f}   {w4:+8.3f}   {rms:7.4f}")
    ms, w4s = np.array([r[0] for r in res]), np.array([r[1] for r in res])
    i = np.where(np.sign(w4s[:-1]) != np.sign(w4s[1:]))[0]
    if len(i):
        i = i[0]
        m0 = ms[i] - w4s[i] * (ms[i + 1] - ms[i]) / (w4s[i + 1] - w4s[i])
        print(f"  W040 = 0 at ratio {m0:.2f} (third-order thin-lens prediction 1.069/0.272 = 3.93)")

    print("\nSystems (waves at 852 nm)")

    def show(name, w4, rms, pv, extra=""):
        print(f"  {name:58s} W040 {w4:+7.3f}  RMS {rms:6.4f}  P-V {pv:6.3f} {extra}")

    # a) 4x expander
    a = 10.0 / 4
    for nm, neg_cf, pos_cf in (("a) 4x: -20 PCC flat first + 80 PCX convex out", False, False),
                               ("   same, plano-convex reversed", False, True),
                               ("   same, plano-concave reversed", True, False)):
        mk = lambda g: system(pcc(-20.0, n, 10.0, neg_cf), g, pcx(80.0, n, 22.4, pos_cf))
        g = afocal_gap(mk, a, 0, 160)
        show(nm, *afocal(mk(g), a), f"gap {g:.1f} mm")
    # b) 2.7x expander
    a = 16.4 / 2 / 2.7
    mk = lambda g: system(pcc(-20.0, n, 10.0, False), g, bicx(54.0, n, 32.0))
    g = afocal_gap(mk, a, 0, 120)
    show("b) 2.7x: -20 PCC flat first + 54 biconvex", *afocal(mk(g), a), f"gap {g:.1f} mm")
    # c) f/2 objective
    a = 12.5 / 2
    best = None
    for g1 in np.arange(14.0, 30.01, 0.25):
        s = system(pcc(-25.0, n, 25.0, False), g1, pcx(50.0, n, 27.0, False), 0.5, pcx(50.0, n, 27.0, True))
        w4, rms, pv = focusing(s, a)
        if best is None or rms < best[2]:
            best = (g1, w4, rms, pv, s)
    g1, w4, rms, pv, s = best
    F = efl(s, a)
    zf = paraxial_focus(s, a)
    wd = zf - s[-1][0]
    show("c) f/2: -25 PCC flat first + 2 x 50 PCX convex facing", w4, rms, pv,
         f"gap {g1:.2f} mm, EFL {F:.1f} mm, f/{F/12.5:.2f}, working distance {wd:.1f} mm")
    s = system(pcc(-25.0, n, 25.0, True), g1, pcx(50.0, n, 27.0, False), 0.5, pcx(50.0, n, 27.0, True))
    show("   same, plano-concave reversed", *focusing(s, a))
    s = system(pcx(25.0, n, 13.5, True))
    show("   one 25 mm plano-convex at f/2, curved side first", *focusing(s, a))
    s = system(pcx(50.0, n, 27.0, False), 0.5, pcx(50.0, n, 27.0, True))
    show("   two 50 mm plano-convex alone, Ø12.5 beam (f/2)", *focusing(s, a), f"EFL {efl(s, a):.1f}")

    print("\nf/2 objective stopped down (gap re-optimised) vs one 25 mm plano-convex, RMS waves")
    for D in (12.5, 11.0, 10.0, 8.3, 6.25):
        rb = min(focusing(system(pcc(-25.0, n, 25.0, False), gg, pcx(50.0, n, 27.0, False), 0.5,
                                 pcx(50.0, n, 27.0, True)), D / 2)[1] for gg in np.arange(18, 26, 0.125))
        r1 = focusing(system(pcx(25.0, n, 13.5, True)), D / 2)[1]
        print(f"  beam Ø{D:5.2f} mm  f/{25.2 / D:.2f}   objective {rb:.4f}   single lens {r1:.3f}")
