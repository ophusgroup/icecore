# Water slides

Two slides for the Biohub talk (15 Dec 2026): "Sample: Water Representation" and "Learned Surrogates: Water Ice Scattering". The piece is `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_water_v01.pptx`, figures in `Talks/2026_CZI_cryoET/water/`, data in `~/data/icecore/talk/water/` (`ICECORE_DATA`).

Python: the forward session's environment for everything with torch (`/Users/cophus/repos/tempest/.venv/bin/python`), the scene environment for the water boxes (`~/data/icecore/env/scene/bin/python`), and `/Users/cophus/miniconda3/bin/python3` (python-pptx) for `build_slides.py`. `icefwd` is imported read-only from `../../forward`.

| Script | What it does |
|---|---|
| `continuum_error.py` | Row (b) continuum water against row (c) atomic water (saved benchmark images, rung 5): solute contrast ratio H(q), solvent noise and contrast error over the shot noise of one tilt at 3 e/Å² |
| `ua_water_check.py` | United-atom against explicit water from the forward hydrogen study, in the same units |
| `make_water_box.py` | Pure water boxes with the scene's own (frozen) water generator |
| `surrogate_test.py` | Gaussian slice-potential surrogate (independent or neighbour-correlated slices) against explicit water in multislice |
| `fig_continuum.py`, `fig_surrogate.py`, `fig_tiles.py` | Slide figures |
| `time_water.py` | Per-slice compute time: making atomic water, its potential, united atom, a surrogate draw, a multislice step |
| `build_slides.py`, `one_slide.py` | The pptx piece from a copy of the v02 deck; one-slide copies for Quick Look |
| `RUN_PLAN.md` | Heavy runs not yet done |

## Results (13 Dec 2026)

Continuum water (row b, `cell1000s_rowb`) against atomic water (row c, `cell1000m_rowc`, seeds 1 and 2 made on one machine), cell1000, 300 kV, 3 µm underfocus at the mid-plane, energy filtered:

| Thickness (nm) | 25 | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|---|
| Solute contrast, atomic / continuum (both bands) | 0.99 | 0.98 | 0.96 | 0.91 | 0.82 | 0.67 |
| Mean intensity, continuum / atomic | 1.011 | 1.023 | 1.047 | 1.097 | 1.203 | 1.441 |
| Solvent noise left out / shot noise, 20 Å | 0.042 | 0.079 | 0.14 | 0.20 | 0.21 | 0.099 |
| Solvent noise left out / shot noise, 7 Å | 0.055 | 0.10 | 0.17 | 0.24 | 0.23 | 0.10 |
| Solvent noise left out / shot noise, 3 Å | 0.11 | 0.20 | 0.32 | 0.40 | 0.33 | 0.12 |
| Contrast error / shot noise, 20 Å | 5.3e-5 | 2.3e-4 | 1.1e-3 | 1.1e-2 | 3.5e-2 | 5.1e-2 |
| Contrast error / shot noise, 7 Å | 3.8e-5 | 1.0e-4 | 4.4e-4 | 2.7e-3 | 9.4e-3 | 1.5e-2 |
| Contrast error / shot noise, 3 Å | 2.3e-5 | 7.5e-5 | 2.8e-4 | 1.4e-3 | 5.0e-3 | 7.3e-3 |

Units and bands follow `talk/deck/CONVENTIONS.md`: error power over the shot noise power of one tilt (3 e/Å², zero-loss intensity of rung 5), band means over 16 to 25 Å, 5.6 to 8.75 Å and 2.4 to 3.75 Å. Pass line 10%, or 10%/N for an average of N particles.

