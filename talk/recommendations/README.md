# Opening, Roadmap and scoring slides

Four slides for the Biohub talk (15 Dec 2026). The deck maps them by position; slide 4 was added for v06 and goes right before slide 3 in the deck (order there: 1, 2 ... 4, 3):

1. Opening, after the title slide: "Forward Model Choices and Compute Cost" (Colin decides). Example benchmark (nested lamellae) and the grid of sample models against forward models; "more physics" at the arrow head; take-home line is Colin's rewrite.
2. "Recommendations for the Roadmap": column heads are the recommendations (use absorptive multislice; keep proteins atomic; measurements needed). Error / shot noise at 200 nm per forward model and per 20S representation (bands keyed by their short names, 20 Å shape, 7 Å helices, sheets, 3 Å side chains; proposed 10% pass line, 10% / 100), time per image on the M3 Max GPU and build time against all atoms on the M3 Max CPU (20S alone, the machine of protein slide 14: united atoms 1.0×, 3 Å map 0.02× plus 0.4× to make, beads 3.0×). Under the charts, at 14 pt (render check: text at least 14 pt where possible): "Absorptive multislice: about 10% over multislice; it sets the zero-loss dose, not the contrast"; "Atomic water: continuum water misses up to 38% of the shot noise of one tilt" and "A random-field surrogate for bulk water is 26× cheaper; its border with proteins is untested". The phonon point, the per-slice water times (5.6 against 146 ms) and making the water for a tilt series (7.4 h, 32 CPU threads) are in the notes. Right: measurement cards (12 pt) and the cost of the recommended model at 13 to 14 pt (41 tilts, 800 nm field, 200 nm lamella; one L40S: 11.5 h at 1 Å pixels; 0.25 Å pixels (3 Å): 416 GB, over its 46 GB). The v05 time bar is gone. Take-home: errors below 10% of the shot noise of one tilt.
3. "Benchmark: Scoring Each Model": the error axis as a line under the title; error spectra with the three bands and the reference cost; shot noise of one tilt, the 10% pass line and 10% / 100 against thickness (relative to shot noise with no sample) with the weak phase projection and multislice errors in the 20 Å band; L, L_in and L_out defined (v06: L_in inelastic mean free path, L_out elastic scattering outside the aperture); the Rice comparison is at the same slit and aperture: this model gives 346 nm at 14 mrad and 20 eV, 7% above the measured 322 nm; the benchmark cell is 280 nm at 10 mrad and 15 eV; reference cost says what it counts; take-home: the proposed pass line.

4. "Benchmark: Shot Noise and Pass Line" (v06, Colin: "I miss the little sketches"): shot noise power of one tilt against thickness (exp(t / L), L = 280 nm, the benchmark lamellae marked), and the proposed pass line against the number of particles averaged N: noise power 1 / N, pass line 10% / N, and a model error (20S as a 3 Å map, 3 Å band) that stays flat and passes up to N ≈ 70. Text answers his 1/N against 1/√N question: power axis, amplitude SNR grows as √N, 10% / N in power is 32% / √N in amplitude, random errors average down. Slide 3's y labels now say power. No transition XML (Colin can add a Morph).

