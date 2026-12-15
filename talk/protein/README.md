# Protein slides

Slides "Sample: Protein Representation" and "Learned Surrogates: Coarse Graining Proteins" of the Biohub talk (15 December 2026). The piece is `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_protein_v01.pptx`, its figures are in `Talks/2026_CZI_cryoET/protein/`, and the data are in `$ICECORE_DATA/talk/protein/`. `make_all.sh` rebuilds everything.

## What is computed

**Box study** (`box_study.py`). One reference target of the scene (20S proteasome or ribosome), in its scene orientation, alone in vacuum in a periodic box. It is run through multislice (2.5 Å slices, band-limit absorptive term, 300 kV) with the `icefwd` engine, which is imported read-only. The 20S uses 1024² pixels of 0.25 Å in a 256 Å box; the ribosome uses 1024² pixels of 0.5 Å in a 512 Å box.
- Representations: all atoms with explicit hydrogens (reference), united atoms (as `forward/scripts/hydrogen_study.py`), residue beads (bead types and potentials of benchmark row (a), `icefwd.realscene.BeadScene`), and ideal maps at 3, 7 and 20 Å (the all-atom potential blurred by a 3D Gaussian that halves the amplitude at 1/d).
- Stamps: the all-atom slices split into K slabs of equal thickness. Each slab becomes one transmission exp(iσV − A/2) at its potential-weighted depth, with free-space propagation between the stamps.

**Orientation sweep** (`orient_sweep.py`, mallard). The stamp test repeated for 200 beam directions per molecule (orientation 0 is the scene orientation, the rest uniform random rotations), with the error spectra of every direction and K saved. `fig_stamp.py` plots the 3 Å band against the number of stamps: the median over the directions as a line and the full range shaded.

**Errors** (`analyze_box.py`). Images use the benchmark optics (3 µm underfocus at the mid-plane, C_s 2.7 mm, 10 mrad). The error is the power spectrum of c_rep − c_all inside the target window (instance radius with a 20 Å cosine edge, as in `talk/noise`), divided by the shot noise of one tilt, 1/(D⟨I_zlp⟩) with D = 3 e/Å² and ⟨I_zlp⟩ of a 100 nm lamella from benchmark row (c).

**Whole lamella** (`lamella_errors.py`). It uses saved runs only: the hydrogen-study exit waves (proteins and RNA, 25 and 100 nm; `hydrogen_study_mip`) for united atoms, and rows (a) (`cell1000mip_rowa`) and (b) (`cell1000mip_rowb`) for beads. Since 14 December these are the forward session's reruns with the bonding correction (`ICEFWD_BONDING=all`); `HSTUDY`, `ROWA`, `ROWB` and `ROWC` select the isolated-atom runs instead. Map rows are estimates: the error-to-signal ratio of one molecule times the image signal of the lamella.

## Error axis and pass line (deck `talk/deck/CONVENTIONS.md`)

- y on every plot: error power of the image over the shot noise power of one tilt (Poisson noise of a 3 e/Å² energy-filtered image, ⟨I_zlp⟩ of a 100 nm lamella from `cell1000mip_rowc`, `cell1000m_rowc` before 14 December), band means at 20 Å (16 to 25 Å, structures), 7 Å (5.6 to 8.75 Å, helices and β sheets) and 3 Å (2.4 to 3.75 Å, residues).
- Proposed pass line: 10% of the shot noise of one tilt. An error that is the same in every copy of an average of N particles must stay below 10% / N; the slides show N = 100 and 10,000.

## Results (14 December, bonding correction)

Since 14 December every number here uses the bonding correction (`ICEFWD_BONDING=all`, forward README, Numerics): the box study was rerun on the Mac CPU, and the whole-lamella values come from the forward reruns `cell1000mip_rowa`, `cell1000mip_rowb`, `cell1000mip_rowc` and `hydrogen_study_mip`. Against the isolated-atom v04 values (kept in `$ICECORE_DATA/talk/protein/isolated_atoms/`) every error falls by 8 to 16% (most at 20 Å), and every claim on the slides holds. Coarse-grained at 3 Å, 100 nm is now 0.104, just over the 10% line; the protein bonding factor (0.92 ± 0.04, assumed) moves protein contrast by ±9%, so treat that band as marginal.

| 20S alone, error / shot noise | 20 Å | 7 Å | 3 Å |
|---|---|---|---|
| Coarse-grained (one bead per residue) | 2.8e-03 | 0.011 | 5.5e-03 |
| Map at 20 Å | 0.034 | 0.018 | 5.7e-03 |
| Map at 7 Å | 1.0e-03 | 4.6e-03 | 5.3e-03 |
| Map at 3 Å | 1.3e-04 | 2.8e-04 | 1.5e-03 |
| United atom | 2.5e-05 | 1.4e-04 | 1.8e-04 |
| Signal of the 20S in its window | 0.14 | 0.019 | 5.7e-03 |

