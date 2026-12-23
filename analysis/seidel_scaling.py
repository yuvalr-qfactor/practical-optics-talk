#!/usr/bin/env python3
"""How the Seidel terms of a lens scale with focal length, NA and field angle.

Exact 3D ray trace of an N-BK7 plano-convex lens (curved side toward the
collimated light, stop at the curved surface, centre thickness 4 % of f) at
852 nm. For each case the wavefront error W over the exit pupil, relative to a
reference sphere centred on the paraxial image point (height f·tanθ), is fitted
with   W = W040 ρ⁴ + W131 ρ³cosφ + W222 ρ²cos²φ + W220 ρ² + W311 ρcosφ
plus piston and higher terms (ρ normalised to the pupil edge, φ from the
tangential direction).

Prints each coefficient in waves for a base case and the ratios when NA, f or
the field angle is doubled, next to the third-order prediction
W ∝ f · NA^l · θ^k (l = power of ρ, k = power of the field).

Also prints the ratio for doubling f at a fixed beam diameter d = 2 f NA,
predicted W ∝ d^l · θ^k / f^(l-1).

Run: python3 analysis/seidel_scaling.py
"""
import numpy as np

LAM = 0.852e-3  # mm


def n_bk7(lam_um):
    l2 = lam_um ** 2
    return np.sqrt(1 + 1.03961212 * l2 / (l2 - 0.00600069867) + 0.231792344 * l2 / (l2 - 0.0200179144)
                   + 1.01046945 * l2 / (l2 - 103.560653))


N = n_bk7(LAM * 1e3)


def refract(d, nrm, n1, n2):
    """Vector Snell's law; nrm points against d."""
    c = -np.sum(d * nrm, axis=-1, keepdims=True)
    r = n1 / n2
    k = 1 - r * r * (1 - c * c)
    return r * d + (r * c - np.sqrt(k)) * nrm


def lens(f):
    """Plano-convex lens of EFL f: radius R, thickness t, back focal distance."""
    t = 0.04 * f
    R = (N - 1) * f  # thin-lens start, then correct for thickness: EFL = R/(N-1) exactly for PC
    bfd = f - t / N  # rear principal plane at the curved vertex shifted by t/N... plane rear surface
    return R, t, bfd


def trace(f, na, theta, nr=24, nphi=48):
    R, t, bfd = lens(f)
    a = na * f  # stop (entrance pupil) radius
    zi = t + bfd  # paraxial image plane
    P = np.array([0.0, f * np.tan(theta), zi])  # ideal image point
    zE = t - t / N  # exit pupil: stop (at z = 0) imaged through the plane rear face
    E = np.array([0.0, 0.0, zE])
    Rr = np.linalg.norm(P - E)

    rho = (np.arange(nr) + 0.5) / nr
    phi = np.arange(nphi) * 2 * np.pi / nphi
    rr, pp = [x.ravel() for x in np.meshgrid(rho, phi)]
    rr, pp = np.append(rr, 0.0), np.append(pp, 0.0)  # chief ray last
    p = np.stack([a * rr * np.sin(pp), a * rr * np.cos(pp), np.zeros_like(rr)], -1)  # φ = 0 tangential (+y)
    d0 = np.array([0.0, np.sin(theta), np.cos(theta)])
    S = p - np.sum(p * d0, -1, keepdims=True) * d0  # start on the plane wavefront through the origin
    d = np.broadcast_to(d0, S.shape).copy()

    # surface 1: sphere, vertex z=0, centre z=R
    C = np.array([0, 0, R])
    oc = S - C
    b = np.sum(oc * d, -1)
    s1 = -b - np.sqrt(b * b - (np.sum(oc * oc, -1) - R * R))
    X1 = S + s1[:, None] * d
    nrm = (X1 - C) / R  # outward from centre; points toward -z at vertex → against d
    nrm = -nrm * np.sign(np.sum(nrm * d, -1, keepdims=True))
    d1 = refract(d, nrm, 1.0, N)
    # surface 2: plane z = t
    s2 = (t - X1[:, 2]) / d1[:, 2]
    X2 = X1 + s2[:, None] * d1
    d2 = refract(d1, np.array([0, 0, -1.0]), N, 1.0)
    # to the reference sphere centred at P through E (the root nearer E)
    oc = X2 - P
    b = np.sum(oc * d2, -1)
    s3 = -b - np.sqrt(b * b - (np.sum(oc * oc, -1) - Rr * Rr))
    L = s1 + N * s2 + s3
    W = (L[-1] - L[:-1]) / LAM  # waves; positive = path shorter than the chief ray's
    return rr[:-1], pp[:-1], W


TERMS = {"W040": (4, 0), "W131": (3, 1), "W222": (2, 2), "W220": (2, 2), "W311": (1, 3)}


def fit(f, na, theta):
    r, ph, W = trace(f, na, theta)
    c = np.cos(ph)
    basis = {"piston": np.ones_like(r),
             "W040": r ** 4, "W131": r ** 3 * c, "W222": r ** 2 * c ** 2, "W220": r ** 2, "W311": r * c,
             "W060": r ** 6, "W151": r ** 5 * c, "W242": r ** 4 * c ** 2, "W333": r ** 3 * c ** 3}
    A = np.stack(list(basis.values()), 1)
    coef = np.linalg.lstsq(A, W, rcond=None)[0]
    res = W - A @ coef
    out = dict(zip(basis, coef))
    out["fit_rms"] = np.sqrt(np.mean(res ** 2))
    return out


if __name__ == "__main__":
    base = dict(f=100.0, na=0.05, theta=np.radians(2.0))
    cases = {"base": base,
             "NA x2": {**base, "na": 0.10},
             "f x2": {**base, "f": 200.0},
             "angle x2": {**base, "theta": np.radians(4.0)}}
    res = {k: fit(**v) for k, v in cases.items()}
    print(f"N-BK7 n = {N:.4f} at 852 nm; base: f = 100 mm, NA 0.05 (f/10), field 2 deg, stop at the lens")
    print(f"{'term':6} {'base (waves)':>13} | {'NA x2':>12} {'pred':>5} | {'f x2':>6} {'pred':>5} | {'angle x2':>9} {'pred':>5}")
    for name, (l, k) in TERMS.items():
        b = res["base"][name]
        row = f"{name:6} {b:13.4f} |"
        for case, pred in (("NA x2", 2 ** l), ("f x2", 2), ("angle x2", 2 ** k)):
            row += f" {res[case][name] / b:12.2f} {pred:5d} |"
        print(row)
    print("fit residual rms (waves):", {k: round(v["fit_rms"], 5) for k, v in res.items()})

    # the same in beam diameter d = 2 f NA: W ∝ d^l θ^k / f^(l-1); f doubled at fixed d halves NA
    fd = fit(f=200.0, na=0.025, theta=base["theta"])
    print("\nfixed beam diameter d = 10 mm: f x2 (f = 200 mm, NA 0.025)")
    for name, (l, k) in TERMS.items():
        print(f"{name:6} traced {fd[name] / res['base'][name]:7.3f}   predicted 2^(1-{l}) = {2.0 ** (1 - l):.3f}")
