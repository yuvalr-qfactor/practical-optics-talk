#!/usr/bin/env python3
"""Focusing a Gaussian beam through a lens aperture: spot size versus fill.

A collimated Gaussian beam of 1/e² radius w fills a lens of aperture radius a and
focal length f (aberration free). Fill ratio T = w/a (= 1/e² beam diameter over
aperture diameter). The focal-plane field is the Hankel transform of the clipped
Gaussian:  E(r) ∝ ∫₀^a exp(−ρ²/w²) J0(2π ρ r/(λ f)) ρ dρ.

Prints, in units of λN with N = f/(2a) (the f-number of the full aperture):
FWHM and 1/e² spot diameters, power lost at the aperture, and the peak intensity
for the same laser power relative to the best fill.

Also prints optimum collimation over a distance L and the Gaussian depth of focus.

Run: python3 analysis/gaussian_fill.py
"""
import numpy as np
from scipy.special import j0

rho = np.linspace(0, 1, 4001)  # ρ/a
x = np.linspace(0, 4, 4001)  # r / (λN)


def spot(T):
    amp = np.ones_like(rho) if np.isinf(T) else np.exp(-(rho / T) ** 2)
    # 2π ρ r/(λ f) with ρ = a·u, r = λN·x, N = f/2a  →  π u x
    E = np.trapezoid(amp[None, :] * j0(np.pi * rho[None, :] * x[:, None]) * rho[None, :], rho, axis=1)
    I = E ** 2
    I /= I[0]
    d_fwhm = 2 * np.interp(0.5, I[::-1], x[::-1]) if I.min() < 0.5 else np.nan
    i13 = np.argmax(I < np.exp(-2))
    d_e2 = 2 * np.interp(np.exp(-2), I[i13::-1], x[i13::-1])
    loss = 1.0 if np.isinf(T) else np.exp(-2 / T ** 2)  # uniform fill: an infinitely wide beam
    # peak intensity per unit input power: |∫ amp ρ dρ|² / ∫ |amp_unclipped|² ρ dρ over the whole beam
    if np.isinf(T):
        peak = None
    else:
        peak = np.trapezoid(amp * rho, rho) ** 2 / (T ** 2 / 4)  # ∫0^∞ exp(-2ρ²/T²) ρ dρ = T²/4
    return d_fwhm, d_e2, loss, peak


if __name__ == "__main__":
    print("fill T = w/a   FWHM/λN   1/e²/λN   lost at aperture   peak, same power (rel.)")
    rows = [(T, *spot(T)) for T in (0.5, 0.7, 0.89, 1.0, 1.5, 2.0, np.inf)]
    pmax = max(r[4] for r in rows if r[4] is not None)
    for T, df, de, loss, peak in rows:
        ps = "   —" if peak is None else f"{peak / pmax:5.2f}"
        print(f"  {T:5.2f}        {df:5.2f}     {de:5.2f}      {100 * loss:6.2f} %          {ps}")

    lam = 0.852e-3
    print("\nOptimum collimation over L at 852 nm")
    for L in (300.0, 1000.0, 3000.0, 10000.0):
        w0s = np.sqrt(lam * L / np.pi)
        w0m = np.sqrt(lam * L / (2 * np.pi))
        print(f"  L = {L/1000:4.1f} m: waist at start w0 = {w0s:.3f} mm → w(L) = {np.sqrt(2)*w0s:.3f} mm;"
              f"  waist in the middle w0 = {w0m:.3f} mm, ends {np.sqrt(2)*w0m:.3f} mm")
    for frac in (1.01, 1.05, 1.10, np.sqrt(2)):
        print(f"  beam within {100*(frac-1):5.1f} % of w0 over ±{np.sqrt(frac**2-1):.3f} z_R")
