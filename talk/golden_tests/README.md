# Golden tests slide

Scripts for the slide "Golden Tests for Correctness Validation" of the Biohub digital twin talk (Dec 15 2026). Since Colin's reviews of v03 and v04 the slide gives general advice for any cryoET digital twin (analytic checks, code against code, experimental anchors): since v18 (the v17 redesign) it is a three-tier matrix: a grey label at the left of each row (analytic, code against code, experiment), two or three of our tests per row with their number and source in short phrases, plain boxes without colored stripes, one top line (the 10% / N pass line) and the take-home as one plain square-bullet line at 6.24 in, in the box all pieces share. The code row's criterion (agree to 10% / N) sits in its label. Sources, conditions and our own results are only in the speaker notes. The backup slide on the residual water lattice is still built but dropped from the deck. The test values, tolerances and literature anchors are in `anchors.md`.

| Script | Python | Output (in `Talks/2026_CZI_cryoET/golden_tests/` unless noted) | Time |
|---|---|---|---|
| `fig_cards.py` | forward (same as `golden_values.py`) | `cards/*.png`, the nine pictures of the slide since v22 (slide built by `talk/deck/build_v22.py`) | 30 s on CPU |
| `golden_values.py` | forward (`~/repos/tempest/.venv/bin/python`, with abTEM on `PYTHONPATH`, see the docstring) | `golden_values.json` | 30 s on CPU |
| `water_lattice.py` | scene (`~/data/icecore/env/scene/bin/python`) | `~/data/icecore/talk/golden_tests/water_lattice.json` | 35 s |
| `fig_water_lattice.py` | scene | `fig_water_lattice.png` | seconds |
| `aperture_loss.py` | scene | `aperture_loss.json`: predicted attenuation lengths of the zero-loss beam through the aperture against Rice et al. 2018, Table 2. Superseded for pure ice by `talk/physics_ladder/aperture_loss_vs_angle.py` (L = 343.8 nm at 14 mrad, 20 eV), which the slide notes now read | seconds |
| `build_slides.py` | `/Users/cophus/miniconda3/bin/python3` (python-pptx, Pillow) | `../20261215_CZI_cryoET_golden_tests_v01.pptx` | seconds |

`golden_values.py` takes `--device` and `--forward-runs`, so it runs on any machine with `icefwd`, abTEM and the saved pixel and slice studies. It imports `forward/icefwd` and the helpers of `forward/tests/test_golden.py` read-only, and adds analytic checks that the forward tests do not have yet: the scattering factor recovered from the grid potential of one atom, Gaussian spreading under free-space propagation, the image of a weak cosine phase grating, and the mean inner potential of a water block. These could move into `forward/tests/test_golden.py`.

`build_slides.py` measures every line on the cards with the Arial font files and stops if one would wrap. Bullets and titles are checked with `Talks/2026_ACOM_Covalent/check_text.py`.

No heavy runs are needed for this slide, so there is no run plan.

## What a public reference would need

| Item | Contents | Size (measured on our cell1000 runs) |
|---|---|---|
| Scene | scene code, seed, structure list, residue templates, lipid conformers | about 70 MB; the water is regenerated from the seed (about 20 minutes for cell1000 on one free workstation, from the scene session's rate) instead of storing 7 to 10 GB of atoms |
| Imaging conditions | 300 kV, C_s 2.7 mm, 3 µm underfocus at the mid-plane, 10 mrad aperture, coherent illumination, perfect energy filter, 4096² pixels of 0.2441 Å, 2.5 Å slices, 25 to 800 nm about z = 4000 Å | text |
| Reference images | noise-free contrast, 5 forward models × 6 thicknesses, float32, 4096² | 1.9 GB per sample representation and water seed |
| Reference exit waves | multislice with and without inelastic attenuation, 6 thicknesses, complex64 | 1.6 GB per sample representation and water seed |
| Metrics | band errors near 20 Å and 4 Å against shot noise, and the analysis code (`forward/scripts/analyze_ladder.py`) | under 1 MB |

For three sample representations, a second water seed and the target-only run, this is about 20 GB in float32, and less with 16-bit images or 2048² crops.
