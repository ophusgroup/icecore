"""Build the mean inner potential slide from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slide.py v01

Keeps slide 3 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (title only), retitles it, adds the figure from
fig_mip.py, bullets and speaker notes. Never edits the source deck.
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_mip_<version>.pptx
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "mip"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_mip_{VERSION}.pptx"
TITLE = "Sample: Mean Inner Potential of Ice"

BLACK = RGBColor(0, 0, 0)

BULLETS = [
    "Liquid water measures 8% below isolated atoms; we recommend 4.2 ± 0.2 V for vitreous ice",
    "No protein value has been measured; we assume 0.92 ± 0.04 of isolated atoms, ±9% in contrast",
    "No vitreous ice value since 1998: measure ice and protein by cryo holography at known thickness",
]

NOTES = [
    "Ice values scaled to 0.94 g/cm³ (proportional to density). Liquid water 4.48 ± 0.19 V, 25 °C, off-axis holography in nanochannels of known depth; isolated atoms 4.87 V "
    "(Yesibolati et al., PRL 124, 065502, 2020)",
    "Vitreous ice 3.5 ± 1.2 V, relative to embedded polystyrene spheres (Harscher and Lichte, Proc. ICEM-14, vol. 1, "
    "p. 553, 1998)",
    "DFT 4.32 ± 0.20 V at 1 g/cm³ with core and surface terms (Remsing et al., JPCL 5, 2767, 2014); older DFT "
    "lacks the core term or used low density (Kathmann et al., JPCB 115, 4369, 2011; Leung, JPCL 1, 496, 2010; "
    "Sellner and Kathmann, JCP 141, 18C534, 2014; Pham et al., PRB 89, 060202, 2014)",
    "Organic solids: carbamazepine DFT amplitudes 0.92 of isolated atoms (Gruza et al., Acta Cryst. A76, 92, 2020); "
    "polystyrene 6.48 ± 0.24 V at 5.3 K against 7.1 to 7.3 V isolated atoms (Lu et al., Ultramicroscopy 285, "
    "114409, 2026); no protein measurement exists, so 0.92 ± 0.04 is an assumption",
    "Protein 7.94 V isolated atoms (1.35 g/cm³); correcting ice alone makes contrast 11% high",
    "Model: f(q) × [1 − 0.079 exp(−(q / 0.42 Å⁻¹)²)] on water and organic atoms, ions unchanged; high q unchanged",
    "Benchmark cell, 25 to 100 nm: 20 Å signal power 0.85 of isolated atoms (water only 1.05, the cell is not all "
    "protein); image change 0.5% of one tilt's shot noise, but systematic, so it matters past about 20 averaged "
    "particles",
    "Measurement at 300 kV: 100 nm of ice gives 2.75 rad (4.22 V) or 3.00 rad (4.59 V); needs thickness to ±2 nm, "
    "vacuum reference, low dose, no charging",
]

def emu(v):
    return Emu(int(round(v * 914400)))


def textbox(slide, x, y, w, h, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tb


def add_runs(p, runs, size, color=BLACK):
    """runs: str, or list of (text, style); style has i (italic), b (bold), s (subscript)."""
    if isinstance(runs, str):
        runs = [(runs, "")]
    for text, st in runs:
        r = p.add_run()
        r.text = text
        f = r.font
        f.name = "Arial"
        f.size = Pt(size)
        f.color.rgb = color
        f.italic = "i" in st
        f.bold = "b" in st
        if "s" in st:
            r._r.get_or_add_rPr().set("baseline", "-25000")


def bullets(slide, items, size=20, x=0.35, y=5.42, w=12.6):
    """Square Wingdings bullets, 150% line spacing, one line each."""
    tb = textbox(slide, x, y, w, 0.47 * len(items) + 0.1)
    tf = tb.text_frame
    for i, runs in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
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
        add_runs(p, runs, size)
    return tb


def picture(slide, name, x, y, h=None, w=None):
    kw = {"height": emu(h)} if h is not None else {"width": emu(w)}
    return slide.shapes.add_picture(str(FIGS / name), emu(x), emu(y), **kw)


def notes(slide, lines):
    slide.notes_slide.notes_text_frame.text = "\n".join("- " + s for s in lines)


def slide_mip(s, num):
    pic = picture(s, "fig_mip.png", x=0, y=1.08, w=12.95)
    pic.left = emu((13.333 - pic.width / 914400) / 2)
    bullets(s, BULLETS, y=5.38)
    notes(s, NOTES)


def main():
    num = json.loads((FIGS / "mip_numbers.json").read_text())
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i != 3:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s = prs.slides[0]
    s.shapes.title.text = TITLE
    slide_mip(s, num)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
