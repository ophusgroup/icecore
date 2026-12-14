"""Build the hero slides (thickness sweep, target zoom, movie still) from a copy of the main deck.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01] [--alone]   (--alone: zoom has the target-only row)

Keeps slide 2 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx ("Benchmark: Atomic Model of a Cell Lamella") only for
its layout, retitles it, and adds two more slides with the same layout. Never edits the source deck.
Figures from fig_sweep.py, fig_zoom.py and make_movie.py in Talks/2026_CZI_cryoET/hero/.
The movie is NOT embedded (python-pptx movies have broken these decks before): the still sits where the movie
goes, and its shape is named "Movie still: replace with hero/hero_sweep.mp4".
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_hero_vNN.pptx
"""
from __future__ import annotations

import sys
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "hero"
VERSION = next((a for a in sys.argv[1:] if not a.startswith("--")), "v01")
OUT = TALK / f"20261215_CZI_cryoET_hero_{VERSION}.pptx"
BLACK = RGBColor(0, 0, 0)
SLIDE_W, SLIDE_H = 13.333, 7.5
TOP = 1.1                                    # below the title box (0 to 1.0 in)
LINE = 0.47                                  # one 20 pt bullet line at 150% spacing
BOTTOM = 6.92                                # the Stanford logo of the layout starts at 6.97 in


def emu(v):
    return Emu(int(round(v * 914400)))


def bullets(slide, items, y, size=20, x=0.35, w=12.6):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(LINE * len(items) + 0.1))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, text in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "228600")
        pPr.set("indent", "-228600")
        ln = etree.SubElement(pPr, qn("a:lnSpc"))
        etree.SubElement(ln, qn("a:spcPct")).set("val", "150000")
        sb = etree.SubElement(pPr, qn("a:spcBef"))
        etree.SubElement(sb, qn("a:spcPts")).set("val", "0")
        bf = etree.SubElement(pPr, qn("a:buFont"))
        bf.set("typeface", "Wingdings")
        bf.set("panose", "05000000000000000000")
        bf.set("pitchFamily", "2")
        bf.set("charset", "2")
        etree.SubElement(pPr, qn("a:buChar")).set("char", "§")
        r = p.add_run()
        r.text = text
        r.font.name = "Arial"
        r.font.size = Pt(size)
        r.font.color.rgb = BLACK
    tb.name = "Bullets"
    return tb


def figure(slide, name, n_bullets, max_w=12.6, gap=0.12, shape_name=None):
    """Largest placement of a figure between the title and the bullets, centred; returns its bottom."""
    w_px, h_px = Image.open(FIGS / name).size
    avail_h = BOTTOM - TOP - n_bullets * LINE - (gap if n_bullets else 0)
    w = min(max_w, avail_h * w_px / h_px)
    h = w * h_px / w_px
    pic = slide.shapes.add_picture(str(FIGS / name), emu((SLIDE_W - w) / 2), emu(TOP), emu(w), emu(h))
    if shape_name:
        pic.name = shape_name
    return TOP + h


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def slide_sweep(s):
    b = [
        "Inelastic multislice with atomic water, 300 kV, 3 µm underfocus at the lamella mid-plane",
        "The vesicle on the mid-plane fades out by 200 nm, even without noise",
    ]
    y = figure(s, "fig_sweep.png", len(b), shape_name="Sweep figure")
    bullets(s, b, y + 0.12)
    notes(s, (
        "Here is what the benchmark images look like. We take one 100 nm field of the atomic model and image it "
        "through nested lamellae from 25 to 800 nm, which all share the same mid-plane. The forward model is our "
        "reference, inelastic multislice: multislice with atomic water at 300 kV, 0.244 Å pixels and 2.5 Å "
        "slices, plus the zero-loss attenuation of a perfect energy filter, a 10 mrad objective aperture, and 3 µm underfocus. We measure "
        "the defocus from the mid-plane of each lamella, so the mid-plane is at the same focus in every panel. "
        "The top row has no noise, and the bottom row is one tilt at 3 e/Å², which is what the microscope records "
        "in one image. A whole tilt series is typically 100 to 150 e/Å², often about 120, but we judge the errors "
        "of the forward models against the counting noise of one tilt, so that is the dose we show. We draw the Poisson "
        "noise from the noise-free image on 2 Å pixels and filter every panel to 20 Å. Each row uses one grey "
        "scale.\n\n"
        "The vesicle on the mid-plane is sharp at 25 nm, faint at 100 nm, and gone by 200 nm, even without noise. "
        "The nuclear envelope runs through the whole depth, so it gets stronger as the lamella gets thicker. The "
        "zero-loss beam inside the aperture falls from 91% of the incident electrons at 25 nm to 49% at 200 nm and "
        "6% at 800 nm, so the single tilt at 800 nm is mostly counting noise. Past about 200 nm the material above "
        "and below the mid-plane hides the vesicle, and more dose would not bring it back. "
        "These are simulations only, and we have not compared them with experimental images yet."))


