# Sample potential slides

Figures and the slide builder for two slides of the Biohub digital twin talk (Dec 15 2026), "Sample: Atomic Potentials and Pixel Size" and "Sample: Explicit or United-Atom Hydrogen", plus a backup slide on the mean inner potential of ice.

The figure scripts import `icefwd` from `../../forward` read-only and run with the forward Python (`/Users/cophus/repos/tempest/.venv/bin/python`). The slide builder needs only python-pptx (`/Users/cophus/miniconda3/bin/python3`).

| Script | Output (in `Talks/2026_CZI_cryoET/sample_potential/`) | Source of the numbers |
|---|---|---|
| `fig_bandlimit.py` | `fig_bandlimit.png`, `bandlimit_fractions.json` | Kirkland scattering factors, first Born cross-section beyond the band limit 1/(3 dx) |
| `fig_hydrogen.py` | `fig_hydrogen.png` | Exit waves of `forward/scripts/hydrogen_study.py` (cell1000, 25 and 100 nm) |
| `fig_mip.py` | `fig_mip.png` | Literature values in `mip_literature.md`, scaled to 0.94 g/cm3 |
| `build_slides.py` | `../20261215_CZI_cryoET_sample_potential_v01.pptx` | Copies slides 3 and 4 of the v02 deck and adds sketches, figures, text and notes |

`one_slide.py` writes a one-slide copy of a deck for Quick Look rendering. Line widths are checked with `Talks/2026_ACOM_Covalent/check_text.py`.

The pixel-size transmission numbers on slide 1 come from the forward pixel study (`forward/README.md`). The coarse-pixel test of the absorbed-electron add-back was still running when these slides were built.
