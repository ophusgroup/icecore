"""Native-shape drawing helpers for the motion slides (same conventions as the other talk pieces)."""
from __future__ import annotations

import math

from lxml import etree
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
GREEN = RGBColor(0x00, 0xA8, 0x84)
PURPLE = RGBColor(0x6A, 0x4C, 0xE2)
RED = RGBColor(0xA5, 0x1C, 0x1C)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
DARK = RGBColor(0x3A, 0x3A, 0x3A)
SLAB = RGBColor(0xEE, 0xF1, 0xF4)
SLAB_LINE = RGBColor(0x9A, 0xA5, 0xB1)
RULE = RGBColor(0xC8, 0xC8, 0xC8)
PROTEIN = RGBColor(0xF6, 0xC8, 0xA8)


def emu(v):
    return Emu(int(round(v * 914400)))


def set_alpha(shape, alpha):
    clr = shape.fill._xPr.find(qn("a:solidFill"))[0]
    a = etree.SubElement(clr, qn("a:alpha"))
    a.set("val", str(int(alpha * 100000)))


def fill(shape, rgb, alpha=None, line=None, line_w=1.0, dash=False):
    if rgb is None:
        shape.fill.background()
    else:
        shape.fill.solid()
        shape.fill.fore_color.rgb = rgb
        if alpha is not None:
            set_alpha(shape, alpha)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
        if dash:
            shape.line.dash_style = MSO_LINE.DASH
    shape.shadow.inherit = False
    return shape


def poly(slide, pts, rgb, alpha=None, line=None, line_w=1.0, dash=False, close=True):
    ff = slide.shapes.build_freeform(emu(pts[0][0]), emu(pts[0][1]), scale=1.0)
    ff.add_line_segments([(emu(x), emu(y)) for x, y in pts[1:]], close=close)
    return fill(ff.convert_to_shape(), rgb, alpha, line, line_w, dash)


def rect(slide, x0, y0, x1, y1, rgb, alpha=None, line=None, shape=MSO_SHAPE.RECTANGLE, **kw):
    s = slide.shapes.add_shape(shape, emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0))
    return fill(s, rgb, alpha, line, **kw)


def line(slide, x0, y0, x1, y1, rgb, w=1.0, dash=False, arrow=False):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x0), emu(y0), emu(x1), emu(y1))
    c.line.color.rgb = rgb
    c.line.width = Pt(w)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    if arrow:
        ln = c.line._get_or_add_ln()
        te = etree.SubElement(ln, qn("a:tailEnd"))
        te.set("type", "triangle")
        te.set("w", "med")
        te.set("len", "med")
    return c


def arrow(slide, x0, y0, x1, y1, rgb, w=2.0):
    return line(slide, x0, y0, x1, y1, rgb, w, arrow=True)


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
    """runs: str, or list of (text, style) with style a string of i (italic), b (bold), s (subscript), u (superscript),
    m (equation font, Cambria Math)."""
    if isinstance(runs, str):
        runs = [(runs, "")]
    for text, st in runs:
        r = p.add_run()
        r.text = text
        f = r.font
        f.name = "Cambria Math" if "m" in st else "Arial"
        f.size = Pt(size)
        f.color.rgb = color
        f.italic = "i" in st
        f.bold = "b" in st
        if "s" in st:
            r._r.get_or_add_rPr().set("baseline", "-25000")
        if "u" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


def label(slide, x, y, w, h, runs, size=16, color=BLACK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = textbox(slide, x, y, w, h, align, anchor)
    add_runs(tb.text_frame.paragraphs[0], runs, size, color)
    return tb


def bullets(slide, items, size=20, x=0.35, y=5.72, w=12.6):
    tb = textbox(slide, x, y, w, 0.56 + 0.47 * (len(items) - 1))      # one line: 0.56 in (CONVENTIONS.md)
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


def lines(slide, items, y, size=20, x=0.35, w=12.6, align=PP_ALIGN.CENTER, gap_pt=6):
    """Plain centred lines without bullets: the facts under the title, or the take-home line at the bottom."""
    tb = textbox(slide, x, y, w, 0.42 * len(items) + 0.05)
    tf = tb.text_frame
    for i, runs in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if i:
            sb = etree.SubElement(p._p.get_or_add_pPr(), qn("a:spcBef"))
            etree.SubElement(sb, qn("a:spcPts")).set("val", str(gap_pt * 100))
        add_runs(p, runs, size)
    return tb


def picture(slide, path, x=None, y=1.1, h=4.45, right=13.05):
    pic = slide.shapes.add_picture(str(path), emu(0), emu(y), height=emu(h))
    pic.left = emu(x) if x is not None else Emu(int(right * 914400) - pic.width)
    return pic


def notes(slide, text):
    """Speaker notes: a string, or a list of short fragments, one bullet each."""
    if not isinstance(text, str):
        text = "\n".join("• " + t for t in text)
    slide.notes_slide.notes_text_frame.text = text


def rotate(pts, cx, cy, deg):
    t = math.radians(deg)
    c, s = math.cos(t), math.sin(t)
    return [(cx + (x - cx) * c - (y - cy) * s, cy + (x - cx) * s + (y - cy) * c) for x, y in pts]


def blob(cx, cy, r, n=40, wobble=((3, 0.10, 0.3), (5, 0.06, 1.1), (2, 0.08, 2.0))):
    """Closed smooth irregular outline (a protein in a sketch), as a list of points."""
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        rr = r * (1 + sum(a * math.cos(m * t + p) for m, a, p in wobble))
        pts.append((cx + rr * math.cos(t), cy + 0.8 * rr * math.sin(t)))
    return pts


def grid_table(slide, x, y, col_w, rows, row_h=0.42, size=14, header_rule=True):
    """Table drawn as text boxes and rules. rows: list of lists of runs; first row is the header (bold)."""
    W = sum(col_w)
    for i, row in enumerate(rows):
        yy = y + i * row_h
        xx = x
        for j, runs in enumerate(row):
            if isinstance(runs, str):
                runs = [(runs, "b" if i == 0 else "")]
            elif i == 0:
                runs = [(t, st + "b") for t, st in runs]
            label(slide, xx, yy, col_w[j], row_h, runs, size, BLACK if i else DARK, anchor=MSO_ANCHOR.MIDDLE)
            xx += col_w[j]
        if i == 0 and header_rule:
            line(slide, x, yy + row_h, x + W, yy + row_h, DARK, 1.25)
        elif i < len(rows) - 1:
            line(slide, x, yy + row_h, x + W, yy + row_h, RULE, 0.75)