| Whole field, 100 nm, one tilt | 20 Å | 7 Å | 3 Å |
|---|---|---|---|
| Coarse-grained (rows (a) minus (b)) | 0.060 | 0.168 | 0.104 |
| Map at 20 Å (estimate) | 0.32 | 0.17 | 0.073 |
| Map at 7 Å (estimate) | 8.7e-03 | 0.046 | 0.068 |
| Map at 3 Å (estimate) | 3.2e-04 | 2.8e-03 | 0.018 |
| United atom (hydrogen study) | 2.9e-04 | 1.2e-03 | 2.4e-03 |

- Stamps over 200 beam directions (`orient_sweep.py` on one mallard L40S, 13 Dec, 25 min per molecule, isolated atoms: the bonding correction lowers the scene-orientation stamp errors by 7 to 8% at 3 Å and 5 to 14% at 20 and 7 Å, which leaves the worst-direction counts at 3 Å unchanged (estimate from scaling the sweep by those ratios; at 7 Å the 20S goes from 5 to 4); orientation 0 is the scene orientation and reproduces the box study; files in `$ICECORE_DATA/talk/protein/mallard/`). 20S at 0.25 Å pixels, 12.5 to 20.5 nm along the beam; ribosome at 0.5 Å pixels, 26 to 32 nm. Stamps needed, worst direction (median), tested K 1 to 6, 8, 10, 12, 16, 24, 32:

| Stamps needed, worst of 200 (median) | 20S, 20 Å | 20S, 7 Å | 20S, 3 Å | Ribosome, 20 Å | Ribosome, 7 Å | Ribosome, 3 Å |
|---|---|---|---|---|---|---|
| One tilt | 1 (1) | 1 (1) | 1 (1) | 1 (1) | 1 (1) | 1 (1) |
| Average of 100 | 1 (1) | 1 (1) | 1 (1) | 1 (1) | 1 (1) | 2 (2) |
| Average of 10,000 | 3 (2) | 5 (4) | 12 (10) | 6 (5)* | 12 (10)* | 24 (16) |

  At 3 Å one ribosome stamp passes for 100 particles in 89 of 200 directions (scene orientation 9.1e-4, just under 1e-3); the slide quotes the worst direction. The scene orientations alone gave 3, 4, 10 (20S) and 5, 10, 24 (ribosome).
- Ribosome at 0.25 Å pixels (`box_study.py --n 2048`, scene orientation, K up to 16; `mallard/box_ribosome_80S_n2048_L512_px025_errors.npz`): the 3 Å band error is within 4% of the 0.5 Å box, so the 3 Å counts hold. The 20 Å and 7 Å errors are up to 2.6× and 1.35× larger, so the scene orientation needs 8 stamps at 20 Å (not 5) and 12 at 7 Å (not 10) for 10,000. *The ribosome's 20 and 7 Å counts above are therefore low; a 0.25 Å orientation sweep would fix them (not run).
- Build time (v06, 14 Dec 11:38; `timing_split.py --repeat 5`, bonding correction, 20S alone, 73 slices of 1024² at 0.25 Å, M3 Max CPU with 12 threads, best of 5, start load 5 from background apps). The table now takes every time from this one machine: all atoms 1.05 s, nearly all of it FFTs (one per element present in a slice), 8 ms spreading the atoms; united atoms 0.98×; beads 3.0× (17.4 bead types per slice against 5.5 elements, each its own FFT); maps make 0.06×, 0.10×, 0.44× and build 0.004×, 0.007×, 0.017× (20, 7, 3 Å). Whole-lamella checks in the notes: beads 261 against 67 s for the potential of rows (a) and (b) on the L40S (3.9×), united atoms 82.3 against 83.3 ms per slice on the Mac GPU (`forward/runs/h_cost`). Stamps: make 1.07 s per molecule and direction (all-atom potential and slab sums), so about 3.3 h for the 11,000 directions of a 3 Å set (20S, estimate); placing one copy 3.8 ms per stamp (shift and add into a 4096² slice) against 7.9 ms to spread the 20S atoms. The isolated-atom timing file is kept in `isolated_atoms/`.
- HPC estimates on the slides (v07, 14 Dec; Colin: no laptop times on slides), from forward's HPC table (`forward/hpc_times.json`, commit 9efa281). One L40S builds the lookup-table potential of the full 4096² field at 29 ms per 2.5 Å slice (2.5 × 10⁵ atoms per slice, water and macromolecules as atoms) and bins atoms at 16 ns each: 134 ns per atom, so one 20S proteasome inside a lamella costs about 13 ms. Beads 3.9× (rows (a) and (b) on the L40S); united atoms 0.99× (L40S macromolecule slice potentials, `hydrogen_study_mip`); maps 0.004× to 0.017× (CPU ratios above). Stamp sets: a 1024² box slice costs 29 ms × (1024 / 4096)² = 1.8 ms, plus binning, so 0.13 s per direction for the 20S proteasome (73 slices) and 0.23 s for the ribosome (122 slices at 0.5 Å); directions at 3 Å, 4π(R / 3 Å)² with R half the thickness: 11,000 and 32,000; about 25 min and 2 h. Placing one copy is 2.1× faster than spreading its atoms (CPU timing above; not measured on the GPU). All estimates, in `numbers.json` under `l40s`.
- The slide-recommend piece (`talk/recommendations/numbers.json`, 13 Dec 20:51) matches these 20S values for united atoms, beads and 2 stamps (scene orientation); its `map4` entry, its beads build time (2.9×, now 3.2×), its united-atom 0.68× (now 1.0×) and the hard-coded `stamps_needed_4A` (2 and 6) and N_max values predate v04 and the orientation sweep (now 12 and 24 at 3 Å).

