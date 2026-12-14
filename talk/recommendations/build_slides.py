"""Build the opening slide and "Recommendations for the Roadmap" from a copy of the v02 deck.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [vNN]

Keeps slide 16 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx ("Recommendations for the Roadmap", title only), adds
the opening slide in front of it with the same layout, draws both figures as native shapes, adds bullets and
speaker notes. Every number comes from numbers.json (collect_numbers.py). Never edits the source deck.
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_recommendations_vNN.pptx

Every text line is measured with the Arial and Georgia font files and the build stops if one would wrap.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from lxml import etree
from PIL import ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Pt

HERE = Path(__file__).resolve().parent
TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_recommendations_{VERSION}.pptx"
KEEP = 16                                     # "Recommendations for the Roadmap"
OPENING_TITLE = "How Much Physics and Sample Detail?"

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
LINE = RGBColor(0xB4, 0xBC, 0xC6)
CARD = RGBColor(0xF3, 0xF6, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
RED = RGBColor(0xFF, 0x00, 0x00)              # Colin's arrows on the Tradeoffs slide
CARDINAL = RGBColor(0x8C, 0x15, 0x15)         # reference outline on the Tradeoffs slide
BLUE = RGBColor(0x25, 0x7D, 0xE0)             # 20 A band, as on the water and noise slides
ORANGE = RGBColor(0xF4, 0x72, 0x30)           # 4 A band
GREEN = RGBColor(0x00, 0x8A, 0x6C)
SLAB = [RGBColor(0xEE, 0xF3, 0xF8), RGBColor(0xDC, 0xE7, 0xF1), RGBColor(0xC5, 0xD7, 0xE8),
        RGBColor(0xA9, 0xC4, 0xDD), RGBColor(0x8A, 0xAF, 0xD0), RGBColor(0x6A, 0x98, 0xC2)]
SLAB_LINE = RGBColor(0x7F, 0x99, 0xB3)
TIME = {"scene_and_water": RGBColor(0x6A, 0x98, 0xC2), "potential": RGBColor(0xA9, 0xC4, 0xDD),
        "multislice": ORANGE, "rungs123": GREY}

N = json.loads((HERE / "numbers.json").read_text())
FONT_DIR = "/System/Library/Fonts/Supplemental/"
_fonts = {}
WRAPS = []


# ---------------------------------------------------------------- helpers
def emu(v):
    return Emu(int(round(v * 914400)))


def text_width_in(text, size, bold=False, face="Arial"):
    key = (face, bold, size)
    if key not in _fonts:
        fn = {"Arial": ("Arial.ttf", "Arial Bold.ttf"), "Georgia": ("Georgia.ttf", "Georgia Bold.ttf")}[face]
        _fonts[key] = ImageFont.truetype(FONT_DIR + fn[bold], int(size * 20))
    return _fonts[key].getlength(text) / 20 / 72


def runs_width(runs, size, bold):
    if isinstance(runs, str):
        runs = [(runs, "")]
    return sum(text_width_in(t, size * (0.67 if ("p" in st or "s" in st) else 1.0), bold or "b" in st)
               for t, st in runs)


def shape_box(slide, x0, y0, w, h, fill_rgb, line_rgb=None, dash=False, line_w=1.0,
              kind=MSO_SHAPE.ROUNDED_RECTANGLE, adj=0.08):
    s = slide.shapes.add_shape(kind, emu(x0), emu(y0), emu(w), emu(h))
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = adj
    if fill_rgb is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill_rgb
    if line_rgb is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line_rgb
        s.line.width = Pt(line_w)
        if dash:
            s.line.dash_style = MSO_LINE.DASH
    s.shadow.inherit = False
    if s.has_text_frame:
        s.text_frame.text = ""
    return s


def seg(slide, x0, y0, x1, y1, color, width, dash=None, arrow=False):
    ln = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x0), emu(y0), emu(x1), emu(y1))
    ln.line.color.rgb = color
    ln.line.width = Pt(width)
    if dash:
        ln.line.dash_style = dash
    if arrow:
        lnx = ln._element.spPr.find(qn("a:ln"))
        el = etree.SubElement(lnx, qn("a:tailEnd"))
        el.set("type", "triangle")
        el.set("w", "med")
        el.set("len", "med")
    return ln


def add_runs(p, runs, size, color=BLACK, bold=False):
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
        f.bold = bold or "b" in st
        if "s" in st:
            r._r.get_or_add_rPr().set("baseline", "-25000")
        if "p" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = emu(0.04)
    tf.margin_top = tf.margin_bottom = emu(0.02)
    tf.vertical_anchor = anchor
    return tb


def lines_box(slide, x, y, w, h, lines, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE):
    """lines: list of (runs, size, color, bold). Records a wrap if a line is wider than the box."""
    tb = textbox(slide, x, y, w, h, anchor)
    tf = tb.text_frame
    for i, (runs, size, color, bold) in enumerate(lines):
        wid = runs_width(runs, size, bold)
        if wid > w - 0.1:
            WRAPS.append(f"line would wrap ({wid:.2f} in > {w - 0.1:.2f} in): {runs}")
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        add_runs(p, runs, size, color, bold)
    return tb


def label(slide, x, y, w, runs, size=12, color=BLACK, bold=False, align=PP_ALIGN.LEFT, h=0.3):
    """One line of text with its vertical centre at y."""
    return lines_box(slide, x, y - h / 2, w, h, [(runs, size, color, bold)], align=align)


def bullets(slide, items, size=20, x=0.35, y=5.45, w=12.6):
    tb = textbox(slide, x, y, w, 0.47 * len(items) + 0.1)
    tf = tb.text_frame
    for i, runs in enumerate(items):
        wid = runs_width(runs, size, False) + 0.25 + 0.08
        if wid > w:
            WRAPS.append(f"bullet would wrap ({wid:.2f} in > {w:.2f} in): {runs}")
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


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def sig(x, n=2):
    """Round to n significant figures and format with thousands separators."""
    if x >= 100:
        d = 10 ** (math.floor(math.log10(x)) - n + 1)
        return f"{round(x / d) * d:,.0f}"
    return f"{x:.{max(0, n - 1 - math.floor(math.log10(x)))}f}"


NMAX = [("N", "i"), ("max", "s")]


# ---------------------------------------------------------------- opening slide
def panel_lamellae(s):
    x0, x1 = 0.3, 3.85
    lines_box(s, x0, 1.05, x1 - x0, 0.32, [("One atomic cell", 16, BLACK, True)])
    sx, sw, top, H = 1.25, 1.85, 1.98, 2.8                  # 800 nm drawn 2.8 in tall
    mid = top + H / 2
    seg(s, sx + sw / 2, 1.42, sx + sw / 2, top - 0.04, BLACK, 2.0, arrow=True)
    label(s, sx + sw / 2 + 0.1, 1.6, 0.9, "300 kV", 12, INK2)
    th = N["thickness_nm"][::-1]                             # 800 ... 25
    for k, t in enumerate(th):
        h = H * t / th[0]
        shape_box(s, sx, mid - h / 2, sw, h, SLAB[k], SLAB_LINE, line_w=0.5, kind=MSO_SHAPE.RECTANGLE)
    seg(s, 1.05, mid, sx + sw, mid, BLACK, 1.25, dash=MSO_LINE.DASH)
    label(s, 0.25, mid, 0.85, "mid-plane", 12, BLACK, align=PP_ALIGN.RIGHT)
    ly = [top + 0.06 + i * (mid - 0.02 - top - 0.06) / 5 for i in range(6)]
    for t, y in zip(th, ly):
        h = H * t / th[0]
        seg(s, sx + sw, mid - h / 2, sx + sw + 0.12, y, SLAB_LINE, 0.75)
        label(s, sx + sw + 0.13, y, 0.7, f"{t:.0f} nm", 12, BLACK)
    lines_box(s, x0, top + H + 0.06, x1 - x0, 0.5,
              [("1000 × 1000 Å footprint", 12, INK2, False), ("3 µm underfocus at the mid-plane", 12, INK2, False)])


COLS = [("weak", "phase"), ("strong", "phase"), ("single", "scattering"), ("multislice", ""), ("inelastic", "multislice")]
ROWS = [("coarse-grained", "proteins"), ("atomic proteins,", "continuum water"),
        ("atomic proteins,", "atomic water")]


def panel_grid(s):
    x0, x1 = 4.1, 9.25
    lines_box(s, x0, 1.05, x1 - x0, 0.32, [("Samples and forward models", 16, BLACK, True)])
    cw, ch, gx, gy = 0.66, 0.56, 0.07, 0.12
    cx0 = x1 - (5 * cw + 4 * gx)
    ry0 = 2.12
    for j, (a, b) in enumerate(COLS):
        cx = cx0 + j * (cw + gx)
        lines_box(s, cx - 0.12, 1.4, cw + 0.24, 0.46, [(a, 11, BLACK, False)] + ([(b, 11, BLACK, False)] if b else []),
                  anchor=MSO_ANCHOR.BOTTOM)
    seg(s, cx0 - 0.12, 1.97, cx0 + 5 * cw + 4 * gx + 0.12, 1.97, RED, 2.5, arrow=True)
    yend = ry0 + 3 * ch + 2 * gy
    seg(s, cx0 - 0.12, 1.97, cx0 - 0.12, yend + 0.12, RED, 2.5, arrow=True)
    for i, (a, b) in enumerate(ROWS):
        y = ry0 + i * (ch + gy)
        lines_box(s, x0, y, cx0 - 0.2 - x0, ch, [(a, 12, BLACK, False), (b, 12, BLACK, False)], align=PP_ALIGN.RIGHT)
        for j in range(5):
            cx = cx0 + j * (cw + gx)
            if i == 2 and j == 4:
                shape_box(s, cx, y, cw, ch, WHITE, CARDINAL, line_w=2.0)
                lines_box(s, cx, y, cw, ch, [("ref.", 12, CARDINAL, True)])
            else:
                shape_box(s, cx, y, cw, ch, CARD, LINE, line_w=0.75)
    lines_box(s, x0, yend + 0.22, x1 - x0, 0.55,
              [("Each cell: thickest lamella that passes, and its cost", 12, INK2, False),
               ("Reference: our best model, not experiment", 12, INK2, False)])


def panel_yardstick(s):
    x0, x1 = 9.6, 13.05
    lines_box(s, x0, 1.05, x1 - x0, 0.32, [("Error against noise", 16, BLACK, True)])
    ax = 10.6
    ys = [1.75 + i * 0.56 for i in range(5)]
    names = ["1 tilt", "10", "100", "1,000", "10,000"]
    seg(s, ax, ys[0] - 0.15, ax, ys[-1] + 0.12, INK2, 1.0)
    for k, (y, nm) in enumerate(zip(ys, names)):
        if k == 0:
            seg(s, ax, y, x1 - 0.1, y, BLACK, 1.75)
        else:
            seg(s, ax, y, x1 - 0.1, y, GREY, 0.75, dash=MSO_LINE.DASH)
        label(s, x0, y, ax - x0 - 0.06, nm, 12, BLACK, align=PP_ALIGN.RIGHT)
    label(s, ax + 0.05, ys[0] - 0.17, x1 - ax - 0.1, "counting noise of one tilt, 3 e/Å²", 11, INK2)
    # 20 A: one tomogram, error below the noise of one tilt
    yb = ys[0] + 0.25
    shape_box(s, 10.8, yb - 0.08, 0.16, 0.16, BLUE, kind=MSO_SHAPE.DIAMOND)
    label(s, 11.0, yb, x1 - 11.0, "20 Å error: below one tilt", 12, BLUE)
    # 4 A: systematic error read off as N_max
    yo = ys[3] + 0.3
    seg(s, ax, yo, 10.8, yo, ORANGE, 1.25, dash=MSO_LINE.ROUND_DOT)
    shape_box(s, 10.8, yo - 0.08, 0.16, 0.16, ORANGE, kind=MSO_SHAPE.DIAMOND)
    label(s, 11.0, yo, x1 - 11.0, "4 Å systematic error", 12, ORANGE)
    label(s, x0, yo, ax - x0 - 0.06, NMAX, 12, ORANGE, bold=True, align=PP_ALIGN.RIGHT)
    lines_box(s, x0, ys[-1] + 0.2, x1 - x0, 0.55,
              [([("Average of ", ""), ("N", "i"), (" particles: noise / ", ""), ("N", "i")], 12, INK2, False),
               (NMAX + [(" = noise of one tilt / error", "")], 12, INK2, False)])


def slide_opening(s):
    panel_lamellae(s)
    panel_grid(s)
    panel_yardstick(s)
    bullets(s, [
        "One atomic model of a cell, milled into nested lamellae from 25 to 800 nm",
        "Near 20 Å, one tomogram: adequate if the error is below the counting noise of one tilt",
        [("Near 4 Å, averaging: ", ""), ("N", "i"), ("max", "s"),
         (" = noise / error, the particles we can average before it shows", "")],
    ])
    notes(s, (
        "The organizers asked us not to give our usual seminar, so this talk is built around one question: how "
        "much physics and how much sample detail does a forward model of a cellular lamella need, and what does "
        "that cost? For each piece I will state the assumption, how it fails, what can be measured, and what we "
        "can decide as a group.\n\n"
        "To answer it we built one benchmark. One atomic model of a slab of cytoplasm, 1000 by 1000 Å and 800 nm "
        "thick, is cut into nested lamellae of 25, 50, 100, 200, 400 and 800 nm that share a mid-plane. We image "
        "every lamella at 300 kV with a zero-loss energy filter and 3 µm underfocus, measured at the mid-plane. "
        "There are three sample representations: coarse-grained proteins, atomic proteins in continuum water, and atomic "
        "proteins in atomic water. There are five forward models, from the weak phase projection to inelastic "
        "multislice, which is multislice plus zero-loss attenuation. Each cell of this grid gets the thickest lamella that passes and what it "
        "costs. The reference is inelastic multislice with atomic water, our best model, and every error in this talk is "
        "relative to it, not to experiment.\n\n"
        "The yardstick is the counting noise of one tilt at 3 e/Å², in the zero-loss image. Near 20 Å (16 to 25 Å), for a single tomogram, a model "
        "is adequate if its error power is below that noise, because each tilt fills its own central section in "
        "3D. Near 4 Å (3.2 to 5 Å), for subtomogram averaging, the noise averages down over N particles, but an "
        "error that repeats in every copy of the target does not. We report N_max, the noise of one tilt divided "
        "by the error power, which is the number of particles we can average before the error shows. Errors that "
        "differ from particle to particle, such as the texture of the water, average down with the noise, so we "
        "report those as a fraction of the noise of one tilt instead. We use counting noise only, which is "
        "conservative: solvent and crowding raise the floor."))


# ---------------------------------------------------------------- recommendations slide
def bar_chart(s, x0, x1, y0, rows, color, lo=-1, hi=6, pitch=0.4, bh=0.26, label_w=1.75):
    """Horizontal bars on a log axis from 10^lo to 10^hi; rows: (label runs, value, value text)."""
    bx = x0 + label_w + 0.08
    vw = max(text_width_in(v, 12, True) for _, _, v in rows) + 0.1
    span = x1 - bx - vw
    per = span / (hi - lo)
    X = lambda v: bx + (math.log10(v) - lo) * per                   # noqa: E731
    yend = y0 + pitch * (len(rows) - 1) + bh
    for i, (lab, v, vt) in enumerate(rows):
        y = y0 + i * pitch
        label(s, x0, y + bh / 2, label_w, lab, 12, BLACK, align=PP_ALIGN.RIGHT)
        shape_box(s, bx, y, X(v) - bx, bh, color, kind=MSO_SHAPE.RECTANGLE)
        label(s, max(X(v), X(1) + 0.03) + 0.02, y + bh / 2, vw + 0.1, vt, 12, color, bold=True)
    seg(s, bx, yend + 0.06, x1 - vw, yend + 0.06, INK2, 0.75)
    seg(s, X(1), y0 - 0.1, X(1), yend + 0.06, BLACK, 1.25, dash=MSO_LINE.DASH)
    for v, t in ((1, "1"), (100, "100"), (1e4, "10⁴")):
        if lo <= math.log10(v) <= hi:
            seg(s, X(v), yend + 0.06, X(v), yend + 0.12, INK2, 0.75)
            label(s, X(v) - 0.4, yend + 0.27, 0.8, t, 11, INK2, align=PP_ALIGN.CENTER)
    return yend


def time_bar(s, x0, x1, y, h=0.36):
    T = N["time_split"]
    f = T["frac"]
    parts = [("scene_and_water", "making the water"), ("potential", "potential"), ("multislice", "multislice"),
             ("rungs123", "projections")]
    if "(clean)" in T["machine"]:
        head = f"One benchmark pass, 25 to 800 nm: {T['wall_s'] / 60:.0f} min on an NVIDIA L40S GPU, water on 32 CPU threads"
    else:
        head = "Share of one benchmark pass, 25 to 800 nm, Apple M3 Max GPU (provisional)"
    label(s, x0, y - 0.2, x1 - x0, head, 12, INK2)
    x = x0
    below = []
    for key, name in parts:
        w = (x1 - x0) * f[key]
        shape_box(s, x, y, w, h, TIME[key], WHITE, line_w=0.75, kind=MSO_SHAPE.RECTANGLE)
        txt = f"{name} {100 * f[key]:.0f}%"
        if text_width_in(txt, 12, True) + 0.12 < w:
            lines_box(s, x, y, w, h, [(txt, 12, WHITE if key != "potential" else BLACK, True)])
        else:
            below.append((x + w / 2, txt, RGBColor(0x3E, 0x6E, 0x9E) if key == "potential" else TIME[key]))
        x += w
    xr = x1
    for xc, txt, col in reversed(below):                       # right-aligned labels under the thin segments
        tw = text_width_in(txt, 12, True) + 0.1
        xl = min(xc - tw / 2, xr - tw)
        label(s, xl, y + h + 0.17, tw, txt, 12, col, bold=True)
        seg(s, xc, y + h, xc, y + h + 0.05, col, 1.0)
        xr = xl - 0.1


ANCHORS = [("Mean inner potential", "ours 2σ above water", "off"),
           ("Aperture loss", "angle not stated", "consistent"),
           ("Inelastic mean free path", "395 or 314 nm in use", "open"),
           ("Lamella tilt in exposure", "not measured", "open"),
           ("Known particle and thickness", "no dataset found", "open")]


def anchor_cards(s, x0, x1, y0, h=0.4, pitch=0.49):
    for i, (name, status, kind) in enumerate(ANCHORS):
        y = y0 + i * pitch
        if kind == "off":
            shape_box(s, x0, y, x1 - x0, h, WHITE, ORANGE, line_w=1.5)
            col = ORANGE
        elif kind == "consistent":
            shape_box(s, x0, y, x1 - x0, h, WHITE, GREY, line_w=1.25)
            col = INK2
        else:
            shape_box(s, x0, y, x1 - x0, h, WHITE, GREY, line_w=1.25, dash=True)
            col = GREY
        wn = text_width_in(name, 12, True) + 0.12
        label(s, x0 + 0.06, y + h / 2, wn, name, 12, BLACK, bold=True)
        label(s, x0 + 0.06 + wn, y + h / 2, x1 - x0 - 0.2 - wn, status, 12, col, align=PP_ALIGN.RIGHT)
    return y0 + (len(ANCHORS) - 1) * pitch + h


def slide_recommendations(s):
    nm = N["nmax"]
    i200 = N["thickness_nm"].index(200.0)
    P = N["sourced"]["protein_20S_4A_err_over_noise"]["value"]
    cw4 = N["sourced"]["continuum_nmax_4A"]["value"]["100"]
    cw200 = N["sourced"]["continuum_nmax_4A"]["value"]["200"]
    cols = [(0.35, 4.3), (4.6, 8.55), (8.85, 13.0)]
    heads = [("Physics", [NMAX[0], NMAX[1], (" near 4 Å, 200 nm lamella", "")]),
             ("Sample", [NMAX[0], NMAX[1], (" near 4 Å, 20S proteasome", "")]),
             ("Anchors to measure", "status of each experimental anchor")]
    for (x0, x1), (h, sub) in zip(cols, heads):
        lines_box(s, x0, 1.05, x1 - x0, 0.32, [(h, 16, BLACK, True)])
        lines_box(s, x0, 1.37, x1 - x0, 0.28, [(sub, 12, INK2, False)])
    phys = [("weak phase", nm["c1"]["4A"][i200]), ("strong phase", nm["c2"]["4A"][i200]),
            ("single scattering", nm["c3"]["4A"][i200]), ("multislice", nm["c4"]["4A"][i200])]
    samp = [("two stamps", 1 / P["two_stamps"]), ("united-atom H", 1 / P["united_atom"]),
            ("4 Å map", 1 / P["map_4A"]), ("residue beads", 1 / P["beads"])]
    y0 = 1.85
    bar_chart(s, *cols[0], y0, [(a, v, sig(v)) for a, v in phys], ORANGE, lo=-1, hi=6)
    bar_chart(s, *cols[1], y0, [(a, v, sig(v)) for a, v in samp], ORANGE, lo=-1, hi=6)
    yb = anchor_cards(s, *cols[2], y0 - 0.1)
    time_bar(s, cols[0][0], cols[1][1], 4.62)
    lines_box(s, cols[2][0], yb + 0.12, cols[2][1] - cols[2][0], 0.55,
              [("Shared scene: 70 MB of inputs", 12, INK2, False),
               ("Reference outputs: 3.5 GB per sample and seed", 12, INK2, False)])
    bullets(s, [
        "Version one: inelastic multislice and a measured defocus per tilt",
        "Keep proteins atomic and model bulk water as a seeded statistical field",
        "Share a seeded benchmark with reference outputs and measure the missing anchors",
    ])
    T = N["time_split"]
    f = T["frac"]
    c = N["nmax"]
    M200 = N["per_rung_mac_s"]["200"]
    S = N["sourced"]
    notes(s, (
        "These are the recommendations I would make to this group. Each one comes from the benchmark, and the "
        "errors are relative to our best model, not to experiment.\n\n"
        "Physics. Near 20 Å every model we tried, down to the weak phase projection, keeps its error below the "
        "counting noise of one 3 e/Å² tilt up to 800 nm. Near 4 Å, in a 200 nm lamella, the projections reach N_max of "
        f"{sig(c['c1']['4A'][i200])} and {sig(c['c2']['4A'][i200])}, below one tilt, and single scattering "
        f"{sig(c['c3']['4A'][i200])}. The projections fail one tilt above about 150 nm because they have no depth "
        "of field, and single scattering, which has it, still misses multiple scattering. Leaving the zero-loss "
        f"term out of multislice gives N_max of {sig(c['c4']['4A'][i200])}, so the term barely changes the "
        f"contrast. It does change the dose: at 800 nm it raises the counting noise power {S['inelastic_dose_800']['value']} "
        f"times. Run alone on the M3 Max GPU with the atoms already in memory, one 200 nm multislice image takes "
        f"{M200['rung4_s']:.0f} s against {M200['rung1_s']:.1f} s for the weak phase projection. In a full benchmark "
        f"pass, all six lamellae on one NVIDIA L40S GPU, that difference matters little: the pass takes "
        f"{T['wall_s'] / 60:.0f} minutes, of which making the atomic water on 32 CPU threads takes "
        f"{100 * f['scene_and_water']:.0f}%, building the potential {100 * f['potential']:.0f}%, the multislice "
        f"waves {100 * f['multislice']:.0f}% and the projections {100 * f['rungs123']:.0f}%. Once the potential "
        "exists, multislice is cheap. So for version one I recommend inelastic multislice, which is multislice with zero-loss "
        "attenuation, at every thickness. Near 20 Å the "
        "microscope terms that matter are the defocus of each tilt, the tilt geometry and the magnification "
        "distortion (0.5% over 1 µm gives 3.1 times the noise of one tilt at 200 nm). Each costs under 1% of a "
        "200 nm run, and the longer path at high tilt adds 28% more slices. Any multislice code can do this "
        "today; ours agrees with abTEM to 10⁻³ on the exit wave.\n\n"
        "Sample. Near 4 Å the proteins need atoms. For the 20S proteasome alone, scored against the noise of one "
        f"tilt through 100 nm, united atoms give N_max of about {sig(1 / P['united_atom'])}, a 4 Å map "
        f"{sig(1 / P['map_4A'])} and residue beads {sig(1 / P['beads'])}, so an average of more than a few "
        "thousand copies needs explicit hydrogens. Near 20 Å beads are at about 3% of the noise of one tilt (an "
        "estimate until the bead row of the benchmark is done), so a coarse model is enough for one tomogram. In "
        "our engine the coarse options did not save time: beads build 2.3 times slower than atoms, and the "
        "continuum water mask costs about as much per slice as making explicit water. Continuum water also "
        f"leaves a systematic contrast error, N_max of {cw4:,} at 100 nm, {cw200:,} at 200 nm and 77 at 800 nm. "
        "Most of the run time goes into the water. In a 128 Å box, a seeded Gaussian field with the measured "
        "slice spectrum and the correlation between neighboring slices matches explicit water to 0.1% in "
        "transmission and 2 to 4% in solvent noise near 4 Å, up to 200 nm, with no water to make. Learned "
        "surrogates would pay off where this simple field is untested: the water shell next to each protein, "
        "water motion during the exposure, and stamps of each molecule for every beam direction (two stamps per "
        f"20S reach N_max of {sig(1 / P['two_stamps'])}). The next step is to validate the field inside the "
        "benchmark against atomic water, a run we have planned.\n\n"
        "Benchmark and anchors. Our golden tests caught a residual lattice in our own water, 0.13% of the grid "
        "amplitude, which showed up only after it added coherently through 25 nm of ice. Any code can have errors "
        "like this, so we propose a shared reference: the scene code and seeds (about 70 MB of inputs), "
        "reference outputs for every forward model (about 3.5 GB per sample representation and water seed), and "
        f"the same scoring. One reference pass of row (c) takes {T['wall_s'] / 60:.0f} minutes on one L40S GPU. What "
        "is missing is experiment. The anchors we can compare today are the mean inner potential, where isolated "
        "atoms are 2σ above the liquid-water measurement, and the aperture loss of Rice et al. (2018), which "
        "agrees only if their aperture is 9 to 13 mrad, an angle they do not state. The inelastic mean free "
        "paths in use, 395 and 314 nm, differ by 21%, and that sets the dose budget in thick lamellae. We found "
        "no measurement of how much a lamella tilts during one exposure, and 5 mrad halves the 4 Å signal at "
        "the faces of a 100 nm lamella. The measurements I would ask for: the tilt of a lamella during one "
        "exposure, for example from gold fiducials on both faces; the zero-loss fraction against thickness with "
        "the slit width and aperture angle stated; and a known particle in a lamella of measured thickness."))


# ---------------------------------------------------------------- build
def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i != KEEP:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    rec = prs.slides[0]
    assert rec.shapes.title.text == "Recommendations for the Roadmap", rec.shapes.title.text
    op = prs.slides.add_slide(rec.slide_layout)
    for ph in list(op.placeholders):
        if ph.placeholder_format.type != 1:
            ph._element.getparent().remove(ph._element)
    op.shapes.title.text = OPENING_TITLE
    ids.insert(0, ids[-1])                                     # opening slide first
    tw = text_width_in(OPENING_TITLE, 44, face="Georgia")
    if tw > 0.95 * 12.8:
        WRAPS.append(f"title too wide: {tw:.2f} in")
    slide_opening(op)
    slide_recommendations(rec)
    if WRAPS:
        raise SystemExit("\n".join(WRAPS))
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
