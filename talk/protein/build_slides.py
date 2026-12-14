"""Build the protein slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 6 ("Sample: Protein Representation") and 14 ("Learned Surrogates: Coarse Graining Proteins")
of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only), adds the figures from fig_representation.py and
fig_stamp.py, a native table, a native-shape sketch, bullets and speaker notes. Never edits the source deck.
Numbers come from numbers.json (written by slide_numbers.py from the saved runs).
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_protein_<version>.pptx
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "protein"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_protein_{VERSION}.pptx"
N = json.loads((Path.home() / "data/icecore/talk/protein/numbers.json").read_text())

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
DARKBLUE = RGBColor(0x0F, 0x4A, 0x96)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
RULE = RGBColor(0xB0, 0xB0, 0xB0)
BODY = RGBColor(0xEE, 0xF1, 0xF4)
BODY_LINE = RGBColor(0x9A, 0xA5, 0xB1)
SLICE = RGBColor(0x9A, 0xA5, 0xB1)

FIG_Y, FIG_H = 1.1, 4.45
TEXT_Y = 5.72


# ---------------------------------------------------------------- helpers (as talk/sample_potential)
def emu(v):
    return Emu(int(round(v * 914400)))


def fill(shape, rgb, line=None, line_w=1.0, dash=False):
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
        if dash:
            shape.line.dash_style = MSO_LINE.DASH
    shape.shadow.inherit = False
    return shape


def no_fill(shape, line, line_w=1.25, dash=False):
    shape.fill.background()
    shape.line.color.rgb = line
    shape.line.width = Pt(line_w)
    if dash:
        shape.line.dash_style = MSO_LINE.DASH
    shape.shadow.inherit = False
    return shape


def rect(slide, x0, y0, x1, y1, shape=MSO_SHAPE.RECTANGLE):
    return slide.shapes.add_shape(shape, emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0))


def line(slide, x0, y0, x1, y1, rgb, w=1.0, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x0), emu(y0), emu(x1), emu(y1))
    c.line.color.rgb = rgb
    c.line.width = Pt(w)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    return c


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
    """runs: str, or list of (text, style); style letters: i italic, b bold, s subscript, p superscript."""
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
        if "p" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


def label(slide, x, y, w, h, runs, size=16, color=BLACK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = textbox(slide, x, y, w, h, align, anchor)
    add_runs(tb.text_frame.paragraphs[0], runs, size, color)
    return tb


def bullets(slide, items, size=20, x=0.35, y=TEXT_Y, w=12.6):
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


def picture(slide, name, y=FIG_Y, h=FIG_H, right=13.05):
    pic = slide.shapes.add_picture(str(FIGS / name), emu(0), emu(y), height=emu(h))
    pic.left = Emu(int(right * 914400) - pic.width)
    return pic


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def arrow_down(slide, cx, y0, y1, rgb=GREY, w=0.26):
    a = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, emu(cx - w / 2), emu(y0), emu(w), emu(y1 - y0))
    return fill(a, rgb)


def about(x):
    """Two significant figures with separators, as slide_numbers.about."""
    e = int(math.floor(math.log10(abs(x))))
    return f"{round(x, 1 - e):,.0f}"


def fmt(n):
    return f"{n:,.0f}"


# ---------------------------------------------------------------- slide 1
def slide_representation(s):
    r = N["rep"]
    cols = [(0.35, 1.55, PP_ALIGN.LEFT), (1.85, 1.6, PP_ALIGN.RIGHT), (3.5, 1.1, PP_ALIGN.RIGHT),
            (4.75, 1.85, PP_ALIGN.LEFT)]
    head = ["", "Per 20S", "Build time", "Input"]
    rows = [
        ["Residue beads", f"{fmt(r['beads'])} beads", f"{r['build_beads']:.1f}×", "residue positions"],
        ["Map at 20 Å", f"{fmt(r['vox20'])} voxels", "not timed", "EM map"],
        ["Map at 4 Å", f"{fmt(r['vox4'])} voxels", "not timed", "EM map"],
        ["United atom", f"{fmt(r['ua'])} atoms", f"{r['build_ua_field']:.1f}×", "atomic model"],
        ["All atoms + H", f"{fmt(r['all'])} atoms", "1", "model + H"],
    ]
    y0, dy = 1.35, 0.56
    for (x, w, al), h in zip(cols, head):
        label(s, x, y0, w, 0.36, h, 15, INK2, al)
    line(s, 0.4, y0 + 0.42, 6.55, y0 + 0.42, RULE, 1.0)
    for i, row in enumerate(rows):
        y = y0 + 0.55 + i * dy
        for (x, w, al), txt in zip(cols, row):
            label(s, x, y, w, 0.36, txt, 15, BLACK, al)
    yb = y0 + 0.55 + len(rows) * dy
    line(s, 0.4, yb - 0.08, 6.55, yb - 0.08, RULE, 1.0)
    label(s, 0.35, yb, 5.6, 0.3, "Build time, united atoms: whole lamella (hydrogen study)", 12, INK2)
    label(s, 0.35, yb + 0.26, 5.6, 0.3, "Build time, beads: 20S alone, 256 Å box, one CPU", 12, INK2)
    label(s, 0.35, yb + 0.52, 5.6, 0.3, "Map voxels: bounding box at half the resolution (estimate)", 12, INK2)
    picture(s, "fig_representation.png")
    bullets(s, [
        "Near 20 Å, beads or a 20 Å map stay below the noise of one tilt in a 100 nm lamella",
        [("Near 4 Å the 20S needs every atom: N", ""), ("max", "s"),
         (f" is about {about(r['nmax4_beads'])} for beads, {about(r['nmax4_ua'])} for united atoms", "")],
    ])
    notes(s, N["notes_rep"])


# ---------------------------------------------------------------- slide 2
def molecule_column(s, cx, title, stamps, n_slices=0):
    """One column of the sketch: beam arrow, molecule outline, slices or stamps. Beam is vertical."""
    w, top, bot = 1.25, 2.05, 4.55
    arrow_down(s, cx, 1.35, 1.9)
    body = rect(s, cx - w / 2, top, cx + w / 2, bot, MSO_SHAPE.ROUNDED_RECTANGLE)
    body.adjustments[0] = 0.32
    if stamps == 0:
        fill(body, BODY, BODY_LINE, 1.25)
        for k in range(n_slices + 1):
            y = top - 0.12 + k * (bot - top + 0.24) / n_slices
            line(s, cx - w / 2 - 0.22, y, cx + w / 2 + 0.22, y, SLICE, 1.0, dash=True)
    else:
        no_fill(body, BODY_LINE, 1.25, dash=True)
        h = (bot - top) / stamps
        for k in range(stamps):
            yc = top + (k + 0.5) * h
            bar = rect(s, cx - w / 2 - 0.12, yc - 0.06, cx + w / 2 + 0.12, yc + 0.06)
            fill(bar, DARKBLUE)
            if k > 0:
                line(s, cx - w / 2 - 0.2, top + k * h, cx + w / 2 + 0.2, top + k * h, SLICE, 1.0, dash=True)
    label(s, cx - 0.95, 4.7, 1.9, 0.4, title, 17, BLACK, PP_ALIGN.CENTER)


def slide_stamp(s):
    st = N["stamp"]
    molecule_column(s, 1.15, "Multislice", 0, n_slices=12)
    molecule_column(s, 3.1, "1 stamp", 1)
    molecule_column(s, 5.05, "2 stamps", 2)
    label(s, 0.05, 5.08, 2.2, 0.35, f"20S: {st['slices_20S']} slices", 14, INK2, PP_ALIGN.CENTER)
    label(s, 2.15, 5.08, 1.9, 0.35, "one transmission", 14, INK2, PP_ALIGN.CENTER)
    label(s, 4.1, 5.08, 1.9, 0.35, "each at its depth", 14, INK2, PP_ALIGN.CENTER)
    picture(s, "fig_stamp.png")
    bullets(s, [
        f"Near 20 Å one stamp per molecule is enough; near 4 Å the 20S needs {st['K_20S']} stamps, a ribosome "
        f"{st['K_ribo']}",
        "Not covered: one stamp per beam direction, flexible molecules, and the hydration shell",
    ])
    notes(s, N["notes_stamp"])


def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    keep = {6, 14}
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in keep:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s1, s2 = prs.slides[0], prs.slides[1]
    assert s1.shapes.title.text == "Sample: Protein Representation", s1.shapes.title.text
    assert s2.shapes.title.text.startswith("Learned Surrogates: Coarse Graining"), s2.shapes.title.text
    slide_representation(s1)
    slide_stamp(s2)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
