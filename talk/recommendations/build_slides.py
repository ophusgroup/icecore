"""Build the opening slide, "Recommendations for the Roadmap" and the scoring slide from a copy of the v02 deck.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [vNN]

Keeps slide 16 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx ("Recommendations for the Roadmap", title only) and adds
two slides with the same layout. Output order (the orchestrator maps slides by position): 1 opening,
2 recommendations, 3 "Benchmark: Scoring Each Model". Figures are native shapes. Each slide has a plain line or
panel heads at the top, one take-home line at the bottom (FEEDBACK rule 11) and short speaker notes. Every number comes from numbers.json (collect_numbers.py). Never edits the source deck.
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
OPENING_TITLE = "Forward Model Choices and Compute Cost"
SCORING_TITLE = "Benchmark: Scoring Each Model"
SKETCH_TITLE = "Benchmark: Shot Noise and Pass Line"      # slide 4 of the piece; the deck shows it before slide 3
TOP_Y = 1.0                                   # plain sentence under the title (FEEDBACK rule 11)
TAKE_Y = 6.24                                 # take-home: top 6.24 in, 0.56 in tall (CONVENTIONS: logo at 6.97 in)
TAKE_H = 0.56
CONTENT_MAX_Y = 6.12                          # all other content ends above this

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
GOLD = RGBColor(0xC8, 0x96, 0x0C)             # weak phase projection (black is for shot noise and the pass lines)
SLAB = [RGBColor(0xEE, 0xF3, 0xF8), RGBColor(0xDC, 0xE7, 0xF1), RGBColor(0xC5, 0xD7, 0xE8),
        RGBColor(0xA9, 0xC4, 0xDD), RGBColor(0x8A, 0xAF, 0xD0), RGBColor(0x6A, 0x98, 0xC2)]
SLAB_LINE = RGBColor(0x7F, 0x99, 0xB3)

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
               * (1.1 if "m" in st else 1.0) for t, st in runs)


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
    """runs: str, or list of (text, style); style letters: i italic, b bold, s subscript, p superscript,
    m math symbol (Cambria Math, italic, as the other pieces write symbols)."""
    if isinstance(runs, str):
        runs = [(runs, "")]
    for text, st in runs:
        r = p.add_run()
        r.text = text
        f = r.font
        f.name = "Cambria Math" if "m" in st else "Arial"
        f.size = Pt(size)
        f.color.rgb = color
        f.italic = "i" in st or "m" in st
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


def sci_up(x):
    """Round up to one significant figure, for 'under' statements."""
    e = math.floor(math.log10(x))
    return math.ceil(round(x / 10 ** e, 6)) * 10 ** e


def has_math(runs):
    return not isinstance(runs, str) and any("m" in st for _, st in runs)


def exact_spacing(p, pts):
    """Line spacing in points. PowerPoint sizes a line from the font's Windows metrics: Cambria Math's are
    5.58 em tall (Arial 1.12 em), so a percentage spacing pushes a line with a Cambria Math run far down its box.
    Quick Look does not show this (found by the tilt piece; checked in Cambria.ttc)."""
    pPr = p._p.get_or_add_pPr()
    for old in pPr.findall(qn("a:lnSpc")):
        pPr.remove(old)
    ln = etree.Element(qn("a:lnSpc"))
    etree.SubElement(ln, qn("a:spcPts")).set("val", str(int(round(100 * pts))))
    pPr.insert(0, ln)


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
        if has_math(runs):
            exact_spacing(p, 1.2 * size)
    return tb


def label(slide, x, y, w, runs, size=12, color=BLACK, bold=False, align=PP_ALIGN.LEFT, h=0.3):
    """One line of text with its vertical centre at y."""
    return lines_box(slide, x, y - h / 2, w, h, [(runs, size, color, bold)], align=align)


def bullets(slide, items, size=20, x=0.35, y=5.45, w=12.6, h=None):
    tb = textbox(slide, x, y, w, h or 0.47 * len(items) + 0.1)
    tf = tb.text_frame
    for i, runs in enumerate(items):
        wid = runs_width(runs, size, False) + 0.25 + 0.08
        if wid > w:
            WRAPS.append(f"bullet would wrap ({wid:.2f} in > {w:.2f} in): {runs}")
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", "228600")
        pPr.set("indent", "-228600")
        ln = etree.SubElement(pPr, qn("a:lnSpc"))           # 150%, in points when a Cambria Math run is present
        if has_math(runs):
            etree.SubElement(ln, qn("a:spcPts")).set("val", str(int(round(100 * 1.5 * 1.2 * size))))
        else:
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




def polyline(slide, pts, color, width, dash=None):
    """Open polyline through pts (inches), drawn as one freeform shape."""
    fb = slide.shapes.build_freeform(int(round(pts[0][0] * 914400)), int(round(pts[0][1] * 914400)), scale=1.0)
    fb.add_line_segments([(int(round(x * 914400)), int(round(y * 914400))) for x, y in pts[1:]], close=False)
    shp = fb.convert_to_shape()
    shp.fill.background()
    shp.line.color.rgb = color
    shp.line.width = Pt(width)
    if dash:
        shp.line.dash_style = dash
    shp.shadow.inherit = False
    return shp


def vlabel(slide, xc, yc, length, runs, size=12, color=BLACK, bold=False):
    """Text rotated to read bottom to top, centred at (xc, yc)."""
    h = 0.3
    tb = lines_box(slide, xc - length / 2, yc - h / 2, length, h, [(runs, size, color, bold)])
    tb.rotation = 270.0
    return tb


def dot(slide, xc, yc, d, color):
    return shape_box(slide, xc - d / 2, yc - d / 2, d, d, color, WHITE, line_w=0.75, kind=MSO_SHAPE.OVAL)


def sup(e):
    return "".join("⁰¹²³⁴⁵⁶⁷⁸⁹"[int(c)] if c.isdigit() else "⁻" for c in str(e))


def pow10(v):
    """Short text for a value on a log axis: 0.4, 2 × 10⁻⁴."""
    if v >= 0.01:
        return f"{v:.2g}"
    e = math.floor(math.log10(v))
    m = v / 10 ** e
    if m < 2.5:                                              # keep one decimal: 1.45e-3 is 1.5 × 10⁻³, not 10⁻³
        return f"{m:.1f} × 10{sup(e)}"
    return f"{m:.0f} × 10{sup(e)}"


BAND_KEYS = ["20A", "7A", "3A"]
BAND_COLOR = {"20A": BLUE, "7A": GREEN, "3A": ORANGE}
BAND_TINT = {"20A": RGBColor(0xDC, 0xEA, 0xFA), "7A": RGBColor(0xD4, 0xEE, 0xE7), "3A": RGBColor(0xFD, 0xE6, 0xD9)}
BAND_NAME = {"20A": ("20 Å", "structures"), "7A": ("7 Å", "helices, β sheets"), "3A": ("3 Å", "residues")}
# what each band shows (Pintilie & Chiu 2021; Casañal et al. 2019; talk/deck/LITERATURE.md), and a label nudge
BAND_DESC = {"20A": (("shape,", "detection"), 0.0), "7A": (("helices as rods,", "sheets as plates"), -0.05),
             "3A": (("side chains,", "residue register"), 0.15)}
PURPLE = RGBColor(0x6A, 0x3D, 0x9A)
E = N["err_over_shot"]
T_NM = N["thickness_nm"]
I200 = T_NM.index(200.0)
PASS = N["pass_line"]
L_NM = N["attenuation_length_nm"]


def head(s, x0, x1, title, sub, y=1.05):
    lines_box(s, x0, y, x1 - x0, 0.32, [(title, 16, BLACK, True)])
    if sub:
        lines_box(s, x0, y + 0.32, x1 - x0, 0.28, [(sub, 12, INK2, False)])


def top_line(s, runs, size=18):
    """One plain sentence under the title."""
    lines_box(s, 0.35, TOP_Y, 12.65, 0.42, [(runs, size, BLACK, False)], align=PP_ALIGN.LEFT)


def take_home(s, runs):
    """The one take-home line at the bottom of the slide (FEEDBACK rule 11)."""
    bullets(s, [runs], y=TAKE_Y, h=TAKE_H)


# ---------------------------------------------------------------- HPC times (forward's L40S table, when it lands)
HPC = N.get("hpc") or {}


def hpc_reference_cost():
    r = HPC.get("200", {}).get("rung5_s")
    return (f"Reference cost: {r:.0f} s per 200 nm image on one L40S, atoms made" if r
            else "Reference cost on one L40S: pending")


def hpc_rung_times():
    r = HPC.get("200", {})
    return [(f"{r[k]:.1f} s" if r[k] < 5 else f"{r[k]:.0f} s") if r.get(k) else "pending"
            for k in ("rung1_s", "rung2_s", "rung3_s", "rung4_s")]


# ---------------------------------------------------------------- slide 1: opening
def panel_lamellae(s):
    x0, x1 = 0.3, 4.2
    head(s, x0, x1, "Example benchmark", None)
    sx, sw, top, H = 1.2, 1.85, 1.98, 2.8                    # 800 nm drawn 2.8 in tall
    mid = top + H / 2
    seg(s, sx + sw / 2, 1.42, sx + sw / 2, top - 0.04, BLACK, 2.0, arrow=True)
    label(s, sx + sw / 2 + 0.1, 1.6, 0.9, "300 kV", 12, INK2)
    th = T_NM[::-1]                                          # 800 ... 25
    for k, t in enumerate(th):
        h = H * t / th[0]
        shape_box(s, sx, mid - h / 2, sw, h, SLAB[k], SLAB_LINE, line_w=0.5, kind=MSO_SHAPE.RECTANGLE)
    seg(s, 1.0, mid, sx + sw, mid, BLACK, 1.25, dash=MSO_LINE.DASH)
    label(s, 0.2, mid, 0.85, "mid-plane", 12, BLACK, align=PP_ALIGN.RIGHT)
    ly = [top + 0.06 + i * (mid - 0.02 - top - 0.06) / 5 for i in range(6)]
    for t, y in zip(th, ly):
        h = H * t / th[0]
        seg(s, sx + sw, mid - h / 2, sx + sw + 0.12, y, SLAB_LINE, 0.75)
        label(s, sx + sw + 0.13, y, 0.75, f"{t:.0f} nm", 12, BLACK)
    lines_box(s, x0, top + H + 0.06, x1 - x0, 0.7,
              [("One atomic model of a cell, 100 × 100 nm", 12, BLACK, False),
               ("cut into lamellae 25 to 800 nm thick", 12, BLACK, False),
               ("3 µm underfocus at the mid-plane", 12, BLACK, False)])


COLS = [("weak phase", "projection"), ("strong phase", "projection"), ("single", "scattering"),
        ("multislice", ""), ("absorptive", "multislice")]
ICONS = HERE.parent / "physics_ladder/figs/method_icons"   # drawings of the ladder slide, one per column
ICON_FILES = ["weak_phase", "strong_phase", "single_scattering", "multislice", "absorptive_multislice"]
ROWS = [("coarse-grained proteins,", "continuum water"), ("atomic proteins,", "continuum water"),
        ("atomic proteins,", "atomic water")]


def panel_grid(s):
    x0, x1 = 4.6, 13.0
    head(s, x0, x1, "Sample models and forward models", None)
    cw, ch, gx, gy = 1.12, 0.56, 0.1, 0.12
    gw = 5 * cw + 4 * gx
    cx0 = x1 - gw - 0.1
    icon_h = 0.85 if ICONS.exists() else 0.0                 # method drawing above each column name
    ya, ry0 = 1.5, 2.1 + icon_h + 0.04                       # top arrow, first row
    seg(s, cx0 - 0.12, ya, cx0 + gw + 0.08, ya, RED, 2.5, arrow=True)
    label(s, cx0 + gw - 1.9, ya - 0.19, 2.0, "more physics", 12, RED, bold=True, align=PP_ALIGN.RIGHT)   # at the head
    for j, (a, b) in enumerate(COLS):
        cx = cx0 + j * (cw + gx)
        f = ICONS / f"{ICON_FILES[j]}.png"
        if icon_h and f.exists():
            # the PNGs are 600 x 527 with the sample frame at x 66 to 534: trim 15 px each side to centre it
            iw = icon_h * 570 / 527
            pic = s.shapes.add_picture(str(f), emu(cx + (cw - iw) / 2), emu(1.6), emu(iw), emu(icon_h))
            pic.crop_left = pic.crop_right = 15 / 600
        lines_box(s, cx - 0.05, 1.56 + icon_h + 0.04, cw + 0.1, 0.48,
                  [(a, 12, BLACK, False)] + ([(b, 12, BLACK, False)] if b else []), anchor=MSO_ANCHOR.BOTTOM)
    yend = ry0 + 3 * ch + 2 * gy
    seg(s, cx0 - 0.12, ya, cx0 - 0.12, yend + 0.1, RED, 2.5, arrow=True)
    label(s, x0, yend + 0.22, cx0 - 0.22 - x0, "more sample detail", 12, RED, bold=True, align=PP_ALIGN.RIGHT)
    for i, (a, b) in enumerate(ROWS):
        y = ry0 + i * (ch + gy)
        lines_box(s, x0, y, cx0 - 0.25 - x0, ch, [(a, 12, BLACK, False), (b, 12, BLACK, False)], align=PP_ALIGN.RIGHT)
        for j in range(5):
            cx = cx0 + j * (cw + gx)
            if i == 2 and j == 4:
                shape_box(s, cx, y, cw, ch, WHITE, CARDINAL, line_w=2.0)
                lines_box(s, cx, y, cw, ch, [("reference", 12, CARDINAL, True)])
            else:
                shape_box(s, cx, y, cw, ch, CARD, LINE, line_w=0.75)
    lines_box(s, cx0 - 0.3, yend + 0.42, gw + 0.4, 0.5,
              [("Each cell: error against the reference, and compute cost", 12, BLACK, False),
               ("Reference: atomic water and absorptive multislice, not experiment", 12, BLACK, False)])


def slide_opening(s):
    panel_lamellae(s)
    panel_grid(s)
    take_home(s, "Digital twin needs sample model and forward model; evaluate errors and costs from both")
    atoms = N["time_split"]["atoms"]
    notes(s, "\n".join([
        "• Example only, not a proposal: any atomic model of a cell would do",
        f"• 100 × 100 nm footprint, lamellae 25 to 800 nm on one mid-plane; about {round(atoms, -8) / 1e6:.0f} M atoms "
        "at 800 nm",
        "• 300 kV, 3 µm underfocus at the mid-plane, Cs 2.7 mm, 15 eV zero-loss slit; 10 mrad aperture = 70 µm on a "
        "Krios (100 µm, 14 mrad, is the usual default)",
        "• 4096² pixels of 0.244 Å, 2.5 Å slices (forward README)",
        "• Absorptive multislice: multislice plus an absorptive potential for the losses a zero-loss filter removes "
        "(about 20 eV); phonon losses (meV) pass the filter",
    ]))


# ---------------------------------------------------------------- slide 3: scoring
def m(sym, sub=None):
    """A symbol in Cambria Math italic, with an upright subscript."""
    return [(sym, "m")] + ([(sub, "s")] if sub else [])


def panel_spectrum(s):
    x0, x1 = 0.35, 6.05
    head(s, x0, x1, "Error in each band", "model minus reference, 200 nm lamella", y=1.5)
    px0, px1, py0, py1 = 1.15, 4.85, 2.72, 4.5
    qlo, qhi, elo, ehi = 0.022, 0.45, -5, 1
    X = lambda q: px0 + math.log10(q / qlo) / math.log10(qhi / qlo) * (px1 - px0)       # noqa: E731
    Y = lambda v: py1 - (math.log10(v) - elo) / (ehi - elo) * (py1 - py0)              # noqa: E731
    for b in BAND_KEYS:
        lo, hi = N["bands"][b]
        shape_box(s, X(lo), py0, X(hi) - X(lo), py1 - py0, BAND_TINT[b], kind=MSO_SHAPE.RECTANGLE)
        (d1, d2), nudge = BAND_DESC[b]
        xc = (X(lo) + X(hi)) / 2 + nudge
        lines_box(s, xc - 0.65, py0 - 0.6, 1.3, 0.58, [(BAND_NAME[b][0], 11, BAND_COLOR[b], True),
                                                        (d1, 11, BAND_COLOR[b], False), (d2, 11, BAND_COLOR[b], False)],
                  anchor=MSO_ANCHOR.BOTTOM)
    seg(s, px0, py1, px1, py1, INK2, 0.75)
    seg(s, px0, py0, px0, py1, INK2, 0.75)
    for d in (40, 20, 10, 5, 3):
        xq = X(1 / d)
        seg(s, xq, py1, xq, py1 + 0.05, INK2, 0.75)
        label(s, xq - 0.3, py1 + 0.17, 0.6, f"{d}", 11, INK2, align=PP_ALIGN.CENTER)
    label(s, px0, py1 + 0.42, px1 - px0, "resolution (Å)", 12, BLACK, align=PP_ALIGN.CENTER)
    for e in range(elo, ehi + 1):
        seg(s, px0 - 0.05, Y(10 ** e), px0, Y(10 ** e), INK2, 0.75)
        if e % 2 == 0:
            label(s, px0 - 0.62, Y(10 ** e), 0.55, "1" if e == 0 else f"10{sup(e)}", 11, INK2, align=PP_ALIGN.RIGHT)
    vlabel(s, x0 + 0.08, (py0 + py1) / 2, py1 - py0 + 0.9, "error power / shot noise power", 12)
    seg(s, px0, Y(1), px1, Y(1), BLACK, 1.5)
    seg(s, px0, Y(PASS), px1, Y(PASS), BLACK, 1.5, dash=MSO_LINE.DASH)
    lines_box(s, px1 + 0.05, Y(1) - 0.22, x1 - px1 - 0.05, 0.4, [("shot noise", 11, BLACK, True),
                                                                 ("of one tilt", 11, BLACK, False)],
              align=PP_ALIGN.LEFT)
    lines_box(s, px1 + 0.05, Y(PASS) - 0.02, x1 - px1 - 0.05, 0.4, [("10% pass line", 11, BLACK, True),
                                                                    ("(proposed)", 11, BLACK, False)],
              align=PP_ALIGN.LEFT)
    S = N["spectrum_200"]
    q = S["q"]
    curves = [("r1", "weak phase projection", GOLD), ("r3", "single scattering", CARDINAL),
              ("r4", "multislice", PURPLE)]
    for key, name, col in curves:
        pts = [(X(qq), Y(min(max(v, 10 ** elo), 10 ** ehi))) for qq, v in zip(q, S[key]) if qlo <= qq <= qhi]
        polyline(s, pts, col, 1.75)
    ky = Y(3e-3) - 0.25                                      # key in the empty space between 10^-4 and 10^-2
    for i, (key, name, col) in enumerate(curves):
        y = ky + i * 0.19
        seg(s, px0 + 0.15, y, px0 + 0.45, y, col, 1.75)
        label(s, px0 + 0.5, y, 2.0, name, 11, col)
    lines_box(s, x0, py1 + 0.55, x1 - x0, 0.45,
              [("Reference: absorptive multislice, atomic proteins and water", 12, BLACK, False),
               (hpc_reference_cost(), 12, GREY if "pending" in hpc_reference_cost() else BLACK, False)])
    label(s, x0, py1 + 1.17, x1 - x0, "Bands: Pintilie & Chiu 2021; Casañal et al. 2019", 11, INK2,
          align=PP_ALIGN.CENTER)


def panel_thickness(s):
    """Shot noise of one tilt, the 10% pass line and 10% / 100 against thickness, with two models' errors."""
    x0, x1 = 6.45, 13.05
    head(s, x0, x1, "Shot noise and pass line against thickness", "errors in the 20 Å shape band", y=1.5)
    px0, px1, py0, py1 = 7.3, 10.55, 2.25, 4.5
    tlo, thi, elo, ehi = 20.0, 900.0, -6, 2
    X = lambda t: px0 + math.log10(t / tlo) / math.log10(thi / tlo) * (px1 - px0)        # noqa: E731
    Y = lambda v: py1 - (math.log10(v) - elo) / (ehi - elo) * (py1 - py0)               # noqa: E731
    seg(s, px0, py1, px1, py1, INK2, 0.75)
    seg(s, px0, py0, px0, py1, INK2, 0.75)
    for t in T_NM:
        seg(s, X(t), py1, X(t), py1 + 0.05, INK2, 0.75)
        label(s, X(t) - 0.3, py1 + 0.17, 0.6, f"{t:.0f}", 11, INK2, align=PP_ALIGN.CENTER)
    label(s, px0, py1 + 0.42, px1 - px0, [("lamella thickness ", "")] + m("t") + [(" (nm)", "")], 12, BLACK,
          align=PP_ALIGN.CENTER)
    for e in range(elo, ehi + 1):
        seg(s, px0 - 0.05, Y(10 ** e), px0, Y(10 ** e), INK2, 0.75)
        if e % 2 == 0:
            label(s, px0 - 0.62, Y(10 ** e), 0.55, "1" if e == 0 else f"10{sup(e)}", 11, INK2, align=PP_ALIGN.RIGHT)
    vlabel(s, x0 + 0.1, (py0 + py1) / 2, py1 - py0 + 0.7, "error and noise power, no sample = 1", 12)
    ts = [25 * 2 ** (k / 8) for k in range(41)]                                          # 25 to 800 nm
    shot = lambda t: math.exp(t / L_NM)                                                  # noqa: E731
    polyline(s, [(X(t), Y(shot(t))) for t in ts], BLACK, 1.75)
    polyline(s, [(X(t), Y(PASS * shot(t))) for t in ts], BLACK, 1.5, dash=MSO_LINE.DASH)
    polyline(s, [(X(t), Y(PASS / 100 * shot(t))) for t in ts], BLACK, 1.25, dash=MSO_LINE.ROUND_DOT)
    sr = N["shot_rel_vacuum"]
    for t, v in zip(T_NM, sr):
        dot(s, X(t), Y(v), 0.11, BLACK)
    for key, col in (("r1", GOLD), ("r4", PURPLE)):
        pts = [(X(t), Y(e * r)) for t, e, r in zip(T_NM, E[key]["20A"], sr)]
        polyline(s, pts, col, 1.75)
        for xx, yy in pts:
            dot(s, xx, yy, 0.11, col)
    # where the weak phase projection crosses the 10% line
    tc = E["r1"]["20A_pass_nm"]
    seg(s, X(tc), Y(PASS * shot(tc)), X(tc), py1, GOLD, 1.0, dash=MSO_LINE.DASH)
    label(s, X(tc) + 0.04, py1 - 0.13, 1.4, f"passes to {tc:.0f} nm", 11, GOLD, bold=True)
    # direct labels
    lines_box(s, X(25), Y(10 ** 1.35) - 0.2, 1.75, 0.4,
              [("shot noise of one tilt", 11, BLACK, True),
               ([("1 / ⟨", "")] + m("I") + [("⟩ = exp(", "")] + m("t") + [(" / ", "")] + m("L") + [(")", "")], 11, BLACK,
                False)], align=PP_ALIGN.LEFT)
    lab_x, lab_w = px1 + 0.08, x1 - px1 - 0.08
    lines_box(s, lab_x, Y(PASS * shot(800)) - 0.2, lab_w, 0.4,
              [("10% pass line, one tilt", 11, BLACK, True), ("same as 9% less dose", 11, BLACK, False)],
              align=PP_ALIGN.LEFT)
    lines_box(s, lab_x, Y(PASS / 100 * shot(800)) - 0.2, lab_w, 0.4,
              [("10% / 100, average of 100", 11, BLACK, True),
               ([("average of ", "")] + m("N") + [(": 10% / ", "")] + m("N"), 11, BLACK, False)], align=PP_ALIGN.LEFT)
    kx, ky = X(380), Y(10 ** -4.4)
    for i, (name, col) in enumerate((("weak phase projection", GOLD), ("multislice", PURPLE))):
        y = ky + i * 0.2
        seg(s, kx, y, kx + 0.3, y, col, 1.75)
        label(s, kx + 0.35, y, 2.55, name, 11, col)
    S = N["sourced"]
    label(s, x0, py1 + 0.75, x1 - x0, m("L") + [(f" = {L_NM:.0f} nm: decay length of the zero-loss image (10 mrad "
                                               f"aperture, {S['benchmark_slit_eV']['value']} eV slit)", "")],
          12, BLACK, align=PP_ALIGN.CENTER)


