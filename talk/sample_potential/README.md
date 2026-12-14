# Sample potential slides

Figures and the slide builder for slides of the Biohub digital twin talk (Dec 15 2026): "Sample: Atomic Potentials and Pixel Size", "Sample: Explicit or United-Atom Hydrogen", a backup slide on the mean inner potential of ice, and "Physics: Coarse Pixels, Absorbed Electrons" (slide 4, same three-zone sketch as slide 1).

The figure scripts import `icefwd` from `../../forward` read-only and run with the forward Python (`/Users/cophus/repos/tempest/.venv/bin/python`). The slide builder needs only python-pptx (`/Users/cophus/miniconda3/bin/python3`).

| Script | Output (in `Talks/2026_CZI_cryoET/sample_potential/`) | Source of the numbers |
|---|---|---|
| `fig_bandlimit.py` | `fig_bandlimit.png`, `bandlimit_fractions.json` | Kirkland scattering factors, first Born cross-section beyond the band limit 1/(3 dx) |
| `fig_hydrogen.py` | `fig_hydrogen.png`, `hydrogen_summary.json` | Exit waves of `forward/scripts/hydrogen_study.py` (cell1000, 25 and 100 nm); GPU time per slice from `forward/runs/h_cost/h_cost_t1000.json` |
| `fig_mip.py` | `fig_mip.png` | Literature values in `mip_literature.md`, scaled to 0.94 g/cm3 |
| `fig_coarse_pixel.py` | `fig_coarse_pixel.png`, `coarse_pixel_summary.json` | `forward/runs/coarse_pixel/metrics.json` and the shot noise at 3 e/A2 from `runs/cell1000s_rowc/analysis.npz` |
| `potential_cost.py` | `potential_cost_<device>.json` | Time to build one slice potential: icefwd lookup table, real-space table, direct integration along z (water slab, 0.25 A pixels). CPU (busy Mac) and Mac GPU (run by the forward session, 21:23) |
| `build_slides.py` | `../20261215_CZI_cryoET_sample_potential_<version>.pptx` (`python3 build_slides.py v02`) | Copies slides 3 and 4 of the v02 deck and adds sketches, figures, text and notes; slides 3 and 4 of the output are new |

`one_slide.py` writes a one-slide copy of a deck for Quick Look rendering. Line widths are checked with `Talks/2026_ACOM_Covalent/check_text.py`.

The pixel-size transmission numbers on slide 1 come from the forward pixel study (`forward/README.md`). Slide 4 takes its errors from the bonding-corrected L40S rerun `coarse_pixel_mip` (20, 7 and 3 A bands; `fig_coarse_pixel.py --run coarse_pixel_mip --runs ~/data/icecore/talk/sample_potential/mallard_runs`). Its speed-up comes from `coarse_timing.py` (mallard job `coarse_pixel_mip_timing`): each pixel size alone in its own process on one L40S, nvidia-smi logged every 2 s with no other process on that GPU; GPU time for the 25-800 nm stack 123.4 s at 0.24 A against 22.2 s at 0.98 A with the add-back (5.6x), repeats within 0.2%. The Mac times used before (372 s, 528 s) were memory-bound or shared the GPU and are no longer quoted. `aa_fraction.py` (mallard job `aa_fraction`) tests keeping f = 0.95 of Nyquist against 2/3 at the same theta_max for slide 1 (one L40S, rung 4, 25-200 nm, against cell1000mip_rowc): at 27 mrad, 2880^2 at f = 0.95 takes 15.5 s against 30.5 s for 4096^2 at f = 2/3, error at most 8e-5 of the shot noise of one tilt (rerunning the reference grid gives 3e-5); at 13 mrad the gain is 8.7 to 6.7 s because building the potential dominates. Data in ~/data/icecore/talk/sample_potential/mallard_runs/aa_fraction. `check_lines.py` measures every text line, not only bullets.
