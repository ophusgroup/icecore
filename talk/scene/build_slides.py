"""Build the scene slide from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slide 2 ("Benchmark: Atomic Model of a Cell Lamella") of 20261215_CZI_cryoET_DigitalTwin_v02.pptx
(title only) and adds the overview figure from scene/slide_figure.py, two bullets and speaker notes.
Never edits the source deck.  Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_scene_vNN.pptx
The figure is read from Talks/2026_CZI_cryoET/scene/cell1000_slide.png (a copy of scene/figs/cell1000_slide.png).
"""
import os
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path(os.environ.get("TALK_DIR", Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"))
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIG = TALK / "scene" / "cell1000_slide.png"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_scene_{VERSION}.pptx"
TITLE = "Benchmark: Atomic Model of a Cell Lamella"
BLACK = RGBColor(0, 0, 0)

FIG_Y, FIG_H = 1.0, 5.0            # the figure is 2:1; the logo of the layout starts at y = 6.97 in
TEXT_Y = 6.03

BULLETS = [                           # the components are named in the figure legend
    "100 × 100 × 800 nm, 8 × 10⁸ atoms, explicit water at 0.94 g/cm³, 250 mg/mL cytoplasm",
    "Nested lamellae from 25 to 800 nm thick share one mid-plane with the same targets",
]

NOTES = (
    "This is the sample we use for every comparison in this talk. It is an atomic model of a piece of a cell "
    "next to the nucleus. On the nuclear side there is chromatin, then the nuclear envelope with its two "
    "membranes, and on the cytoplasm side there are ribosomes, proteasomes, a microtubule, actin filaments, "
    "vesicles, and a crowd of soluble proteins at about 250 mg/mL. All of the macromolecules are PDB "
    "structures with hydrogens added.\n\n"
    "The block is 100 by 100 nm across and 800 nm along the beam, which goes from left to right in this "
    "figure. With the water it holds about 800 million atoms. The water is explicit H2O at 0.94 g/cm3. We do "
    "not tile a water box, because a tiled box adds a lattice that shows up as spots in thick samples. Each "
    "13 nm chunk of water is generated from a seed and relaxed, so neighbouring chunks join without a seam and "
    "any part of the sample can be regenerated on its own.\n\n"
    "We cut nested lamellae from 25 to 800 nm thick out of this one block, all centred on the same mid-plane. "
    "The mid-plane holds a vesicle, a ribosome, a proteasome, and a nucleosome, so every lamella contains the "
    "same targets and only the amount of material around them changes. The bottom row shows the block cut into "
    "slices along the beam.\n\n"
    "The arrangement of the components is procedural and does not come from a tomogram of a real cell. We also "
    "leave out the damage layers from FIB milling, beam damage, and charging here."
)


def emu(v):
    return Emu(int(round(v * 914400)))


def bullets(slide, items, size=20, x=0.35, y=TEXT_Y, w=12.6):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(0.42 * len(items) + 0.1))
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
    return tb


def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i != 2:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    s = prs.slides[0]
    assert s.shapes.title.text == TITLE, s.shapes.title.text
    pic = s.shapes.add_picture(str(FIG), emu(0), emu(FIG_Y), height=emu(FIG_H))
    pic.left = int((prs.slide_width - pic.width) / 2)
    bullets(s, BULLETS)
    s.notes_slide.notes_text_frame.text = NOTES
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