def slide_scoring(s):
    top_line(s, "Error / shot noise: error power over the shot noise power of one 3 e/Å² tilt, in each band")
    panel_spectrum(s)
    panel_thickness(s)
    take_home(s, [("Proposed pass line: error under 10% of the shot noise of one tilt, and 10% / ", ""), ("N", "m"),
                  (" for an average of ", ""), ("N", "m")])
    sr = N["shot_rel_vacuum"]
    L14 = N["sourced"]["attenuation_length_model_14mrad_nm"]["value"]
    notes(s, "\n".join([
        "• Error: power spectrum of model contrast minus reference contrast, ring average, mean over the band",
        "• Reference: absorptive multislice, atomic proteins and water; not experiment; L40S time per image from the "
        "forward HPC table",
        f"• L: 1 / L = 1 / L_in + 1 / L_out, L_in inelastic mean free path (395 nm, 15 eV slit; 435 nm, 20 eV; Rice "
        f"2018), L_out elastic scattering outside the aperture; this model at Rice's 14 mrad and 20 eV: {L14:.0f} nm, "
        f"{100 * (L14 / 322 - 1):.0f}% above the measured 322 nm; benchmark {L_NM:.0f} nm at 10 mrad, 15 eV; {sr[I200]:.1f}× at 200 nm, "
        f"{sr[-1]:.1f}× at 800 nm",
        "• Bands: 20 Å = 16 to 25 Å, shape, detection; 7 Å = 5.6 to 8.75 Å, helices as rods (from 8 to 9 Å), sheets "
        "as plates; 3 Å = 2.4 to 3.75 Å, side chains, residue register; between 7 and 3 Å: 4.5 Å, strands separate, "
        "backbone traced; Pintilie & Chiu 2021 Acta Cryst D; Casañal et al. 2019 Curr Opin Struct Biol",
        f"• 10%: noise power × 1.1, same as dose / 1.1 (9% less); average of N: 10% / N; weak phase 20 Å under the line to "
        f"{E['r1']['20A_pass_nm']:.0f} nm, multislice under 10% / 100 to 800 nm; a proposal, open for the panel",
    ]))


