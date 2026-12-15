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
| `fig_error_tiles.py` | Sketch tiles: the two errors of continuum water in particle 1, particle 2 and an average of 100 |
| `contrast_physics.py` | Why protein contrast is too high in continuum water: undeflected beam power in rows (b) and (c) |
| `time_water.py` | Per-slice compute time: making atomic water, its potential, united atom, a surrogate draw, a multislice step |
| `build_slides.py`, `one_slide.py` | The pptx piece from a copy of the v02 deck; one-slide copies for Quick Look |
| `RUN_PLAN.md` | Heavy runs not yet done |

## Results (14 Dec 2026, MIP corrected)

Continuum water (row b, `cell1000mip_rowb`) against atomic water (row c, `cell1000mip_rowc`, seeds 1 and 2), cell1000, 300 kV, 3 µm underfocus at the mid-plane, absorptive multislice (rung 5), bonding correction on water and proteins (`ICEFWD_BONDING=all`, ice 4.22 V). The isolated-atom results of 13 Dec (`cell1000s_rowb`, `cell1000m_rowc`) are kept in `continuum_error_premip.npz`; the fix lowers the solvent noise by about 10 to 15% and moves H toward 1.

| Thickness (nm) | 25 | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|---|
| Solute contrast H, atomic / continuum, 7 Å (the three bands agree to 0.02) | 0.99 | 0.99 | 0.97 | 0.93 | 0.85 | 0.69 |
| Mean intensity, continuum / atomic | 1.011 | 1.023 | 1.046 | 1.095 | 1.200 | 1.434 |
| Solvent noise left out / shot noise, 20 Å | 0.036 | 0.067 | 0.12 | 0.18 | 0.19 | 0.092 |
| Solvent noise left out / shot noise, 7 Å | 0.047 | 0.088 | 0.15 | 0.21 | 0.20 | 0.093 |
| Solvent noise left out / shot noise, 3 Å | 0.10 | 0.18 | 0.29 | 0.38 | 0.31 | 0.11 |
| Contrast error / shot noise, 20 Å | 4.3e-5 | 1.7e-4 | 7.6e-4 | 7.9e-3 | 2.6e-2 | 4.0e-2 |
| Contrast error / shot noise, 7 Å | 3.2e-5 | 8.2e-5 | 3.2e-4 | 2.0e-3 | 7.1e-3 | 1.2e-2 |
| Contrast error / shot noise, 3 Å | 2.1e-5 | 6.5e-5 | 2.2e-4 | 1.2e-3 | 4.0e-3 | 6.1e-3 |

`fig_continuum.py` writes the numbers the slides quote to `continuum_summary.json`. The united-atom squares still come from the forward hydrogen study before the MIP fix (its rerun, `hydrogen_study_mip`, is queued on mallard). The surrogate test (slide 21) uses isolated-atom water for both the surrogate and atomic water; the fix would scale both noise powers by f(q)² = 0.85 at 20 Å to 0.92 at 3 Å.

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

United atom after the MIP fix (14 Dec): `ua_water_check.py` now reads the forward `hydrogen_study_mip` run and the shot noise of `cell1000mip_rowc`. The error is at most 1.3% of the shot noise of one tilt (3 Å, 100 nm), was 1.4%; the pre-MIP result is kept in `ua_water_check_premip.json`. The GPU saving depends on the machine. On the Mac M3 Max the whole multislice is 83.3 against 82.3 ms per slice (h_cost, 1%). On one L40S the forward hydrogen study builds the water potential 2.4× faster (7.9 against 3.3 ms per slice at 100 nm), while the protein potential barely changes (16.4 against 16.2 ms). With the 9.2 ms multislice step from `time_water.json`, a benchmark slice costs about 14% less with united-atom water (estimate, from two runs). Slide 12 gives both numbers. The take-home no longer says "with explicit H", because "explicit H costs only 1% more" holds only on the Mac.

