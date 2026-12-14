# Protein slides

Slides "Sample: Protein Representation" and "Learned Surrogates: Coarse Graining Proteins" of the Biohub talk (15 December 2026). The piece is `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_protein_v01.pptx`, its figures are in `Talks/2026_CZI_cryoET/protein/`, and the data are in `$ICECORE_DATA/talk/protein/`. `make_all.sh` rebuilds everything.

## What is computed

**Box study** (`box_study.py`). One reference target of the scene (20S proteasome or ribosome), in its scene orientation, alone in vacuum in a periodic box. It is run through multislice (2.5 Å slices, band-limit absorptive term, 300 kV) with the `icefwd` engine, which is imported read-only. The 20S uses 1024² pixels of 0.25 Å in a 256 Å box; the ribosome uses 1024² pixels of 0.5 Å in a 512 Å box.
- Representations: all atoms with explicit hydrogens (reference), united atoms (as `forward/scripts/hydrogen_study.py`), residue beads (bead types and potentials of benchmark row (a), `icefwd.realscene.BeadScene`), and ideal maps at 4, 8 and 20 Å (the all-atom potential blurred by a 3D Gaussian that halves the amplitude at 1/d).
- Stamps: the all-atom slices split into K slabs of equal thickness. Each slab becomes one transmission exp(iσV − A/2) at its potential-weighted depth, with free-space propagation between the stamps.

**Errors** (`analyze_box.py`). Images use the benchmark optics (3 µm underfocus at the mid-plane, C_s 2.7 mm, 10 mrad). The error is the power spectrum of c_rep − c_all inside the target window (instance radius with a 20 Å cosine edge, as in `talk/noise`), divided by the counting noise of one tilt, 1/(D⟨I_zlp⟩) with D = 3 e/Å² and ⟨I_zlp⟩ of a 100 nm lamella from benchmark row (c).

**Whole lamella** (`lamella_errors.py`). It uses saved runs only: the hydrogen-study exit waves (proteins and RNA, 25 and 100 nm) for united atoms, and rows (a) and (b) for beads once row (a) is done. Map rows and, until then, the bead row are estimates: the error-to-signal ratio of one molecule times the image signal of the lamella.

## Adequacy (from the noise slide, proposed)

- One tomogram: band-mean error below the counting noise of one tilt, in the 20 Å band (16 to 25 Å), over the whole field.
- Subtomogram average of N = 10^4 particles: band-mean error of the target below the noise divided by N, in the 4 Å band (3.2 to 5 Å).

## Results (13 December)

| 20S, 4 Å band, error / noise of one tilt | Value | Against 10^-4 |
|---|---|---|
| United atom | 2.4 × 10^-4 | 2.4× over |
| Map at 4 Å | 2.9 × 10^-3 | 29× over |
| Residue beads | 8.6 × 10^-3 | 86× over |
| One stamp (18 nm thick) | 2.8 × 10^-4 | 2.8× over |
| Two stamps (9 nm) | 8.1 × 10^-5 | passes |

- Ribosome (30.5 nm along the beam): one stamp is 1.1 × 10^-3, and 6 stamps (5 nm each) pass.
- At 20 Å, every option is far below one tomogram's threshold. In a 100 nm lamella, united atoms are at 3.5 × 10^-4 of the noise and a 20 Å map at 0.37 (estimate).
- Build time of the 20S potential on one CPU, 256 Å box: all atoms 6.5 s, united atoms 0.87×, beads 2.3× (one FFT per bead type per slice; 38 types).

## Not done

- No water around the target, and only one orientation per target.
- No real EM map: the maps are ideal blurred potentials, and a real map also needs an absolute scale in volts.
- The stamp test uses a plane wave on an isolated molecule. `RUN_PLAN.md` describes the full-lamella test.