v06 review fixes (14 Dec, accuracy review): opening row (a) is "coarse-grained proteins, continuum water", the field 100 × 100 nm; "one tilt" not "one tomogram"; benchmark slit 15 eV (L_in 395 nm, forward/icefwd/potential.py), 20 eV only beside Rice's 322 nm; every time names its machine and what it counts. Lines with a Cambria Math run get an exact spacing in points: Cambria Math's Windows line height is 5.58 em (Arial 1.12 em, read from PowerPoint's Cambria.ttc), so a percentage spacing would push those lines down in PowerPoint; Quick Look does not show it (found by the tilt piece). Not yet opened in PowerPoint.

v05 layout (Colin's v04 review, FEEDBACK rules 11 to 20): one take-home line at the bottom of each slide (20 pt square bullet at 6.12 in, as in the beam piece), other text at the top or beside the plots, notes as at most five fragments with no empty lines. Rung 5 is "absorptive multislice". Band labels, L and the mean free paths follow `talk/deck/LITERATURE.md` (14 Dec): 20 Å shape, detection; 7 Å helices as rods, sheets as plates; 3 Å side chains, residue register (Pintilie & Chiu 2021; Casañal et al. 2019); a fourth band at 4.5 Å is Colin's call, not added. L is the decay length of the zero-loss image inside the objective aperture: 322 nm measured with a 20 eV slit and a 100 µm (about 14 mrad) aperture (Rice et al. 2018), 279 nm in the benchmark cell at 10 mrad (the 70 µm aperture on a Krios). L_in is 395 nm with a 15 eV slit, 435 nm with 20 eV; 314 nm is not a Dickerson 2022 measurement and is no longer quoted.

Piece: `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_recommendations_v01.pptx`. `panel_notes.md`: five points for the panel, as fragments.

## Rebuild

```bash
~/data/icecore/forward/bin/py collect_numbers.py      # numbers.json from the forward runs (numpy)
/Users/cophus/miniconda3/bin/python3 build_slides.py v01
./render.sh v01                                       # previews and check_text.py
```

`collect_numbers.py` reads `cell1000mip_rowc/grid.json` (bonding correction, ICEFWD_BONDING=all, forward 2844b1d; error / shot noise per band, 20 / 7 / 3 Å; checked against the seed-1 spectra in analysis.npz) and its `analysis.npz` (error spectra at 200 nm, zero-loss intensity), `cell1000m_rowc/cost.json` (the clean L40S pass; the bonding rerun did not make its water in the run, 350 s against 795 s, so its cost.json is not a full pass), `cost_mac/cost_table.json` (time per image), and the protein piece's 20S spectra in `~/data/icecore/talk/protein/` (band means recomputed with the forward band limits). Symbols are Cambria Math italic, ASCII letters (Unicode math italic letters hang Quick Look).

## Title options for the opening slide

- Forward Model Choices and Compute Cost (used)
- Overview: Sample, Physics, and Cost

## Evidence (all in numbers.json; error / shot noise of one 3 e/Å² tilt)

- Physics, 200 nm (20 / 7 / 3 Å, bonding correction): weak phase 0.31 / 0.43 / 1.1; strong phase 0.15 / 0.37 / 1.0; single scattering 0.29 / 0.17 / 0.16; multislice 8e-5 / 3e-5 / 3e-5. Thickest lamella under the 10% line: weak phase 100 / 91 / 35 nm, strong phase 155 / 101 / 36 nm, single scattering 102 / 134 / 149 nm, multislice 800 nm (isolated atoms gave 85 / 82 / 34, 141 / 95 / 35, 87 / 113 / 131). L = 280 nm (279 nm with isolated atoms).
- 20S (100 nm noise), 3 Å, bonding correction (protein d4ec017): united-atom H 1.8e-4, 3 Å map 1.45e-3 (under 10% / N to N ≈ 70), beads 5.5e-3 (protein piece's stored band values). Build time against all atoms on the slide (protein v06, 20S alone, 73 slices of 1024², M3 Max CPU, as protein slide 14): united atoms 0.98x, 3 Å map 0.017x to build and 0.44x to make, beads 3.0x. Whole lamella, in the notes: united atoms 0.97x (Mac GPU, 82.3 against 83.3 ms per slice), about 0.86x on the L40S (slide 10's estimate, 33.5 against 28.7 ms per slice), beads 3.9x (L40S, 261 against 67 s).
- Stamps (protein 0fe407f), 3 Å, worst of 200 beam directions: 2 per molecule for an average of 100 (the ribosome; the 20S needs 1), 12 (20S) or 24 (ribosome) for 10,000. Per copy 4.2 ms per stamp against 9.4 ms to place the atoms, so 12 stamps cost about 50 ms. Read from the protein piece's numbers.json; the hard-coded 4 Å counts (2 and 6), the 4 Å 20S errors and the beads 2.3x are gone.
- Time: 13 min per L40S pass, 76% making the water (32 CPU threads); 200 nm image on the M3 Max GPU, potential and propagation with the atoms in memory, 4.5 s (weak phase) to 99 s (multislice), 109 s absorptive (+10%).
- Water (water piece): continuum water leaves out up to 38% of the shot noise of one tilt (continuum_summary.json solvent_max, 3 Å, 200 nm); per 2.5 Å slice of a 1000 × 1000 Å field, a Gaussian field draw is 5.6 ms on the L40S against 137 ms making water (32 CPU threads) + 9.0 ms explicit potential = 146 ms, 26x (time_water.json).
- Tilt series of the recommended model (talk/tilt_geometry/numbers.json, lamellae 200): 41 tilts to ±60°, 800 nm field, one L40S, potential, transmission and propagation, atoms already made: 11.5 h at 0.98 Å pixels (26 GB), 32 h at 0.49 Å (104 GB), 114 h at 0.244 Å (416 GB); the L40S has 46 GB; making the water 7.4 h on the CPU.
- L of ice in this model at 14 mrad and 20 eV: 346 nm, 7% above Rice's 322 nm (physics ladder notes; LITERATURE.md); absorptive term's contrast change under 3e-4 of the shot noise of one tilt (ladder notes).

## For the orchestrator

- Under the 10% line the take-home "One tomogram, 20 Å: even the weak phase projection holds to 800 nm" is not true: with the bonding correction (cell1000mip_rowc) it passes to 100 nm (85 nm with isolated atoms). `grid.json` measures t_max_nm at the 10% line and agrees with numbers.json to the nm.
- "Making the water takes 2 to 3x as long as all the physics": the clean pass gives 3.2x.