Solvent noise is PSD((c1 - c2)/sqrt 2) of the two seeds, on the same rings as forward's analyze_ladder; its band means match `cell1000m_rowc/analysis.npz` to 0.1%. It is random, different in every copy. The contrast error is the scale part |1 - H|^2 P_b (H from seed 1); it is systematic, the same in every copy. The two-seed estimate of all systematic error is noisy; it agrees with the scale part at the highest band and is up to about twice it at 20 Å. The Mac run `cell1000s_rowc` (seed 1 only) gave the same numbers to within a few percent; it is not mixed in.

United atom here means water only: one scatterer per H2O at the O with form factor v_O + 2 v_H sinc(2 pi q r_OH). Proteins keep every atom, hydrogens included. Against explicit water (water of cell1000 alone, forward hydrogen study, 25 and 100 nm), error / shot noise: 20 Å 5.4e-4 and 2.6e-3, 7 Å 2.6e-3 and 8.6e-3, 3 Å 4.6e-3 and 1.4e-2; transmission +0.07% and +0.28% (`ua_water_check.json`).

Surrogate test (pure water, `surrogate_summary[_L512].json`): error = |noise power of the surrogate − noise power of atomic water| per band over the shot noise of the benchmark lamella at the same thickness; "new seed" is the same for two atomic waters, the floor. 128 Å box, 512² of 0.25 Å, 2.5 Å slices, to 200 nm: with the neighbour-slice correlation (−0.17 between 0.05 and 0.2 1/Å) at most 3.1% (20 Å, 200 nm), about the seed-to-seed floor (2.3%); with independent slices up to 11% at 7 Å. Transmission inside 10 mrad within 0.1%. Continuum water at 200 nm leaves out 23%, 26% and 51%.

Timing (`time_water.py`, one unshared GPU, 1000 × 1000 Å slice at 4096²): making the water, building the explicit and united-atom potential, a surrogate draw and one multislice step, per 2.5 Å slice. Run on mallard, 13 Dec 23:38, one L40S that was idle before the run (0%, no other compute process); CPU load 16 then 23 on 128 cores; 32 CPU threads. Per slice of pure water (78.6k molecules): making the water 137 ms (CPU), explicit potential 9.0 ms, united-atom potential 3.6 ms, surrogate draw 5.6 ms, multislice step 9.2 ms. Slide 2 compares 5.6 ms with 146 ms (making plus explicit potential). Slide 1 does not use the 3.6 ms united-atom build: that is pure water with no proteins, while slide 1 quotes h_cost (whole multislice of the benchmark lamella, proteins included). Result in `~/data/icecore/talk/water/time_water.json`, log `water_timing.log`.

## Limits

- The water is the scene's seeded random network (0.94 g/cm³, 20 relaxation steps), not molecular dynamics, with no hydration shells.
- Only clean timings (one unshared GPU) go on the slides.
- The surrogate test is a 128 Å box to 200 nm; the 20 Å band has few Fourier samples in such a box.

United-atom time (forward h_cost, whole multislice through 100 nm of cell1000, 4096², Mac M3 Max, clean): 83.3 ms per slice with explicit H, 82.3 ms with united atoms for water and proteins, so a water-only saving is at most about 1%. This replaces the earlier 1.4× (potential build only).

Thermal vibration (v05): the benchmark uses static atoms (forward README, "Independent neutral atoms"). Each water molecule is displaced once by a Gaussian of 0.05 Å per axis when the water is made (`scene/water.py`, `sigma_thermal`), so that displacement is part of the frozen water arrangement, not a frozen-phonon average. Proteins sit at their model positions. Ice O vibrates by u_rms = 0.12 Å per axis at 50 to 100 K, mostly zero-point motion (Herrero & Ramírez 2011, PRB 84:224112; `talk/deck/LITERATURE.md`), so B = 1.1 Å² and the coherent signal drops by 1 − exp(−B/4d²) = 3% at 3 Å and 0.6% at 7 Å. Slide 12 says so and has a placeholder line for the forward frozen-phonon test (error over shot noise of one tilt, compute time against static atoms): set `PHONON_ERR` and `PHONON_COST` in `build_slides.py`.
