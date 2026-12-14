# Protein slides

Slides "Sample: Protein Representation" and "Learned Surrogates: Coarse Graining Proteins" of the Biohub talk (15 December 2026). The piece is `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_protein_v01.pptx`, its figures are in `Talks/2026_CZI_cryoET/protein/`, and the data are in `$ICECORE_DATA/talk/protein/`. `make_all.sh` rebuilds everything.

## What is computed

**Box study** (`box_study.py`). One reference target of the scene (20S proteasome or ribosome), in its scene orientation, alone in vacuum in a periodic box. It is run through multislice (2.5 Å slices, band-limit absorptive term, 300 kV) with the `icefwd` engine, which is imported read-only. The 20S uses 1024² pixels of 0.25 Å in a 256 Å box; the ribosome uses 1024² pixels of 0.5 Å in a 512 Å box.
- Representations: all atoms with explicit hydrogens (reference), united atoms (as `forward/scripts/hydrogen_study.py`), residue beads (bead types and potentials of benchmark row (a), `icefwd.realscene.BeadScene`), and ideal maps at 3, 7 and 20 Å (the all-atom potential blurred by a 3D Gaussian that halves the amplitude at 1/d).
- Stamps: the all-atom slices split into K slabs of equal thickness. Each slab becomes one transmission exp(iσV − A/2) at its potential-weighted depth, with free-space propagation between the stamps.

**Errors** (`analyze_box.py`). Images use the benchmark optics (3 µm underfocus at the mid-plane, C_s 2.7 mm, 10 mrad). The error is the power spectrum of c_rep − c_all inside the target window (instance radius with a 20 Å cosine edge, as in `talk/noise`), divided by the shot noise of one tilt, 1/(D⟨I_zlp⟩) with D = 3 e/Å² and ⟨I_zlp⟩ of a 100 nm lamella from benchmark row (c).

**Whole lamella** (`lamella_errors.py`). It uses saved runs only: the hydrogen-study exit waves (proteins and RNA, 25 and 100 nm) for united atoms, and rows (a) (`cell1000m_rowa`) and (b) (`cell1000s_rowb`) for beads. Map rows are estimates: the error-to-signal ratio of one molecule times the image signal of the lamella.

## Error axis and pass line (deck `talk/deck/CONVENTIONS.md`)

- y on every plot: error power of the image over the shot noise power of one tilt (Poisson noise of a 3 e/Å² energy-filtered image, ⟨I_zlp⟩ of a 100 nm lamella from `cell1000m_rowc`), band means at 20 Å (16 to 25 Å, structures), 7 Å (5.6 to 8.75 Å, helices and β sheets) and 3 Å (2.4 to 3.75 Å, residues).
- Proposed pass line: 10% of the shot noise of one tilt. An error that is the same in every copy of an average of N particles must stay below 10% / N; the slides show N = 100 and 10,000.

## Results (14 December, v04)

| 20S alone, error / shot noise | 20 Å | 7 Å | 3 Å |
|---|---|---|---|
| Coarse-grained (one bead per residue) | 3.3e-3 | 1.3e-2 | 6.0e-3 |
| Map at 20 Å | 4.0e-2 | 2.1e-2 | 6.2e-3 |
| Map at 7 Å | 1.2e-3 | 5.3e-3 | 5.8e-3 |
| Map at 3 Å | 1.5e-4 | 3.3e-4 | 1.6e-3 |
| United atom | 2.9e-5 | 1.6e-4 | 2.0e-4 |
| Signal of the 20S in its window | 0.16 | 2.2e-2 | 6.2e-3 |

| Whole field, 100 nm, one tilt | 20 Å | 7 Å | 3 Å |
|---|---|---|---|
| Coarse-grained (rows (a) minus (b)) | 0.070 | 0.19 | 0.11 |
| Map at 20 Å (estimate) | 0.37 | 0.20 | 0.080 |
| Map at 7 Å (estimate) | 0.010 | 0.053 | 0.074 |
| Map at 3 Å (estimate) | 3.8e-4 | 3.3e-3 | 0.020 |
| United atom (hydrogen study) | 3.5e-4 | 1.4e-3 | 2.6e-3 |

- Stamps needed for an average of 10,000 (20S 18 nm, ribosome 30.5 nm along the beam): 3 and 5 at 20 Å, 4 and 10 at 7 Å, 10 and 24 at 3 Å (tested K: 1 to 6, 8, 10, 12, 16, 24, 32). One stamp passes for an average of 100 in every band.
- Build time (`timing_split.py`, 20S alone, 73 slices of 1024² at 0.25 Å, M3 Max CPU, best of 3, load 5 to 12): all atoms 0.96 s, nearly all of it FFTs (one per element present in a slice); spreading the atoms 9 ms. United atoms 1.0× in this box (same FFTs). The table takes united atoms from the forward h_cost run (`forward/runs/h_cost/h_cost_t1000.json`: 100 nm of the cell, 4096², Mac GPU, multislice 82.3 against 83.3 ms per slice, potential 0.97×, with 2.7× fewer atoms per slice); it replaces the hydrogen-study 0.7× (potential of proteins and RNA only). Beads 3.2× (17 bead types per slice against 5.5 elements). Maps: make from a model 0.056×, 0.099×, 0.52× and build the slices 0.005×, 0.008×, 0.019× (20, 7, 3 Å). Stamps: make 1.0 s once per molecule and direction; one copy 4 ms per stamp (shift and add into a 4096² slice).
- The slide-recommend piece (`talk/recommendations/numbers.json`, 13 Dec 20:51) matches these 20S values for united atoms, beads and 2 stamps; its `map4` entry and the hard-coded 4 Å / N_max values there predate v04.

## Not done

- No water around the target, and only one orientation per target.
- No real EM map: the maps are ideal blurred potentials, and a real map also needs an absolute scale in volts.
- The stamp test uses a plane wave on an isolated molecule. `RUN_PLAN.md` describes the full-lamella test.
