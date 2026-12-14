"""Build the scene slide from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slide 2 ("Benchmark: Atomic Model of a Cell Lamella") of 20261215_CZI_cryoET_DigitalTwin_v02.pptx
(title only), renames it as an example benchmark and adds the overview figure from scene/slide_figure.py,
a line of facts above it, one take-home line below it, and short speaker notes.
Never edits the source deck.  Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_scene_vNN.pptx
The figure is read from Talks/2026_CZI_cryoET/scene/cell1000_slide.png (a copy of scene/figs/cell1000_slide.png).
"""
import os
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt

TALK = Path(os.environ.get("TALK_DIR", Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"))
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIG = TALK / "scene" / "cell1000_slide.png"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_scene_{VERSION}.pptx"
TITLE_SRC = "Benchmark: Atomic Model of a Cell Lamella"
TITLE = "Example Benchmark: Atomic Cell Lamella"    # an example, not a proposal; the longer title wraps at Georgia 44
BLACK = RGBColor(0, 0, 0)

TOP_Y = 1.0                        # one line of facts under the title
FIG_Y, FIG_H = 1.5, 4.8            # the figure is 2:1; the logo of the layout starts at y = 6.97 in
TAKE_Y = 6.36                      # one take-home line at the bottom (FEEDBACK.md rule 11)

# The components are named in the figure legend, so the text gives only sizes and densities.
TOP = "100 × 100 nm field, 800 nm thick, PDB atoms with hydrogens, protein 250 mg/mL, water 0.94 g/cm³"   # cytoplasm; nucleus in notes
# Compute cost, clean: forward runs/cell1000m_rowc/cost.json, seed 1, Linux workstation, 32 CPU threads, nothing else
# on its L40S GPU. Wall 795 s, of which 188 s binning and GPU stages, so 608 s (10 min) making the 7.9e8 atoms of the
# full 800 nm (solutes streamed, water generated in the run).  v07: HPC times only, no laptop numbers on the slide or
# in the notes (Colin); the scene layout time on the workstation is an estimate.
TAKE = "Atomic model of an 800 nm lamella with water: 800 M atoms, made in 10 min on 32 CPU threads"

NOTES = "\n".join([                  # FEEDBACK.md rules 1 and 16: fragments, no empty lines
    "Example only, not a proposed standard sample",
    "PDB: ribosome 6QZP, proteasomes 5GJR / 5LE5, tubulin 3JAR, actin 8A2T, nucleosomes 1KX5 / 1ZBB; POPC membranes; nucleus 100 mg/mL protein + 120 mg/mL chromatin",
    "Water from a seed in 13 nm chunks, never tiled (tiling gives lattice spots in thick samples)",
    "Making the 800 nm atoms with water: 10 min on a workstation, 32 CPU threads (scene layout about 20 s, estimate)",
    "Procedural layout, not from a tomogram; no FIB damage layer, beam damage or charging",
])


def emu(v):
    return Emu(int(round(v * 914400)))


def text_line(slide, text, y, size=20, x=0.35, w=12.6, bullet=False):
    """One line of plain text: centred, or with Colin's square Wingdings bullet at 150% spacing, left aligned."""
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(0.45))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    p = tf.paragraphs[0]
    if bullet:                     # the take-home line: square bullet, not bold, not centred
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "228600")
        pPr.set("indent", "-228600")
        ln = etree.SubElement(pPr, qn("a:lnSpc"))
        etree.SubElement(ln, qn("a:spcPct")).set("val", "150000")
        sb = etree.SubElement(pPr, qn("a:spcBef"))
        etree.SubElement(sb, qn("a:spcPts")).set("val", "0")
        bf = etree.SubElement(pPr, qn("a:buFont"))
        for k, v in (("typeface", "Wingdings"), ("panose", "05000000000000000000"), ("pitchFamily", "2"), ("charset", "2")):
            bf.set(k, v)
        etree.SubElement(pPr, qn("a:buChar")).set("char", "§")
        p.alignment = PP_ALIGN.LEFT
    else:
        p.alignment = PP_ALIGN.CENTER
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
    assert s.shapes.title.text == TITLE_SRC, s.shapes.title.text
    tf = s.shapes.title.text_frame
    tf.paragraphs[0].runs[0].text = TITLE
    for r in tf.paragraphs[0].runs[1:]:
        r.text = ""
    pic = s.shapes.add_picture(str(FIG), emu(0), emu(FIG_Y), height=emu(FIG_H))
    pic.left = int((prs.slide_width - pic.width) / 2)
    text_line(s, TOP, TOP_Y)
    text_line(s, TAKE, TAKE_Y, bullet=True)
    s.notes_slide.notes_text_frame.text = NOTES
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
