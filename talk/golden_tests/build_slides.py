"""Build the golden tests slide from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [vNN]

Keeps slide 12 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx ("Golden Tests for Correctness Validation", title
only) and draws it as general advice for any cryoET digital twin (Colin's reviews of v03 and v04): two lines at
the top define the attenuation length L and the inelastic mean free path L_in with a citation; a grid of checks
(analytic, code against code, experiment) gives each test and what any digital twin should get, with no values
of our own; one take-home line at the bottom. Notes are short fragments with no empty lines. Slide 2, the
residual water lattice backup, is still built but no longer used in the deck. Never edits the source deck.
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_golden_tests_vNN.pptx

Every card line is measured with the Arial font files and the build stops if one would wrap.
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
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "golden_tests"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_golden_tests_{VERSION}.pptx"
SLIDE_NO = 12

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
LINE = RGBColor(0xB4, 0xBC, 0xC6)
CARD = RGBColor(0xF3, 0xF6, 0xF9)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
GREEN = RGBColor(0x00, 0x8A, 0x6C)
ORANGE = RGBColor(0xE0, 0x62, 0x20)
TINT = {1: RGBColor(0xE3, 0xF1, 0xEC), 2: RGBColor(0xE3, 0xF1, 0xEC), 3: RGBColor(0xF0, 0xF0, 0xF0)}

TEXT_Y = 5.72
ALS = json.loads((FIGS / "aperture_loss.json").read_text())        # aperture_loss.py
FONT_DIR = "/System/Library/Fonts/Supplemental/"
_fonts = {}
WRAPS = []


def text_width_in(text, size, bold=False):
    key = (bold, size)
    if key not in _fonts:
        _fonts[key] = ImageFont.truetype(FONT_DIR + ("Arial Bold.ttf" if bold else "Arial.ttf"), int(size * 20))
    return _fonts[key].getlength(text) / 20 / 72


# ---------------------------------------------------------------- helpers
def emu(v):
    return Emu(int(round(v * 914400)))


def shape_box(slide, x0, y0, w, h, fill_rgb, line_rgb=None, dash=False, line_w=1.0, kind=MSO_SHAPE.ROUNDED_RECTANGLE):
    s = slide.shapes.add_shape(kind, emu(x0), emu(y0), emu(w), emu(h))
    if kind == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = 0.08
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
    return s


def add_runs(p, runs, size, color=BLACK, bold=False):
    """runs: str, or list of (text, style); style letters: i italic, b bold, s subscript, p superscript,
    m math symbol (Cambria Math; italic unless also s or p)."""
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
        f.bold = bold or "b" in st
        if "s" in st:
            r._r.get_or_add_rPr().set("baseline", "-25000")
        if "p" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


def runs_width(runs, size, bold):
    if isinstance(runs, str):
        runs = [(runs, "")]
    return sum(text_width_in(t, size * (0.67 if ("p" in st or "s" in st) else 1.0), bold or "b" in st)
               for t, st in runs)


def textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    return tb


def lines_box(slide, x, y, w, h, lines, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, check=True):
    """lines: list of (runs, size, color, bold). Raises if a line would wrap."""
    tb = textbox(slide, x, y, w, h, anchor)
    tf = tb.text_frame
    for i, (runs, size, color, bold) in enumerate(lines):
        if check:
            wid = runs_width(runs, size, bold)
            if wid > w - 0.08 - 0.02:
                WRAPS.append(f"line would wrap ({wid:.2f} in > {w - 0.1:.2f} in): {runs}")
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        add_runs(p, runs, size, color, bold)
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


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def sci(x):
    """1.78e-4 -> runs for '2×10⁻⁴' (one significant figure)."""
    e = math.floor(math.log10(abs(x)))
    m = round(x / 10 ** e)
    if m == 10:
        m, e = 1, e + 1
    return [(f"{m}×10", ""), (f"−{-e}", "p")]


SUPERSCRIPT = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def sci_text(x):
    """1.78e-4 -> '2 × 10⁻⁴' for the speaker notes."""
    e = math.floor(math.log10(abs(x)))
    m = round(x / 10 ** e)
    if m == 10:
        m, e = 1, e + 1
    return f"{m} × 10" + str(e).translate(SUPERSCRIPT)


# ---------------------------------------------------------------- content
# v05 (Colin's review of v04, FEEDBACK.md rules 11 to 20): general advice for any cryoET digital twin, no "ours"
# numbers on the slide, L and L_in defined with a citation at the top, one take-home line at the bottom.
L = ("L", "mi")
LIN = [("L", "mi"), ("in", "s")]               # Arial subscripts, as on the scoring slide (slide 3)
LOUT = [("L", "mi"), ("out", "s")]
CITE_L = "Rice et al. 2018"                 # L (their ALS coefficient) and L_in, J Struct Biol 204:38 (in notes)
TOP_Y, TOP_SIZE = 0.98, 18
GRID_Y = 1.86
TAKE_Y, TAKE_SIZE = 6.26, 20                # one Wingdings-bullet line at the bottom, left aligned (v06 review)
TOP = [
    [("Attenuation length ", ""), L, (": zero-loss intensity inside the objective aperture falls as exp(−", ""),
     ("t", "mi"), ("/", ""), L, (") with thickness ", ""), ("t", "mi")],
    [("1/", ""), L, (" = 1/", "")] + LIN + [(" + 1/", "")] + LOUT + [("; ", "")] + LIN
    + [(" inelastic mean free path, ", "")] + LOUT + [(f" elastic scattering outside the aperture ({CITE_L})", "")],
]
TAKE = "Only measurements find missing physics: compare at the same aperture angle and energy slit"


def cards():
    """Rows of (title, [lines], status): the check, and what any digital twin should get."""
    fq = [("matches tabulated ", ""), ("f", "mi"), ("(", ""), ("q", "mi"), (")", "")]
    analytic = [
        ("Atomic potential", [fq], "test"),
        ("Random water", ["no trace of its seeding lattice", "check its power spectrum"], "test"),
        ("Thin-sample limit", ["multislice = projection"], "test"),
        ("Flux conservation", ["exit + absorbed = incident"], "test"),
    ]
    code = [
        ("Second simulator", ["same potential gives", "the same exit wave"], "test"),
        ("Slice thickness", ["image stops changing", "as slices get thinner"], "test"),
        ("Pixel size", ["image stops changing", "as pixels get smaller"], "test"),
        ("Elastic scattering", ["loss outside the aperture", "= first Born"], "test"),
    ]
    experiment = [
        ("Attenuation length", [[L, (" = 322 ± 6 nm, 20 eV slit", "")], "100 µm aperture ≈ 14 mrad"], "measured"),
        ("Inelastic mean free path", [LIN + [(" = 395 ± 11 nm, 15 eV slit", "")],
                                      LIN + [(" = 435 ± 30 nm, 20 eV slit", "")]], "measured"),
        ("Mean inner potential", ["liquid water 4.48 ± 0.19 V", "isolated atoms 4.87 V, too high"], "off"),
        ("Vitreous ice potential", ["measured once (1998, ±1.2 V)", "remeasure at known thickness"], "open"),
    ]
    return analytic, code, experiment


def text_line(slide, runs, y, size, x=0.35, w=12.6, bold=False):
    """One centred line, no bullet; the build stops if it would wrap."""
    return lines_box(slide, x, y, w, size / 72 * 1.25 + 0.06, [(runs, size, BLACK, bold)], anchor=MSO_ANCHOR.TOP)


def slide_golden(s, V):
    for i, runs in enumerate(TOP):
        text_line(s, runs, TOP_Y + i * TOP_SIZE / 72 * 1.3, TOP_SIZE)
    x_lab, w_lab, x_card, gap = 0.35, 1.95, 2.42, 0.12
    w_card = (13.0 - x_card - 3 * gap) / 4
    h, vgap = 1.3, 0.13
    labels = [("Analytic", "known answers"), ("Code vs code", "finds numerical error"),
              ("Experiment", "finds missing physics")]
    for lev, (row, (name, sub)) in enumerate(zip(cards(), labels), 1):
        y = GRID_Y + (lev - 1) * (h + vgap)
        shape_box(s, x_lab, y, w_lab, h, TINT[lev])
        lines_box(s, x_lab, y, w_lab, h, [(name, 18, BLACK, True), (sub, 13, INK2, False)])
        for i, (title, lines, status) in enumerate(row):
            x = x_card + i * (w_card + gap)
            body = [(ln, 12.5, INK2, False) for ln in lines]
            if status == "test":
                shape_box(s, x, y, w_card, h, CARD, LINE, line_w=1.0)
            elif status == "measured":                       # a measured value to compare with
                shape_box(s, x, y, w_card, h, WHITE, GREY, line_w=1.25)
                body = [(ln, 12.5, BLACK, False) for ln in lines]
            elif status == "off":                            # isolated atoms disagree with the measurement
                shape_box(s, x, y, w_card, h, WHITE, ORANGE, line_w=1.5)
                body = [(lines[0], 12.5, BLACK, False), (lines[1], 12.5, ORANGE, False)]
            else:                                            # no good measurement yet
                shape_box(s, x, y, w_card, h, WHITE, GREY, dash=True, line_w=1.25)
            lines_box(s, x, y, w_card, h, [(title, 15, BLACK, True)] + body)
    bullets(s, [TAKE], size=TAKE_SIZE, y=TAKE_Y)
    ms10, ms14 = ALS["multislice"]["10.0mrad"], ALS["multislice"]["14.1mrad"]
    born10 = ALS["predicted"]["10.0mrad_0.94"]
    notes(s, "\n".join([                      # FEEDBACK.md rules 1 and 16: fragments, no empty lines
        "- L and L_in: Rice et al., J Struct Biol 204:38 (2018), Krios; L = total zero-loss attenuation at 20 eV slit "
        "and 100 µm aperture ≈ 14 mrad (C-TWIN lens, f ≈ 3.5 mm)",
        "- Benchmark: 15 eV slit (L_in 395 nm) and 10 mrad, so not Rice's conditions; other L_in: 317 nm, Malis formula "
        "at 10 mrad (Martynowycz et al., PNAS 2021); 314 nm (Peet et al. 2019) is a total mean free path, not L_in",
        "- Mean inner potential: liquid water, holography, Yesibolati et al., PRL 2020; isolated atoms 4.87 V, 8.7% high; "
        "vitreous ice 3.5 ± 1.2 V (Harscher and Lichte 1998), the only value; no protein value; see MIP slide",
        f"- If asked, our model: L_out {min(ms10['engine_nm']) / 1000:.2f}–{max(ms10['engine_nm']) / 1000:.2f} µm at 10 mrad (independent atoms "
        f"{born10['elastic_outside_independent_nm'] / 1000:.2f} µm, calc 1.14 µm), {min(ms14['engine_nm']) / 1000:.2f}–{max(ms14['engine_nm']) / 1000:.2f} µm "
        f"at 14 mrad; with L_in 435 nm (same 20 eV slit) L = {ms14['with_20eV_slit_nm']:.0f} nm at 14 mrad, "
        f"{100 * (ms14['with_20eV_slit_nm'] / 322 - 1):.0f}% above Rice",
        "- Random water: our first water kept 14% of its seeding lattice, fixed by a random offset per row; "
        "abTEM exit waves within 1 × 10⁻³ of ours",
    ]))


def slide_lattice(s):
    pic = s.shapes.add_picture(str(FIGS / "fig_water_lattice.png"), emu(0), emu(1.12), height=emu(4.5))
    pic.left = int((emu(13.333) - pic.width) / 2)
    bullets(s, [
        "A 0.13% residual of the 3.16 Å seeding grid kept the same phase at every depth",
        "Random offsets of every grid row moved the spots to the diffuse level",
    ])
    notes(s, (
        "The water in our scene is seeded on a grid with 3.16 Å spacing and then relaxed. Each point is the "
        "intensity of a grid reflection over the diffuse level, for the oxygens of a 200 Å footprint, 126 to "
        "505 Å thick. The first water kept 14% of the grid amplitude, about 10⁴ times the diffuse level, and the "
        "scene session found it with a projection check. Spreading the initial jitter over four cells left 0.13% "
        "(measured by the scene session on 6.5 million molecules). That is at the diffuse level in a small box, "
        "but it has the same phase at every depth, so its intensity grows with the number of molecules (orange "
        "line). The forward session found it as spots at 3.16 and 2.24 Å, 30 times the diffuse level, in the "
        "25 nm benchmark lamella (open circle), and the line puts it at several hundred times at 800 nm. A random "
        "offset of every grid row along its own axis gives each reflection a random phase from row to row; "
        "the final water sits at the diffuse level in the small box and at 0.1 to 5.3 times it in the 25 nm "
        "benchmark (blue bar). The spots were outside both resolution bands, so they did not enter the error "
        "grid, but they would have shown in the power spectrum of every thick simulated lamella."))


# ---------------------------------------------------------------- build
def main():
    V = json.loads((FIGS / "golden_values.json").read_text())
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i != SLIDE_NO:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s1 = prs.slides[0]
    assert s1.shapes.title.text == "Golden Tests for Correctness Validation", s1.shapes.title.text
    s2 = prs.slides.add_slide(s1.slide_layout)
    for ph in list(s2.placeholders):
        if ph.placeholder_format.type != 1:
            ph._element.getparent().remove(ph._element)
    s2.shapes.title.text = "Golden Tests: Residual Lattice in the Water"
    slide_golden(s1, V)
    slide_lattice(s2)
    if WRAPS:
        raise SystemExit("\n".join(WRAPS))
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