# ---------------------------------------------------------------- slide 4: sketch slide, shown before slide 3
B_FACTOR = 100.0                                # A^2, assumed B factor of a subtomogram average (estimate)
EPS = (0.1, 0.3, 1.0)                           # the 10%, 30% and 100% lines of the grid slides


def dose_cut(e):
    """An error of power e x the shot noise acts as extra noise: the same as a dose cut of e / (1 + e)."""
    return e / (1 + e)


def res_moved(d, e, B=B_FACTOR):
    """Resolution d (A) after the signal-to-noise falls by 1 + e, with SNR proportional to exp(-B s^2 / 2)
    (Rosenthal & Henderson 2003): s^2 falls by 2 ln(1 + e) / B."""
    return 1 / math.sqrt(1 / d ** 2 - 2 * math.log(1 + e) / B)


def panel_shot_sketch(s, py0=1.95, py1=3.85):
    """Shot noise power of one tilt against thickness, relative to no sample: measured points and exp(t / L)."""
    x0, x1 = 0.35, 6.3
    head(s, x0, x1, "Shot noise grows with thickness", "zero-loss image, 3 e/Å² per tilt")
    px0, px1 = 1.35, 5.95
    tmax, ymax = 800.0, 20.0
    X = lambda t: px0 + t / tmax * (px1 - px0)                # noqa: E731
    Y = lambda v: py1 - v / ymax * (py1 - py0)                 # noqa: E731
    seg(s, px0, py1, px1, py1, INK2, 0.75)
    seg(s, px0, py0, px0, py1, INK2, 0.75)
    for t in (0, 200, 400, 600, 800):
        seg(s, X(t), py1, X(t), py1 + 0.05, INK2, 0.75)
        label(s, X(t) - 0.3, py1 + 0.17, 0.6, f"{t}", 11, INK2, align=PP_ALIGN.CENTER)
    label(s, px0, py1 + 0.42, px1 - px0, [("lamella thickness ", "")] + m("t") + [(" (nm)", "")], 12, BLACK,
          align=PP_ALIGN.CENTER)
    for v in (0, 10, 20):
        seg(s, px0 - 0.05, Y(v), px0, Y(v), INK2, 0.75)
        label(s, px0 - 0.5, Y(v), 0.42, f"{v}", 11, INK2, align=PP_ALIGN.RIGHT)
    vlabel(s, x0 + 0.3, (py0 + py1) / 2, py1 - py0 + 0.75, "shot noise power, no sample = 1", 12)
    seg(s, px0, Y(1), px1, Y(1), GREY, 1.0, dash=MSO_LINE.DASH)
    label(s, px1 - 1.3, Y(1) - 0.15, 1.3, "no sample", 11, GREY, align=PP_ALIGN.RIGHT)
    pts = [(X(t), Y(math.exp(t / L_NM))) for t in range(0, 821, 10) if math.exp(t / L_NM) <= ymax]
    polyline(s, pts, CARDINAL, 2.25)
    sr = N["shot_rel_vacuum"]
    for t, v in zip(T_NM, sr):
        dot(s, X(t), Y(v), 0.15, BLACK)
    for t, dy in ((200.0, -0.22), (800.0, -0.02)):
        v = sr[T_NM.index(t)]
        label(s, X(t) - 0.95, Y(v) + dy, 0.85, f"{v:.1f}×", 12, BLACK, bold=True, align=PP_ALIGN.RIGHT)
    kx, ky = px0 + 0.2, Y(18.0)                                # key, upper left
    seg(s, kx, ky, kx + 0.3, ky, CARDINAL, 2.25)
    label(s, kx + 0.35, ky, 2.6, [("exp(", "")] + m("t") + [(" / ", "")] + m("L") + [(f"), {chr(32)}", "")] + m("L")
          + [(f" = {L_NM:.0f} nm", "")], 12, CARDINAL)
    dot(s, kx + 0.15, ky + 0.27, 0.15, BLACK)
    label(s, kx + 0.35, ky + 0.27, 2.6, "benchmark lamellae", 12, BLACK)
    label(s, x0, py1 + 0.75, x1 - x0, m("L") + [(": decay length of the zero-loss image (10 mrad aperture, "
                                                 f"{N['sourced']['benchmark_slit_eV']['value']} eV slit)", "")],
          12, BLACK, align=PP_ALIGN.CENTER)


