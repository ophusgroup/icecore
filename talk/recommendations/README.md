# Opening and Roadmap slides

Two slides for the Biohub talk (15 Dec 2026), the bookends of the main line:

1. Opening, after the title slide and before the benchmark: "How Much Physics and Sample Detail?" (title proposal; Colin decides). Native-shape figure: the nested lamellae of one atomic cell (beam vertical), the grid of sample representations against forward models with the reference cell, and the yardstick (noise of one tilt, noise of N particles, N_max).
2. "Recommendations for the Roadmap" (slide 16 of v02). Native-shape figure: N_max near 4 Å for each physics rung at 200 nm and for each 20S representation, the time split of one benchmark pass, and the status of the experimental anchors. Three one-line recommendations; evidence, who and cost in the speaker notes.

Piece: `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_recommendations_v01.pptx`, built from a copy of the v02 deck. Previews: `Talks/2026_CZI_cryoET/recommendations/preview_v01_slide*.png` (Quick Look does not draw subscripts or the Wingdings square bullets). `panel_notes.md` has five points for the panel "How Much Physics is Enough for Version One".

## Rebuild

```bash
~/data/icecore/forward/bin/py collect_numbers.py      # numbers.json from the forward runs (numpy)
/Users/cophus/miniconda3/bin/python3 build_slides.py v01
./render.sh v01                                       # previews and check_text.py
```

`collect_numbers.py` reads `cell1000m_rowc/grid.json` (final row (c), both water seeds from the L40S workstation; the provisional `cell1000s_rowc` only if it is missing; `--grid TAG` to choose), `cell1000m_rowc/cost.json` for the time split (a clean pass on one L40S, `--cost TAG`), and `cost_mac/cost_table.json` for the per-rung times on the M3 Max. Rerun all three steps when any of these change; the chart values and the notes follow.

## Title options for the opening slide

- How Much Physics and Sample Detail? (used)
- Forward Model Accuracy Against Cost
- Question: Physics, Sample Detail, and Cost

## Recommendations and their evidence

| Recommendation (slide line) | Evidence | Source |
|---|---|---|
| Version one: inelastic multislice and a measured defocus per tilt | Near 20 Å every rung passes one tilt to 800 nm. Near 4 Å at 200 nm: N_max 0.71 (weak phase), 0.80 (strong phase), 4.7 (single scattering), 30,000 (multislice without the zero-loss term). In one clean pass on an L40S (13 min): making the water 76%, potential 12%, multislice waves 11%, projections 1%. Run alone on the M3 Max with atoms in memory, a 200 nm multislice image takes 99 s against 4.5 s for the weak phase projection. Beam terms under 1% each of a 200 nm run, tilt path +28% slices; magnification distortion 0.5% = 3.1x the noise of one tilt near 20 Å | `numbers.json` (grid.json, cost.json); `talk/beam_detection/README.md` |
| Keep proteins atomic and model bulk water as a seeded statistical field | 20S near 4 Å (100 nm noise): united atoms N_max 4,200, 4 Å map 340, beads 120, two stamps 12,000. Making the water 76% of a pass. Gaussian field: transmission 0.1%, solvent noise 2 to 4% near 4 Å to 200 nm (128 Å box). Continuum water: systematic N_max 1,900 / 360 / 77 at 100 / 200 / 800 nm; its mask costs 0.51 s per slice against 0.57 s for explicit water; beads build 2.3x slower | `talk/protein/README.md`; `talk/water/README.md`; protein and water slide notes |
| Share a seeded benchmark with reference outputs and measure the missing anchors | Tests caught a 0.13% water lattice that grew with thickness. Inputs 70 MB, outputs 3.5 GB per representation and seed. Anchors: mean inner potential 2σ high; Rice 2018 aperture loss consistent only for 9 to 13 mrad (angle not stated); inelastic mean free paths 395 and 314 nm in use; no measurement of lamella tilt during exposure (5 mrad halves 4 Å at the faces of 100 nm); no dataset of a known particle at known thickness | `talk/golden_tests/anchors.md`; golden tests slide notes; `talk/motion/magnitudes.md` |

Who and cost, where the results support it: any multislice code can run version one today (ours agrees with abTEM to 1e-3 on the exit wave), at 11% of a pass for the waves; the water field is the place for a surrogate effort, and its validation inside the benchmark is a planned run (`talk/water/RUN_PLAN.md`); the shared reference costs 70 MB of inputs and 3.5 GB per representation and seed; one row (c) pass takes 13 min on one L40S GPU with the water made on 32 CPU threads. The measurements need a microscope group; we have no cost estimate for them.

## Names

Follows `talk/deck/CONVENTIONS.md`: rung 5 is "inelastic multislice", the opening grid rows are "coarse-grained proteins", "atomic proteins, continuum water", "atomic proteins, atomic water", and the noise is the counting noise of one tilt. The 20S chart keeps "residue beads" as the protein slide does, since it names a protein representation, not a grid row.

## Agreement with the take-home messages

Checked against `talk/synthesis/take_home.md` (20:08): projection 0.7 and multislice 30,000 at 200 nm near 4 Å; continuum water 360 at 200 nm; united atoms 4,200 and beads 120 for the 20S; making water about 2x all the physics. That ratio came from the Mac run that shared the GPU; the clean L40S pass gives 3.2x (608 s of water against 188 s of binning, potential and waves), so the take-home line should say about 3x. Same grid file (`cell1000s_rowc`, seed 1).

## Open

- The time split (76 / 12 / 11 / 1%) is the clean pass of `cell1000m_rowc`, seed 1, on one NVIDIA L40S GPU with the water made on 32 CPU threads (795 s). The 45 min Mac pass (`cell1000s_rowc`) shared the GPU and is not used.
- The opening slide overlaps "Benchmark: How We Score Each Model" (benchmark piece); the orchestrator may keep only one of the two yardstick explanations.
- Offering the scene and reference outputs publicly is Colin's decision; the notes say "we propose".
