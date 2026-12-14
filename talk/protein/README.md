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
- Subtomogram average: an error that repeats in every copy is read as N_max = counting noise of one tilt / band-mean error power of the target, in the 4 Å band (3.2 to 5 Å), the number of particles we can average before it shows (deck `talk/deck/CONVENTIONS.md`). The stamp test asks for N_max above 10^4, the 4 Å threshold of the Tradeoffs grid.

## Results (13 December)

| 20S, 4 Å band | Error / noise of one tilt | N_max |
|---|---|---|
| United atom | 2.4 × 10^-4 | 4,200 |
| Map at 4 Å | 2.9 × 10^-3 | 340 |
| Residue beads | 8.6 × 10^-3 | 120 |
| One stamp (18 nm thick) | 2.8 × 10^-4 | 3,600 |
| Two stamps (9 nm) | 8.1 × 10^-5 | 12,000 |

- Ribosome (30.5 nm along the beam): one stamp gives N_max 890, and 6 stamps (5 nm each) 12,000.
- At 20 Å, every option is far below one tomogram's threshold. In a 100 nm lamella, united atoms are at 3.5 × 10^-4 of the noise and a 20 Å map at 0.37 (estimate).
- Build time (`timing_split.py`): slice potentials V and A of the 20S alone, 73 slices of 1024² at 0.25 Å, M3 Max CPU, best of 2: all atoms 1.6 s, united atoms 0.84× (1.2× faster), beads 2.9×. In this box the FFTs, one per species present in a slice, take 81% of the all-atom time; united atoms have the same 5.5 species per slice and 80,058 deposits (the bonded-H channel deposits at every heavy atom that carries H) against 96,773, and beads 17 species per slice. The table uses the deck's number for united atoms instead, 0.7× (1.45 to 1.5× faster), from the forward hydrogen study (`forward/runs/hydrogen_study/summary.json`, speedup_potential: proteins and RNA of the whole 1000 Å lamella, 25 and 100 nm, Mac GPU), as settled with the sample potential session; beads keep the box timing, labelled as such. An earlier run on the busy CPU (box_study.py) gave 6.5 s, 0.87× and 2.3×.

## Not done

- No water around the target, and only one orientation per target.
- No real EM map: the maps are ideal blurred potentials, and a real map also needs an absolute scale in volts.
- The stamp test uses a plane wave on an isolated molecule. `RUN_PLAN.md` describes the full-lamella test.