def panel_pass_sketch(s, py0=1.95, py1=3.85):
    """Noise power of an average of N, the pass line 10% / N and a model error that does not average out."""
    x0, x1 = 6.75, 13.05
    err = N["protein_20S"]["map3"]["3A"]                       # example model error: 20S as a 3 A map, 3 A band
    head(s, x0, x1, "Proposed pass line", "example: 20S proteasome as a 3 Å density map, 3 Å side chains band")
    px0, px1 = 7.8, 10.35
    nlo, nhi, elo, ehi = 1.0, 1e4, -6, 0
    X = lambda n: px0 + math.log10(n / nlo) / math.log10(nhi / nlo) * (px1 - px0)       # noqa: E731
    Y = lambda v: py1 - (math.log10(v) - elo) / (ehi - elo) * (py1 - py0)              # noqa: E731
    seg(s, px0, py1, px1, py1, INK2, 0.75)
    seg(s, px0, py0, px0, py1, INK2, 0.75)
    for n, txt in ((1, "1"), (10, "10"), (100, "100"), (1e3, "1,000"), (1e4, "10,000")):
        seg(s, X(n), py1, X(n), py1 + 0.05, INK2, 0.75)
        label(s, X(n) - 0.35, py1 + 0.17, 0.7, txt, 11, INK2, align=PP_ALIGN.CENTER)
    label(s, px0, py1 + 0.42, px1 - px0, [("particles averaged, ", "")] + m("N"), 12, BLACK, align=PP_ALIGN.CENTER)
    for e in range(elo, ehi + 1):
        seg(s, px0 - 0.05, Y(10 ** e), px0, Y(10 ** e), INK2, 0.75)
        if e % 2 == 0:
            label(s, px0 - 0.62, Y(10 ** e), 0.55, "1" if e == 0 else f"10{sup(e)}", 11, INK2, align=PP_ALIGN.RIGHT)
    vlabel(s, x0 + 0.2, (py0 + py1) / 2, py1 - py0 + 0.9, "power / shot noise power of one tilt", 12)
    seg(s, X(1), Y(1), X(1e4), Y(1e-4), BLACK, 2.0)
    seg(s, X(1), Y(PASS), X(1e4), Y(PASS * 1e-4), BLACK, 1.75, dash=MSO_LINE.DASH)
    seg(s, X(1), Y(err), X(1e4), Y(err), CARDINAL, 2.25)
    nc = PASS / err                                            # the model error meets the pass line here
    nc_txt = f"{round(nc, -1):.0f}" if nc < 100 else sig(nc, 1)
    for n in (1, 100, 1e4):
        dot(s, X(n), Y(PASS / n), 0.13, BLACK)
    label(s, px0 - 0.78, Y(PASS), 0.62, "10%", 11, BLACK, bold=True, align=PP_ALIGN.RIGHT)   # beside the 10⁻¹ tick
    label(s, X(nc) - 1.1, Y(PASS / 100) + 0.17, 1.06, "10% / 100", 11, BLACK, bold=True, align=PP_ALIGN.RIGHT)
    label(s, X(1e4) - 1.25, Y(PASS / 1e4) + 0.2, 1.2, "10% / 10,000", 11, BLACK, bold=True, align=PP_ALIGN.RIGHT)
    seg(s, X(nc), Y(err), X(nc), py1, CARDINAL, 1.0, dash=MSO_LINE.ROUND_DOT)
    # right and up of the old spot so it clears the dotted line and the 10⁻⁶ tick in PowerPoint (deck v17)
    label(s, X(nc) - 1.82, Y(10 ** -5.5) - 0.08, 1.95, [("passes up to ", "")] + m("N") + [(f" ≈ {nc_txt}", "")], 11, CARDINAL,
          bold=True, align=PP_ALIGN.RIGHT)
    lab_x, lab_w = px1 + 0.1, x1 - px1 - 0.05
    label(s, lab_x, Y(err), lab_w, "model error, same in every particle", 11, CARDINAL, bold=True)
    label(s, lab_x, Y(1e-4), lab_w, [("noise power of the average, 1 / ", "")] + m("N"), 11, BLACK, bold=True)
    label(s, lab_x, Y(PASS * 1e-4), lab_w, [("pass line, 10% / ", "")] + m("N"), 11, BLACK, bold=True)
    lines_box(s, x0 - 0.2, py1 + 0.57, x1 - x0 + 0.25, 0.62,          # two lines, clear of the table (deck v17)
              [([("Averaging ", "")] + m("N") + [(" particles divides noise power by ", "")] + m("N")
                + [(" (signal-to-noise ratio grows as √", "")] + m("N") + [(")", "")], 12, BLACK, False),
               ("A model error repeats in every particle and does not average out", 12, BLACK, False)])
    return err, nc


