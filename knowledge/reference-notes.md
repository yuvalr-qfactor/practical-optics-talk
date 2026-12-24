# Reference notes: Melles Griot catalogue chapters

Summary of the two catalogue chapters supplied for the talk (Melles Griot / CVI Melles Griot,
*Fundamental Optics*, ch. 1, and *Gaussian Beam Optics*, ch. 2). The PDFs themselves are not
kept here because this repository is public; page numbers refer to the catalogue.
Numbers marked **ours** were recomputed for the talk (scripts in `analysis/`).

## Fundamental Optics (ch. 1)

| Topic | Essence | Page | In the deck |
|---|---|---|---|
| Optical invariant | Magnification m = NA/NA′; when a fibre or slit fixes one NA, a larger lens adds nothing. Example: 1 mm filament → 100 µm, NA 0.25 fibre, s + s″ = 110 mm → f = 9.1 mm, CA = 5 mm | 1.6–1.7 | `bigger-lens` |
| Extended source | Collimated divergence ≥ source size / f | 1.23 | `bigger-lens` |
| Lens combinations | f = f₁f₂/(f₁+f₂−d); principal-plane positions; air-spaced achromat d = (f₁+f₂)/2 (Huygens/Ramsden); telephoto; condenser pair | 1.8–1.10 | `two-lens`, `tele-sa` |
| Seidel aberrations | Classification, LSA vs TSA, coma, astigmatism depends on shape only with a remote stop, field curvature ∝ field², distortion reverses when a lens is used backwards; symmetric 1:1 systems have no coma, distortion, lateral colour | 1.11–1.16 | Aberrations part, notes on `seidel-distortion` |
| Lens shape | Coddington factor; best form ≈ plano-convex for glass at ∞ conjugate, meniscus for high index (Si); 1:1: symmetric biconvex, better two plano-convex convex sides facing, better still two achromats | 1.17–1.19 | `sph-orient`, `orientation` |
| Diffraction | Airy diameter 2.44 λN, 84 % in central disc; Rayleigh resolution | 1.20–1.22 | `airy` |
| Spherical estimate | PCX at ∞ conjugate: spot ≈ 0.067 f/N³; diffraction limited above N = (54.9 f)^¼ at 0.5 µm (f/8.6 at 100 mm). **Ours** at 852 nm: formula gives f/7.5, exact trace f/6.8 at best focus → ~10 % conservative | 1.23–1.26 | notes on `singlet-limit` |
| Spot-size tables | Traced spot diameters of singlets, doublets, doublet + meniscus at several f-numbers | 1.26 | — (we use our own trace, `collimate`) |
| **Aberration balancing** | Third-order LSA = k f/N², sign of f; k = 0.272 (PCX/PCC curved side to collimated light), 0.403 (symmetric), 1.069 (flat side to collimated light). Lenses at the same f-number cancel when Σkf = 0 → Galilean expander ratio 3.93 | 1.27 | `balance-k` |
| **Combining catalogue lenses** | (a) 4× expander −20 PCC + 80 PCX, ≈ λ/6 at f/4; (b) 2.7× expander −20 PCC + 54 biconvex, λ/4 at f/3.3; (c) 25 mm f/2 objective −25 PCC + 2 × 50 PCX, λ/6, long working distance | 1.28 | `balance-ex` |
| Prisms, polarisers, waveplates, etalons, ultrafast | Outside the scope of the talk | 1.37–1.58 | — |

**Ours, aberration balancing (`analysis/aberration_balancing.py`, N-BK7, 852 nm, exact trace):**
k = 0.281 / 0.409 / 1.098 (at 546 nm the same trace gives 0.272 / 0.403 / 1.073, matching the
catalogue). Galilean expander W040 = 0 at a focal-length ratio of 3.92. RMS wavefront error:
4× expander 0.036 λ (PCX reversed 1.9 λ, PCC reversed 0.40 λ); 2.7× expander 0.053 λ;
f/2 objective 0.16 λ (fifth order left; 0.037 λ at f/2.3, 0.006 λ at f/2.5) against 2.9 λ for one
25 mm PCX at f/2; working distance 47 mm.

## Gaussian Beam Optics (ch. 2)

| Topic | Essence | Page | In the deck |
|---|---|---|---|
| Waist, divergence, R(z), w(z) | Standard TEM₀₀ formulas; w₀θ = λ/π | 2.2–2.3 | `gauss-beam` |
| Expanding to reduce divergence | 10× expander → 10× smaller θ | 2.4 | `gauss-recipes` |
| **Optimum collimation** | Over distance z: best start waist w₀ = √(λz/π), w(z) = √2 w₀; with the waist at the midpoint the same spread over 2z_R | 2.4–2.5 | `gauss-collimate` |
| M² | w₀θ = M²λ/π; HeNe < 1.1, ion 1.1–1.3, collimated diode 1.1–1.7, multimode 3–4; M² versions of w(z), R(z), lens equation | 2.2, 2.5, 2.7 | `gauss-beam` |
| Self's lens equation | 1/(s + z_R²/(s−f)) + 1/s″ = 1/f; max image distance at s = f + z_R; s = f → s″ = f; m = 1/√[(1−s/f)² + (z_R/f)²], z_R″ = m² z_R | 2.6 | `gauss-lens`, `two-pictures` |
| Beam concentration | s = 0 and s = f cases; laser-line singlet spot 4λf/(3πw) (aberration and diffraction balanced) | 2.7 | — |
| Depth of focus | 5 % growth over Δz = ±0.32 πw₀²/λ; ∝ N² | 2.7 | `gauss-beam` |
| **Truncation** | d = K λ N with K(T), T = beam 1/e² diameter / aperture; table: T = ∞, 2, 1, 0.5 → d(1/e²) = 1.64, 1.69, 1.83, 2.51 λN, loss 100, 60, 13.5, 0.03 %; T = 0.7–1 recommended | 2.8–2.9 | `gauss-fill` |
| Spatial filter | Pinhole ≈ 2 × focused 1/e² diameter (≈ 1.33 × the 99 % diameter) | 2.9 | `gauss-recipes` |
| Lens selection examples | 8 mm spot at 80 m (10× Galilean expander, f₂/f₁ = −10); 10 µm spot at > 100 mm working distance; collimating and circularising a diode with an anamorphic prism pair | 2.10–2.12 | — |
| Keplerian vs Galilean | Kepler: internal focus, allows a spatial filter; Galilean: shorter, no focus | 2.11 | `gauss-recipes` |

**Ours, truncation (`analysis/gaussian_fill.py`, Hankel transform of a clipped Gaussian):**
d(1/e²) = 2.59, 2.07, 1.88, 1.83, 1.72, 1.69, 1.64 λN for T = 0.5, 0.7, 0.89, 1, 1.5, 2, ∞.
Peak intensity for a fixed laser power is highest at T = 0.89 (8 % clipped), 1.7× that at T = 0.5.
Optimum collimation at 852 nm: 1 m → waist 0.52 mm at the start (0.74 mm at the end), or 0.37 mm in
the middle (0.52 mm at both ends).
