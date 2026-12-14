# Scene slide

One slide for the Biohub talk (15 Dec 2026), the second of the talk: "Benchmark: Atomic Model of a Cell Lamella". The piece is `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_scene_v01.pptx`, built from a copy of `20261215_CZI_cryoET_DigitalTwin_v02.pptx` so the theme and layout match.

```bash
cp ~/repos/icecore/scene/figs/cell1000_slide.png ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/scene/
/Users/cophus/miniconda3/bin/python3 build_slides.py v01
```

The figure is made by `scene/slide_figure.py cell1000` (solutes only, about 1 min). The slide has the figure, two bullets and speaker notes; the components are named in the figure legend, so they are not repeated in the bullets. `check_text.py` (Talks/2026_ACOM_Covalent) finds no line that would wrap.
