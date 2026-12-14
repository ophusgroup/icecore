# Water slides

Two slides for the Biohub talk (15 Dec 2026): "Sample: Water Representation" and "Learned Surrogates: Water Ice Scattering". The piece is `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_water_v01.pptx`, figures in `Talks/2026_CZI_cryoET/water/`, data in `~/data/icecore/talk/water/` (`ICECORE_DATA`).

Python: the forward session's environment for everything with torch (`/Users/cophus/repos/tempest/.venv/bin/python`), the scene environment for the water boxes (`~/data/icecore/env/scene/bin/python`), and `/Users/cophus/miniconda3/bin/python3` (python-pptx) for `build_slides.py`. `icefwd` is imported read-only from `../../forward`.

| Script | What it does |
|---|---|
| `continuum_error.py` | Row (b) continuum water against row (c) atomic water (saved benchmark images, rung 5): solute contrast ratio H(q), solvent noise and contrast error over the counting noise of one tilt at 3 e/Å² |
| `ua_water_check.py` | United-atom against explicit water from the forward hydrogen study, in the same units |
| `make_water_box.py` | Pure water boxes with the scene's own (frozen) water generator |
| `surrogate_test.py` | Gaussian slice-potential surrogate (independent or neighbour-correlated slices) against explicit water in multislice |
| `fig_continuum.py`, `fig_surrogate.py`, `fig_tiles.py` | Slide figures |
| `build_slides.py`, `one_slide.py` | The pptx piece from a copy of the v02 deck; one-slide copies for Quick Look |
| `RUN_PLAN.md` | Heavy runs not yet done |

## Results (13 Dec 2026)

Continuum water (row b, `cell1000s_rowb`) against atomic water (row c, `cell1000m_rowc`, seeds 1 and 2 made on one machine), cell1000, 300 kV, 3 µm underfocus at the mid-plane, energy filtered:

| Thickness (nm) | 25 | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|---|
| Solute contrast, atomic / continuum (both bands) | 0.99 | 0.98 | 0.96 | 0.91 | 0.82 | 0.67 |
| Mean intensity, continuum / atomic | 1.011 | 1.023 | 1.047 | 1.097 | 1.203 | 1.441 |
| Solvent noise left out / counting noise, 4 Å | 0.09 | 0.16 | 0.26 | 0.33 | 0.29 | 0.11 |
| Solvent noise left out / counting noise, 20 Å | 0.04 | 0.08 | 0.14 | 0.20 | 0.21 | 0.10 |
| Contrast error / counting noise, 4 Å | 3e-5 | 1.2e-4 | 5.4e-4 | 2.7e-3 | 9.2e-3 | 1.3e-2 |

Solvent noise is PSD((c1 - c2)/sqrt 2) of the two seeds, on the same rings as forward's analyze_ladder; its band means match `cell1000m_rowc/analysis.npz` to 0.1%. The contrast error is the scale part |1 - H|^2 P_b (H from seed 1). The two-seed estimate of all systematic error agrees with it within its noise at 4 Å; at 20 Å it is up to about twice the scale part and stays below 6% of the counting noise. The Mac run `cell1000s_rowc` (seed 1 only) gave the same numbers to within a few percent; it is not mixed in.

How to read it (noise session's rule): the solvent noise left out and the united-atom error are random, different in every copy, so they add to the noise of one tilt and average down with it. The contrast error is systematic and limits averaging at N_max = counting noise / error: about 1,900 particles at 100 nm, 370 at 200 nm and 80 at 800 nm (4 Å).

United-atom water against explicit water (water of cell1000 alone, 25 and 100 nm): image error / counting noise 5e-4 and 2.5e-3 at 20 Å, 4.5e-3 and 1.4e-2 at 4 Å, about 5% of the water's own power at 4 Å; transmission +0.07% and +0.28%.

Surrogate test, 128 Å box, 512² of 0.25 Å, 2.5 Å slices, two seeds each, 25 to 200 nm: transmission inside 10 mrad within 0.1% of explicit water. Solvent noise in the image: independent slices 25% to 29% too high at 4 Å and 33% to 52% at 20 Å; with the neighbour-slice correlation (−0.17 between 0.05 and 0.2 1/Å) 2% to 4% at 4 Å and 2% to 10% at 20 Å, inside the seed-to-seed spread of explicit water in this box. Phase and amplitude spread of the exit wave within 1% and 2%. Uniform water transmits 12% too much at 200 nm.

## Limits

- The water is the scene's seeded random network (0.94 g/cm³, 20 relaxation steps), not molecular dynamics, with no hydration shells.
- Per-slice times are wall times of benchmark runs on a shared, loaded machine.
- The surrogate test is a 128 Å box to 200 nm; the 20 Å band has few Fourier samples in such a box.
