"""Native-shape helpers for the synthesis slides (same conventions as the other talk pieces)."""
from __future__ import annotations

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
CARDINAL = RGBColor(0x8C, 0x15, 0x15)
ARROW_RED = RGBColor(0xFF, 0x00, 0x00)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
WATER = RGBColor(0x9E, 0xC9, 0xF0)
PROTEIN = RGBColor(0xF6, 0xC8, 0xA8)

# adequate / marginal / fails / not run: tint fill, border and text colour
STATUS = {
    "adequate": (RGBColor(0xD6, 0xEE, 0xDC), RGBColor(0x2E, 0x8B, 0x57), RGBColor(0x1B, 0x5E, 0x38)),
    "marginal": (RGBColor(0xFC, 0xEB, 0xC6), RGBColor(0xD9, 0x96, 0x0B), RGBColor(0x8A, 0x5A, 0x00)),
    "fails": (RGBColor(0xF6, 0xD4, 0xCF), RGBColor(0xC2, 0x3B, 0x2C), RGBColor(0x96, 0x22, 0x18)),
    "not run": (RGBColor(0xEC, 0xEC, 0xEC), RGBColor(0xB5, 0xB5, 0xB5), RGBColor(0x6E, 0x6E, 0x6E)),
}


def emu(v):
    return Emu(int(round(v * 914400)))


def fill(shape, rgb, line=None, line_w=1.0, dash=False):
    if rgb is None:
        shape.fill.background()
    else:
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


def rect(slide, x, y, w, h, rgb, line=None, line_w=1.0, shape=MSO_SHAPE.RECTANGLE, name=None, dash=False):
    s = slide.shapes.add_shape(shape, emu(x), emu(y), emu(w), emu(h))
    if name:
        s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.12
    return fill(s, rgb, line, line_w, dash)


def oval(slide, x, y, w, h, rgb, line=None, line_w=1.0, name=None):
    return rect(slide, x, y, w, h, rgb, line, line_w, MSO_SHAPE.OVAL, name)


def poly(slide, pts, rgb, line=None, line_w=1.0, close=True, name=None):
    ff = slide.shapes.build_freeform(emu(pts[0][0]), emu(pts[0][1]), scale=1.0)
    ff.add_line_segments([(emu(x), emu(y)) for x, y in pts[1:]], close=close)
    s = ff.convert_to_shape()
    if name:
        s.name = name
    return fill(s, rgb, line, line_w)


def line(slide, x0, y0, x1, y1, rgb, w=1.0, arrow=False, name=None, dash=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x0), emu(y0), emu(x1), emu(y1))
    c.line.color.rgb = rgb
    c.line.width = Pt(w)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    if arrow:
        ln = c.line._get_or_add_ln()
        te = etree.SubElement(ln, qn("a:tailEnd"))
        te.set("type", "triangle")
    if name:
        c.name = name
    return c


def textbox(slide, x, y, w, h, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, name=None, margin=0.05):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.0)
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tb


def add_runs(p, runs, size, color=BLACK):
    """runs: str, or list of (text, style); style letters: b bold, i italic, s subscript, u superscript."""
    if isinstance(runs, str):
        runs = [(runs, "")]
    runs = [(r, "") if isinstance(r, str) else r for r in runs]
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
        if "u" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


def label(slide, x, y, w, h, lines, size=16, color=BLACK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
          name=None, spacing=None, inset=0.05):
    """lines: one runs item, or a list of them (one paragraph each, as list of lists)."""
    tb = textbox(slide, x, y, w, h, align, anchor, name, margin=inset)
    tf = tb.text_frame
    if not (isinstance(lines, list) and lines and isinstance(lines[0], list)):
        lines = [lines]
    for i, runs in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if spacing:
            pPr = p._p.get_or_add_pPr()
            ln = etree.SubElement(pPr, qn("a:lnSpc"))
            etree.SubElement(ln, qn("a:spcPct")).set("val", str(int(spacing * 100000)))
        sz, col = size, color
        if isinstance(runs, tuple) and len(runs) == 3 and isinstance(runs[0], list):
            runs, sz, col = runs
        add_runs(p, runs, sz, col)
    return tb


def bullet_para(p, runs, size):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", "342900")
    pPr.set("indent", "-342900")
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


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text