Frozen phonons (14 Dec, forward, mallard logs `phonon_effect_lit` and `phonon_effect`, one L40S): cell1000 row c, rungs 4 and 5 give the same numbers, 12 configurations against static atoms, u = 0.12 Å (heavy atoms) and 0.16 Å (H) per axis. The 12-configuration mean differs from static by 0.078/0.12/0.29% of the shot noise of one tilt at 20/7/3 Å at 100 nm, and by 0.20/0.25/0.44% at 200 nm. Its systematic part is 0.098/0.093/0.15% at 200 nm, so for an average of N particles static atoms pass 10%/N up to N ≈ 70. One configuration against static differs by 1.3/1.9/3.7%. Transmission inside 10 mrad drops by 0.13% (100 nm) and 0.25% (200 nm). Static 97 s, each configuration 101 to 102 s, so 12 configurations cost 12.5×. Slide 12: "changes the image by under 0.5% of the shot noise of one tilt at 200 nm" and "static atoms are enough for one tilt". The values are in `PHONON` in `build_slides.py`, taken from the logs before the data files were copied.

Frozen phonons, final (forward README "Thermal vibration", commit a7afac1; `runs/phonon_effect_lit/phonon_effect.json`, which `build_slides.py` now reads): the cost of leaving vibration out is the bias, static atoms against the thermal average. It is 0.098/0.093/0.15% of the shot noise of one tilt at 200 nm (20/7/3 Å), the Debye-Waller damping. The 12-configuration mean on the earlier slide (0.44% at 3 Å) was mostly sampling noise. One configuration differs from the thermal average by var = 3.5% at 3 Å, 200 nm. N configurations do better than static atoms only when var/N < bias: N above 24 (200 nm) to 30 (100 nm) at 3 Å, which costs 25 to 31× a static run (101 against 97 s per pass). Slide 12: "static atoms are off by under 0.15% of the shot noise of one tilt at 200 nm" and "Frozen phonons need over 24 to 30 configurations at 3 Å to do better than static atoms: 25 to 31× the time". Caveats: Einstein model, one seed, one 1000 Å field.

v06 accuracy review (14 Dec). Slide 13: the water arrangement is no longer called fixed during imaging (water moves about 1.8 Å rms over one tilt, deck slide 20); the notes say motion is not simulated here. The vibration take-home is now the bias with a fix: "Static atoms: 0.15% of the shot noise of one tilt; Debye-Waller B ≈ 1 Å² should fix averages past 70" (10%/N passes to N ≈ 68; B = 8π²u² = 1.1 Å² heavy, 2.0 Å² H; not run). The cost line is the same sentence as slide 11: "explicit H: 17% more GPU time on the L40S (estimate), 1% on the Mac" (GPU time per slice, potential plus multislice step). Slide 22: retitled "Surrogates: Bulk Water as a Random Field" (nothing is learned), tilt consistency added to the untested list, hardware in the time box and take-home. Continuum water misses 53% at 3 Å in the pure-water test against 38% on the benchmark at 200 nm: the benchmark lamella is 75.6% water (forward README) and the MIP fix scales water noise by 0.92 at 3 Å, so 0.53 × 0.756 × 0.92 = 0.37. Legends use the band names of the scoring slide (common.BAND_LABEL).