def justification_table(s, y0=5.1, d=3.0):
    """Why 10%: the dose cut and the resolution change that an error of each size is worth."""
    lw, vw, rh = 5.0, 1.05, 0.3
    x0 = (13.33 - lw - len(EPS) * vw) / 2
    rows = [("Error / shot noise of one tilt", [f"{100 * e:.0f}%" for e in EPS]),
            ("If treated as noise, same as a dose cut of", [f"{100 * dose_cut(e):.0f}%" for e in EPS]),
            ([(f"{d:.0f} Å average moves to (", "")] + m("B") + [(f" = {B_FACTOR:.0f} Å², image B-factor)", "")],
             [f"{res_moved(d, e):.2f} Å" for e in EPS])]
    for i, (lab, vals) in enumerate(rows):
        y = y0 + rh / 2 + i * rh
        label(s, x0, y, lw, lab, 14, BLACK, bold=i == 0, align=PP_ALIGN.RIGHT)
        for k, v in enumerate(vals):
            label(s, x0 + lw + k * vw, y, vw, v, 14, BLACK, bold=i == 0 or k == 0, align=PP_ALIGN.CENTER)
    seg(s, x0, y0 + rh, x0 + lw + len(EPS) * vw, y0 + rh, LINE, 1.0)
    label(s, x0 + lw + len(EPS) * vw + 0.1, y0 + 2.5 * rh, 2.3, "Rosenthal & Henderson 2003", 11, INK2)
    shape_box(s, x0 + lw + 0.08, y0 + 0.02, vw - 0.16, len(rows) * rh - 0.04, None, BLACK, line_w=1.25,
              kind=MSO_SHAPE.RECTANGLE)


