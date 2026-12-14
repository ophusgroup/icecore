# Scene slide

One slide for the Biohub talk (15 Dec 2026), slide 3 of the v03 deck: "Example Benchmark: Atomic Cell Lamella" (slide 2 of v02 renamed). The piece is `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_scene_v01.pptx`, built from a copy of `20261215_CZI_cryoET_DigitalTwin_v02.pptx` so the theme and layout match.

```bash
cp ~/repos/icecore/scene/figs/cell1000_slide.png ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/scene/
/Users/cophus/miniconda3/bin/python3 build_slides.py v01
```

The figure is made by `scene/slide_figure.py cell1000` (solutes only, about 1 min). The slide has the figure, a line of sizes and densities above it, one take-home line with the compute cost below it (square Wingdings bullet, left aligned, not bold), and short speaker notes. The 10 min on the take-home line is the clean time to make the 800 nm atoms with water, from the forward session's L40S pass (`runs/cell1000m_rowc/cost.json`, seed 1: 795 s wall less 188 s of binning and GPU stages, on 32 CPU threads); no laptop times appear on the slide or in the notes (v07: only HPC times), and the scene layout time in the notes (about 20 s) is an estimate. The rules followed are `talk/deck/FEEDBACK.md` rules 1, 11, 16, 17 and 20, and the v06 deck rules: the field is written 100 × 100 nm, and every time names its hardware and what it counts. The components are named in the figure legend, so the text does not repeat them. `check_text.py` (Talks/2026_ACOM_Covalent) finds no line that would wrap. It skips the title of slide 1, so `build_slides.py` keeps the title under 0.95 of its box by measurement (11.4 of 12.8 in at Georgia 44).
