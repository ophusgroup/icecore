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
- Build time (`timing_split.py`, 20S alone, 73 slices of 1024² at 0.25 Å, M3 Max CPU, best of 3, load 5 to 12): all atoms 0.96 s, nearly all of it FFTs (one per element present in a slice); spreading the atoms 9 ms. United atoms 1.0× in this box (same FFTs). The table takes united atoms from the forward h_cost run (`forward/runs/h_cost/h_cost_t1000.json`: 100 nm of the cell, 4096², Mac GPU, multislice 82.3 against 83.3 ms per slice, potential 0.97×, with 2.7× fewer atoms per slice); it replaces the hydrogen-study 0.7× (potential of proteins and RNA only). Beads 3.2× in this box (17 bead types per slice against 5.5 elements); the table now takes the whole benchmark lamella on the L40S, 261 against 67 s to build the potential of rows (a) and (b) (`cost.json` of the `cell1000mip` rows, nothing else on the GPU), 3.9×. Maps: make from a model 0.056×, 0.099×, 0.52× and build the slices 0.005×, 0.008×, 0.019× (20, 7, 3 Å). Stamps: make 1.0 s once per molecule and direction; one copy 4 ms per stamp (shift and add into a 4096² slice).
- The slide-recommend piece (`talk/recommendations/numbers.json`, 13 Dec 20:51) matches these 20S values for united atoms, beads and 2 stamps (scene orientation); its `map4` entry, its beads build time (2.9×, now 3.2×), its united-atom 0.68× (now 1.0×) and the hard-coded `stamps_needed_4A` (2 and 6) and N_max values predate v04 and the orientation sweep (now 12 and 24 at 3 Å).

## Layout (v04 review, 14 Dec)

Colin's rules 11 to 20 (`talk/deck/FEEDBACK.md`): each slide has plain sentences at the top (slide 1: what the errors are measured against; slide 2: the stamp definition and its cost per copy), the table, sketch and plots in the middle, and only the two take-home lines at the bottom, each written out against "10% (or 10% / N) of the shot noise of one tilt". The grey band in both figures is labelled "fails for one tilt". `build_slides.py` asserts every take-home claim against `numbers.json`. Speaker notes have five lines and no empty lines.

## Not done

- No water around the target. The representation errors (slide 1) use the scene orientation only; the stamps use 200 directions.
- No real EM map: the maps are ideal blurred potentials, and a real map also needs an absolute scale in volts.
- The stamp test uses a plane wave on an isolated molecule. `RUN_PLAN.md` describes the full-lamella test.