def slide_sketch(s):
    panel_shot_sketch(s)
    err, nc = panel_pass_sketch(s)
    justification_table(s)
    take_home(s, [("Model errors do not average out: ", ""), ("N", "m"), (" particles need them under 10% / ", ""),
                  ("N", "m"), (" of the shot noise of one tilt", "")])
    sr = N["shot_rel_vacuum"]
    S = N["sourced"]
    notes(s, "\n".join([
        f"• Shot noise power of one tilt 1 / (D⟨I⟩), white; each image divided by its mean ⟨I⟩ = exp(−t / L); "
        f"L = {L_NM:.0f} nm fitted to the benchmark cell (10 mrad, 15 eV slit); Rice 2018: 322 nm at 20 eV, 14 mrad, "
        f"where this model gives {S['attenuation_length_model_14mrad_nm']['value']:.0f} nm "
        f"({100 * S['attenuation_length_model_14mrad_nm']['above_rice']:.0f}% above); {sr[I200]:.1f}× at 200 nm, "
        f"{sr[-1]:.1f}× at 800 nm",
        "• Axis is power: an average of N has 1 / N of the noise power; 10% / N in power = √(0.1 / N) in amplitude, "
        "about 32% / √N; random errors (water around each particle) average down with the noise",
        f"• Example: 20S proteasome as a 3 Å map, 3 Å band, 100 nm noise: {pow10(err)} of the shot noise of one tilt, under "
        f"10% / N to N ≈ {round(nc, -1):.0f} (protein piece); united atoms {pow10(N['protein_20S']['ua']['3A'])}, to N ≈ "
        f"{sig(PASS / N['protein_20S']['ua']['3A'], 2)}",
        "• Table: error power ε × shot noise acts as added noise, same as a dose cut of ε / (1 + ε); particles needed "
        "N ∝ exp(B / 2d²) (Rosenthal & Henderson 2003, J Mol Biol 333:721, doi 10.1016/j.jmb.2003.07.013), so losing "
        f"1 + ε moves 1 / d² by 2 ln(1 + ε) / B; B = {B_FACTOR:.0f} Å² assumed; losing dose = losing that fraction of particles",
        "• Caveat: treats the model error as extra noise; a systematic error does not average down, which is why the "
        "pass line for an average of N is 10% / N; 10% is a proposal",
    ]))


