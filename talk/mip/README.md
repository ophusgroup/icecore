# Mean inner potential slide

Literature review, figure and slide builder for "Sample: Mean Inner Potential of Ice" (Biohub digital twin talk, Dec 15 2026). The review and the recommendation for the forward model are in `literature.md`.

| Script | Output | Run with |
|---|---|---|
| `fig_mip.py` (uses `common.py`, `values.py`) | `Talks/2026_CZI_cryoET/mip/fig_mip.png`, `mip_numbers.json` | `~/data/icecore/forward/bin/py fig_mip.py` (imports `icefwd` read-only for the Kirkland f(0)) |
| `build_slide.py` | `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_mip_<version>.pptx` | `/Users/cophus/miniconda3/bin/python3 build_slide.py v03` (v03, rebuilt for v07: two top lines, one chart of water and ice only, one bulleted take-home line; protein ratios, density and cost moved to the notes because the potential session's bonding slide covers protein) |

The slide is built from a copy of `20261215_CZI_cryoET_DigitalTwin_v02.pptx` (slide 3, title only), so theme and layout match. Line widths are checked with `Talks/2026_ACOM_Covalent/check_text.py`.