def slide_zoom(s, alone=False):
    b = [
        "Dashed line: outline of the target alone, projected from the atomic model",
        "Neither target stands out from its neighbors in one projection, even at 25 nm",
        "Cytoplasm with 250 mg/mL of macromolecules; images without noise, filtered to 20 Å",
    ]
    if alone:
        b[1] = "In the cell neither target stands out, even at 25 nm; alone in ice the proteasome does"
    y = figure(s, "fig_zoom.png", len(b), shape_name="Zoom figure")
    bullets(s, b, y + 0.12)
    notes(s, (
        "Next we zoom in on the reference targets at the mid-plane, the 80S ribosome (PDB 6QZP) and the 20S "
        "proteasome (PDB 5LE5), in the same noise-free images at 3 µm underfocus, measured from the mid-plane "
        "where both targets sit. The left column is the projected atomic model of "
        "each target alone, and the dashed line marks its outline in every panel. In this cytoplasm, with 250 "
        "mg/mL of macromolecules, neither target stands out from its neighbors in a single projection, even at "
        "25 nm. At 3 µm underfocus the contrast transfer is below 0.2 for features larger than about 100 Å, so "
        "the outline of a 25 nm particle barely shows, and the neighbors give contrast of the same size at 20 to "
        "50 Å. A 5 µm underfocus looked the same.\n\n"
        "This is why the benchmark scores every forward model by its error power in resolution bands against the "
        "counting noise of one tilt, and not by how the images look. The ribosome spans 30 nm along the beam, so the 25 nm lamella "
        "cuts about 2.5 nm from each side of it."))


def slide_movie(s):
    figure(s, "hero_sweep_still.png", 0, max_w=12.6, shape_name="Movie still: replace with hero/hero_sweep.mp4")
    notes(s, (
        "This is the same sweep as a movie, from 25 to 800 nm. On the left is the lamella in side view, to scale, "
        "with the beam coming from the top; the field is 100 nm wide. Each step is one of the simulated "
        "thicknesses, with no noise on the left and one tilt at 3 e/Å² on the right. Both are at 3 µm "
        "underfocus, measured from the mid-plane, so the focus stays on the same plane as the lamella grows. "
        "The vesicle on the mid-plane "
        "fades out by 200 nm, while the nuclear envelope, which runs through the whole depth, gets stronger."))


def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i != 2:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s1 = prs.slides[0]
    s1.shapes.title.text = "Benchmark: Images of Thicker Lamellae"
    new = []
    for title in ("Benchmark: Targets at the Mid-Plane", "Benchmark: Thickness Sweep Movie"):
        s = prs.slides.add_slide(s1.slide_layout)
        for ph in list(s.placeholders):
            if ph.placeholder_format.type != 1:     # keep the title only
                ph._element.getparent().remove(ph._element)
        s.shapes.title.text = title
        new.append(s)
    slide_sweep(s1)
    slide_zoom(new[0], alone="--alone" in sys.argv)
    slide_movie(new[1])
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