# ---------------------------------------------------------------- slide 2: recommendations
def dot_chart(s, x0, x1, y0, rows, cost, cost_head, lab_w, pitch=0.34, lo=-5, hi=1, cost_w=0.75, head_dx=0.0):
    """rows: (label, {band: value}); one log axis of error / shot noise, the proposed pass line and 10% / 100.
    cost: one entry per row, a string or (value, second line); cost_head: lines above the cost column."""
    ax0, ax1 = x0 + lab_w + 0.1, x1 - cost_w - 0.05
    X = lambda v: ax0 + (math.log10(v) - lo) / (hi - lo) * (ax1 - ax0)      # noqa: E731
    yb = y0 + pitch * (len(rows) - 1) + 0.2
    lines_box(s, x1 - cost_w - 0.2 + head_dx, y0 - 0.56 - (0.02 if head_dx else 0), cost_w + 0.45, 0.4,
              [(t, 11, INK2, False) for t in cost_head],
              anchor=MSO_ANCHOR.BOTTOM)
    for v, txt, dash in ((PASS, "10%", MSO_LINE.DASH), (PASS / 100, "10% / 100", MSO_LINE.ROUND_DOT)):
        seg(s, X(v), y0 - 0.18, X(v), yb, BLACK, 1.25, dash=dash)
        label(s, X(v) - 0.5, y0 - 0.3, 1.0, txt, 11, BLACK, bold=True, align=PP_ALIGN.CENTER)
    for i, (lab, vals) in enumerate(rows):
        y = y0 + i * pitch
        label(s, x0, y, lab_w, lab, 12, BLACK, align=PP_ALIGN.RIGHT)
        seg(s, ax0, y, ax1, y, LINE, 0.75)
        for k, b in enumerate(BAND_KEYS):
            v = min(max(vals[b], 10 ** lo), 10 ** hi)
            dot(s, X(v), y + (k - 1) * 0.075, 0.14, BAND_COLOR[b])
        c = cost[i] if isinstance(cost[i], tuple) else (cost[i],)
        label(s, x1 - cost_w - 0.05, y, cost_w + 0.2, c[0], 11 if c[0] == "pending" else 12,
              GREY if c[0] == "pending" else BLACK, align=PP_ALIGN.CENTER)
        if len(c) > 1:
            label(s, x1 - cost_w - 0.15, y + 0.2, cost_w + 0.4, c[1], 11, INK2, align=PP_ALIGN.CENTER)
    seg(s, ax0, yb, ax1, yb, INK2, 0.75)
    for e in range(lo, hi + 1):
        seg(s, X(10 ** e), yb, X(10 ** e), yb + 0.05, INK2, 0.75)
        if e % 2 == 0:
            label(s, X(10 ** e) - 0.35, yb + 0.16, 0.7, "1" if e == 0 else f"10{sup(e)}", 11, INK2,
                  align=PP_ALIGN.CENTER)
    label(s, ax0 - 0.4, yb + 0.4, ax1 - ax0 + 0.8, "error / shot noise of one tilt", 12, BLACK, align=PP_ALIGN.CENTER)
    return yb + 0.4


BAND_SHORT = {"20A": "20 Å shape", "7A": "7 Å helices, sheets", "3A": "3 Å side chains"}   # short forms, as on axes


def legend(s, xc, y):
    items = [(b, BAND_SHORT[b]) for b in BAND_KEYS]
    ws = [0.22 + text_width_in(t, 12, True) + 0.3 for _, t in items]
    x = xc - sum(ws) / 2
    for (b, t), w in zip(items, ws):
        dot(s, x + 0.08, y, 0.16, BAND_COLOR[b])
        label(s, x + 0.2, y, w - 0.2, t, 12, BAND_COLOR[b], bold=True)
        x += w


def anchors():
    M = N["sourced"]["mip_measured"]["value"]
    return [("Mean inner potential", [f"liquid water {M['liquid_water_V']} V ({M['liquid_water_year']})",
                                      f"vitreous ice {M['vitreous_ice_V']} ± {M['vitreous_ice_sd_V']} V "
                                      f"({M['vitreous_ice_year']}); protein: none"]),
            ("Aperture loss", ["Rice 2018 only, 100 µm (about 14 mrad)"]),
            ("Inelastic mean free path", ["395 or 435 nm by slit width (Rice 2018)"]),
            ("Lamella tilt in exposure", ["not measured"]),
            ("Tilt series of a known particle", ["at measured thickness: none found"])]


def anchor_cards(s, x0, x1, y0, gap=0.06):
    y = y0
    for name, status in anchors():
        h = 0.08 + 0.2 * (1 + len(status))
        shape_box(s, x0, y, x1 - x0, h, WHITE, GREY, line_w=1.25)
        lines_box(s, x0 + 0.08, y + 0.02, x1 - x0 - 0.16, h - 0.04,
                  [(name, 12, BLACK, True)] + [(t, 12, INK2, False) for t in status], align=PP_ALIGN.LEFT)
        y += h + gap
    return y - gap


def cost_box(s, x0, x1, y0):
    """Cost of the recommended model for one tilt series, from the tilt piece."""
    C = N["tilt_series"]
    fine, coarse = C["pix"]["0.244"], C["pix"]["0.98"]
    lines = [("Cost of the recommended model", 14, CARDINAL, True),
             (f"{C['n_tilts']} tilts, {C['field_nm']:.0f} nm field, {C['t_nm']:.0f} nm lamella", 13, BLACK, False),
             (f"One L40S: {coarse['series_h']:.1f} h at 1 Å pixels", 13, BLACK, False),
             (f"0.25 Å pixels (3 Å): {fine['engine_GB']:.0f} GB, over its {C['gpu_GB']:.0f} GB", 13, BLACK, False)]
    assert fine["engine_GB"] > C["gpu_GB"] > coarse["engine_GB"], "memory claim"
    h = 0.14 + 0.24 * len(lines)
    shape_box(s, x0, y0, x1 - x0, h, WHITE, CARDINAL, line_w=2.0)
    lines_box(s, x0 + 0.06, y0 + 0.02, x1 - x0 - 0.12, h - 0.04, lines, align=PP_ALIGN.LEFT)
    return y0 + h