v07 (14 Dec, Colin's notes on v06). Slide 14 (water representation):
- The united-atom tile says only "explicit H: 17% more GPU time". The Mac h_cost numbers are dropped from the builder.
- Take-home 1 names solvent noise: "continuum water leaves out solvent noise, up to 38% of the shot noise of one tilt".
- Take-home 2: "Static atoms miss vibration: 0.15% of the shot noise of one tilt; a B-factor of 1 to 2 Å² should fix it".
- The top text is two lines and defines error and solvent noise. The frozen-phonon count and cost moved to the notes.

Slide 23 (surrogates):
- The top text is two lines; the untested list is one.
- The time box names one L40S GPU and 32 CPU threads and marks each time CPU or GPU.
- The caption is in nm and says "draws", not "seeds".

Both slides:
- Notes are shorter, use "10% / N" and US spelling, and spell out mean inner potential.

HPC times (14 Dec): both slides now take their times from forward/hpc_times.json (forward README "HPC times", commit 9efa281). That means one L40S GPU, 32 CPU threads, and one 200 nm image of the 100 × 100 nm field.
- Slide 14: "explicit H: 17% more GPU time" (Colin approved this wording; it matches slide 12; forward gives 13 to 17%, an estimate); making the explicit water takes about 2 min per 200 nm.
- Slide 23 time box: making atomic water takes about 2 min on 32 CPU threads, once per tilt series. Absorptive multislice takes 34 s with atomic water and about 29 s with surrogate water.
- The 29 s is an estimate: 34 s, minus the water share of the 29 ms potential (9.4 ms per slice, hydrogen-study proportions), plus the 5.6 ms surrogate draw, minus binning the water atoms (2.4 s). Shell water is not counted.
- Our own time_water measurement gives 85 s to make the water for the benchmark cell, against forward's 120 s from wall-time differences.

Take-home 2 on slide 14 (14 Dec, fresh review): "Static atoms miss vibration: 0.15% of the shot noise of one tilt; Debye-Waller should fix it (untested)". "B-factor" is gone from the slide because the sketch slide uses B for the image B-factor, a different quantity. The notes give the Debye-Waller B = 8π²u² values (1.1 Å² for O, 2.0 Å² for H) and say they are not the image B-factor. The full form "a Debye-Waller factor (B = 1 to 2 Å²)" does not fit on one line at 20 pt (about 2 in too wide, estimated from the character count).

PowerPoint for Mac layout fixes (14 Dec), to match the assembled v17 deck:
- Take-home: one line per slide, in the deck's take-home bar. The bar is at top 6.24 in and 0.56 in high, with a light fill, a red accent strip and "Takeaway:" in 15 pt. It clears the Stanford logo at 6.97 in.
- Water slide: the vibration caveat is now the second caption line under the figure. The caption box starts 0.25 in left of the figure so the line fits at 13 pt.
- Surrogate slide: the time box is framed like the deck's cost box. Paragraph spacing replaces the 6 pt spacer lines, and the text is now 13 to 15 pt.
- check_layout.py measures every paragraph with the real fonts. It flags wraps, text under 12.5 pt, content below 6.12 in, and a misplaced take-home bar. check_text.py only measures bullets.

Take-home back to the standard line (14 Dec, later): the v17 "Takeaway:" bar is gone. Each slide has one square-bullet line at 20 pt with no fill and no label, the same as the other pieces (talk/mip take_home). The box is at top 6.24 in and 0.56 in high, and the shape is named "Take home". The framed time box keeps the light fill and frame (BOX_BG, BOX_LINE). check_layout.py now counts the bullet indent when it measures a line, and it flags a slide that does not have exactly one take-home line. The water take-home says "misses" in place of "leaves out", because PowerPoint for Mac wraps earlier than the PIL measurement: 11.69 in of the 12.15 in available (it was 12.09 in).

Water slide rebuilt around the two errors (15 Dec). The slide no longer says "random" and "systematic":
- Left, "Different in every particle: averages out": the solvent noise (water speckle) that continuum water leaves out. Its power falls as 1 / N in an average, like the shot noise, so one pass line holds for any N (`fig_err_different.png`).
- Right, "Same in every particle: stays in the average": protein contrast is too high, 4% at 100 nm and 47% at 800 nm. The pass lines are for one tilt and for averages of 100 and 1,000 (`fig_err_same.png`).
- The small tiles are a sketch from projected potentials (one enolase in 120 Å of water, 3 Å), not multislice images. The speckle falls from 67 to 6.8 V·Å rms in the average of 100. The contrast tiles use the 800 nm factor. All have one grey scale.
- Moved from the slide to the notes: the united-atom row (with "explicit H: 17% more GPU time"), the water model caption and the vibration caveat.
- Band names on slide faces are now "20 Å shapes", "7 Å helices" and "3 Å side chains".

Why the contrast is too high (`contrast_physics.py`): protein contrast is the interference of the protein wave with the undeflected beam. Water molecules scatter electrons out of that beam; a uniform potential scatters none, so in continuum water the beam is too strong. Contrast is the image over its mean, so the expected ratio is (beam / mean intensity) in continuum water over the same in atomic water:

| Thickness (nm) | 25 | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|---|
| Undeflected beam, continuum / atomic | 1.023 | 1.047 | 1.098 | 1.206 | 1.463 | 2.112 |
| Mean intensity, continuum / atomic | 1.011 | 1.023 | 1.046 | 1.095 | 1.200 | 1.434 |
| Contrast, expected from the two rows above | 1.012 | 1.024 | 1.049 | 1.101 | 1.220 | 1.473 |
| Contrast, measured (1/H, 20 / 7 / 3 Å) | 1.011 / 1.006 / 1.010 | 1.019 / 1.014 / 1.020 | 1.032 / 1.034 / 1.044 | 1.089 / 1.080 / 1.095 | 1.186 / 1.178 / 1.207 | 1.450 / 1.445 / 1.467 |

`fig_surrogate.py` now defaults to 200 nm, the thickness on the slide (it used to default to the thickest, 800 nm).