## Layout (v07, 14 Dec)

Rules 11 to 20 of `talk/deck/FEEDBACK.md` and the v06 accuracy review: plain sentences at the top, the table, sketch and plots in the middle, and one take-home line at the bottom (Wingdings square bullet, not bold, left-aligned), every threshold written out against the shot noise of one tilt. Band names as deck slide 3: 20 Å shape, 7 Å helices and sheets, 3 Å side chains. Every time names its hardware and what it counts. The backup slide is retitled "Surrogates: Precomputed Protein Stamps" (nothing is learned; stamps hold every atom, so they are not coarse-grained). The grey band in both figures is labelled "fails for one tilt". `build_slides.py` asserts every claim against `numbers.json`. Speaker notes have five lines and no empty lines.

v07 (Colin on v06: no undefined terms, less text, HPC estimates, his voice): "20S proteasome" at every use; table columns cut to size and build time on one L40S (estimate), with the definitions in the size column ("1 per residue", "heavy atoms, H merged") and one caption line for map at d; three caption lines under the table; the stamp slide has two lines at the top and no laptop times; "N" is defined where it is used.

## Radiation damage backup slide (14 Dec)

Piece slide 3, "Sample: Radiation Damage, Ice and Protein". `damage_numbers.py` writes `damage.json`; nothing is simulated. Errors are in % of the shot noise of one tilt, at tilt 1 (3 e/Å²) and tilt 41 (120 e/Å²), at 20, 7 and 3 Å.

| Row | Tilt 1 | Tilt 41 | Cost | Source |
|---|---|---|---|---|
| Ice thinning | 0.02, 0.03, 0.05 | 0.9, 1.0, 2.1 | about 1× | estimate: layer lost / 1000 Å × water texture power |
| Hydrogen bubbles | 0 | visible if reached | about 3× (1× continuum water) | onset scaled from 100 and 120 keV, estimate |
| Damage envelope | 0.03, 0.2, 0.2 | 46, 25, 9.9 | about 1× | talk/motion `beam_ladder.json` |
| Atom jumps | 1.1, 2.7, 3.2 | not run | about 6× | talk/motion, measured at tilt 1 |
| Carboxyl and sulfur loss | 0, 0.07, 0.02 | 0, 0, 0 | about 1× | estimate |

- Weak points. The carboxyl dose constant (50 e/Å², range 30 to 100) is our reading of three residues in Bartesaghi et al. 2014, not a published fit. No cryo-EM dose was found for sulfur loss, so it gets the same constant. The measured envelope already contains some carboxyl loss, so that row partly counts it twice. At tilt 41 the row is 0 because the envelope has already removed the 7 and 3 Å signal. At 20 Å only the coherent loss is counted.
- Bubbles: the 1/β² scaling to 300 kV is an approximation, and neither source is a lamella of a cell; no onset for lamellae was found. The series passes the lowest onset (about 90 e/Å²) near tilt 30.
- Mass loss of the protein before bubbling: no number found. Tying it to the bubbles is our assumption, from Leapman and Sun 1995.
- Sources read: Bartesaghi 2014, Cheng 2014, Leapman and Sun 1995, and the ice passage of McMullan 2015. Wright 2006 is quoted through McMullan 2015. Only the abstract of Hattne 2018 was seen. All seven DOIs were matched to their titles on Crossref.

## Not done

- No water around the target. The representation errors (slide 1) use the scene orientation only; the stamps use 200 directions.
- No real EM map: the maps are ideal blurred potentials, and a real map also needs an absolute scale in volts.
- The stamp test uses a plane wave on an isolated molecule. `RUN_PLAN.md` describes the full-lamella test.