def slide_recommendations(s):
    P = N["protein_20S"]
    Bt = P["build_vs_all_atoms"]
    H = N["hpc"]
    Hr, Hs, Hf = H["200"], H["stages_200nm_rung5"], H["full_pass"]
    St = P["stamps_3A"]
    Wt = N["water"]["time"]
    S = N["sourced"]
    cols = [(0.3, 4.55), (4.75, 9.05), (9.35, 13.05)]
    head(s, *cols[0], "Use absorptive multislice", "200 nm lamella, against absorptive multislice")
    Bl0 = P.get("build_l40s_ms")
    head(s, *cols[1], "Keep proteins atomic", "20S proteasome, against all atoms with H"
         + (f" ({Bl0['all']:.0f} ms build)" if Bl0 else ""))
    head(s, *cols[2], "Measurements needed", "status in the literature")
    legend(s, (cols[0][0] + cols[1][1]) / 2, 1.76)
    y0 = 2.44
    phys = [("weak phase", E["r1"]), ("strong phase", E["r2"]), ("single scattering", E["r3"]), ("multislice", E["r4"])]
    rows = [(a, {b: v[b][I200] for b in BAND_KEYS}) for a, v in phys]
    cost = hpc_rung_times()
    yb = dot_chart(s, *cols[0], y0, rows, cost, ["one L40S per", "image, estimate"], 1.45, pitch=0.5,
                   head_dx=0.06)                              # clear of the "10%" label in PowerPoint (deck v17)
    samp = [("united-atom H", P["ua"]), ("3 Å density map", P["map3"]), ("1 bead per residue", P["beads"])]
    Bl = P.get("build_l40s_ms")                              # protein piece's L40S estimates, one 20S proteasome
    ms = lambda v: f"{v:.1f} ms" if v < 1 else f"{v:.0f} ms"
    cost2 = [ms(Bl[k]) for k in ("ua", "map3", "beads")] if Bl else ["pending"] * 3
    dot_chart(s, *cols[1], y0, samp, cost2, ["build, one", "L40S (est.)"], 1.6, pitch=0.75, cost_w=0.85)
    takes = [(cols[0], "At 200 nm only multislice passes"), (cols[1], "At 3 Å, averages of 100 need atoms")]
    for (x0, x1), t in takes:
        label(s, x0, yb + 0.28, x1 - x0, t, 14, CARDINAL, bold=True, align=PP_ALIGN.CENTER)
    yc = anchor_cards(s, *cols[2], 1.75)
    cost_box(s, *cols[2], yc + 0.12)
    A = S["absorptive_contrast_change"]
    solv = N["water"]["continuum_solvent_max"]
    take_home(s, [("Accept errors below 10% of the shot noise of one tilt, and 10% / ", ""), ("N", "m"),
                  (" for an average of ", ""), ("N", "m")])
    C = N["tilt_series"]
    tri = lambda r: " / ".join(pow10(E[r][b][I200]) for b in BAND_KEYS)              # noqa: E731
    pas = lambda r: " / ".join(f"{E[r][b + '_pass_nm']:.0f}" for b in BAND_KEYS)    # noqa: E731
    M = S["mip_measured"]["value"]
    notes(s, "\n".join([
        f"• Physics, 200 nm, error / shot noise at 20 / 7 / 3 Å: weak phase {tri('r1')}; strong phase {tri('r2')}; "
        f"single scattering {tri('r3')}; multislice {tri('r4')} ({N['provenance']['grid_tag']}); thickest under 10%: "
        f"weak phase {pas('r1')} nm, strong phase {pas('r2')} nm, single scattering {pas('r3')} nm, multislice 800 nm",
        f"• One L40S, 200 nm image, atoms made (forward HPC table): {Hr['rung1_s']:.1f} / {Hr['rung2_s']:.1f} / "
        f"{Hr['rung3_s']:.0f} / {Hr['rung4_s']:.0f} s weak phase to multislice (estimates, about 2×), "
        f"{Hr['rung5_s']:.0f} s absorptive (potential {Hs['potential_s']:.0f} s); making the water about "
        f"{H['water_200nm_s'] / 60:.0f} min on 32 CPU threads; 25 to 800 nm pass {Hf['water_made_s'] / 60:.0f} min, "
        f"{Hf['cached_water_s'] / 60:.0f} min with cached water; absorptive term sets the zero-loss dose; leaving it out "
        f"changes contrast by under {100 * sci_up(A['value']):.1f}% of the shot noise of one tilt to {A['t_max_nm']:.0f} nm "
        f"({100 * A['at_200nm']:.3f}% at 200 nm, ladder summary); "
        "a 3 meV phonon loss passes the energy filter with the zero-loss electrons, so it is not inelastic here",
        f"• Atomic water: continuum water leaves out solvent noise, up to {100 * solv:.0f}% of the shot noise of one "
        "tilt (3 Å, 200 nm, water piece); a random-field surrogate skips making the water (about "
        f"{H['water_200nm_s'] / 60:.0f} min per 200 nm on 32 CPU threads) and draws a slice in {Wt['surrogate_ms']:.1f} ms "
        f"against {Wt['explicit_ms']:.1f} ms for the explicit potential (one L40S); transmission within 0.1%, solvent "
        "noise within 2 to 4% to 200 nm; its border with proteins is untested",
        f"• 20S proteasome at 3 Å ({P['noise_thickness_nm']:.0f} nm noise): united-atom H {pow10(P['ua']['3A'])}, 3 Å map "
        f"{pow10(P['map3']['3A'])}, beads {pow10(P['beads']['3A'])}; build of one on one L40S (protein piece "
        f"estimates from forward's table): all atoms {Bl['all']:.0f} ms, united atoms {Bl['ua']:.0f} ms, map "
        f"{Bl['map3']:.1f} ms, beads {Bl['beads']:.0f} ms; "
        f"stamps, worst of {St['n_directions']} directions: {St['avg100']} for 100 copies, {St['avg10000_20S']} (20S proteasome) "
        f"or {St['avg10000_ribo']} (ribosome) for 10,000",
        f"• Tilt series (tilt piece): {C['n_tilts']} tilts to ±{C['theta_max_deg']:.0f}°, {C['field_nm']:.0f} nm field, "
        f"{C['t_nm']:.0f} nm, one L40S, potential and propagation, atoms already made: "
        f"{C['pix']['0.98']['series_h']:.1f} h at 0.98 Å (20 and 7 Å bands), "
        f"{C['pix']['0.49']['series_h']:.0f} h at 0.49 Å ({C['pix']['0.49']['engine_GB']:.0f} GB), "
        f"{C['pix']['0.244']['series_h']:.0f} h at 0.244 Å ({C['pix']['0.244']['engine_GB']:.0f} GB); making the water "
        f"{C['water_cpu_h']:.1f} h on 32 CPU threads; MIP: water {M['liquid_water_V']} V (Yesibolati 2020), ice {M['vitreous_ice_V']} "
        f"± {M['vitreous_ice_sd_V']} V (Harscher and Lichte 1998); L_in 395 / 435 nm at 15 / 20 eV (Rice 2018)",
    ]))


# ---------------------------------------------------------------- build
def new_slide(prs, layout, title):
    sl = prs.slides.add_slide(layout)
    for ph in list(sl.placeholders):
        if ph.placeholder_format.type != 1:
            ph._element.getparent().remove(ph._element)
    sl.shapes.title.text = title
    tw = text_width_in(title, 44, face="Georgia")
    if tw > 0.95 * 12.8:
        WRAPS.append(f"title too wide: {tw:.2f} in: {title}")
    return sl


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
    op = new_slide(prs, rec.slide_layout, OPENING_TITLE)
    sc = new_slide(prs, rec.slide_layout, SCORING_TITLE)
    sk = new_slide(prs, rec.slide_layout, SKETCH_TITLE)
    ids.insert(0, ids[1])                                      # order: opening, recommendations, scoring, sketch
    slide_opening(op)
    slide_recommendations(rec)
    slide_scoring(sc)
    slide_sketch(sk)
    for sl in prs.slides:                                      # layout rule: content above 6.12 in, take-home below
        for sh in sl.shapes:
            top, bot = sh.top / 914400, (sh.top + sh.height) / 914400
            if sh == sl.shapes.title:
                continue
            if abs(top - TAKE_Y) < 1e-3:
                if bot > TAKE_Y + TAKE_H + 1e-3:
                    WRAPS.append(f"take-home too tall: {sl.shapes.title.text}")
            elif bot > CONTENT_MAX_Y + 1e-3:
                WRAPS.append(f"below {CONTENT_MAX_Y} in ({bot:.2f}): {sl.shapes.title.text}: {sh.name} "
                             f"{sh.text_frame.text[:40] if sh.has_text_frame else ''}")
    if WRAPS:
        raise SystemExit("\n".join(WRAPS))
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
