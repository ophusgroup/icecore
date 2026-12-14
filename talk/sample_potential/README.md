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

The pixel-size transmission numbers on slide 1 come from the forward pixel study (`forward/README.md`). Slide 4 takes its errors from the coarse-pixel run. Only the 0.98 and 1.95 A grids were timed with the Mac running nothing else (41 s each); the 0.49 A grid and the 0.24 A reference were timed while other runs shared the GPU, so slide 4 quotes no speedup. The Mac 800 nm reference time (372 s in cost_mac) did not reproduce and is memory-bound; the clean ratio waits for the L40S rerun (coarse_pixel_mip), which times each pixel size alone.
