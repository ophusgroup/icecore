"""Build the golden tests slide from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [vNN]

Keeps slide 12 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx ("Golden Tests for Correctness Validation", title
only) and draws it as general advice for any cryoET digital twin. v18 (from the v17 redesign): one top line (the
10% / N pass line); a three-tier matrix with a grey label at the left of each row (analytic, code against code,
experiment) and two or three of our tests per row, each with its number and source in short phrases; plain boxes,
no colored stripes; the take-home is one plain square-bullet line in the box all pieces share (6.24 in, 0.56 in tall), everything
else above 6.12 in. Text is 14 pt or larger; the build prints the smallest spare widths. Sources, conditions and
our own values are in the notes, as short fragments with no empty lines. Slide 2, the residual water lattice
backup, is still built but no longer used in the deck. Never edits the source deck.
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
FONT_DIR = "/System/Library/Fonts/Supplemental/"
_fonts = {}
WRAPS = []
SPARE = []                                   # (spare width in inches, text) of every checked line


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
            if size < 14:
                WRAPS.append(f"text under 14 pt ({size}): {runs}")
            if wid > w - 0.08 - 0.02:
                WRAPS.append(f"line would wrap ({wid:.2f} in > {w - 0.1:.2f} in): {runs}")
            SPARE.append((w - 0.08 - wid, runs if isinstance(runs, str) else "".join(t for t, _ in runs)))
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
# v18 (orchestrator, from the v17 redesign; Colin: "keep the lessons from 17"): a three-tier matrix, a label at the
# left of each row, two or three of our tests per row with their number and source, short phrases, plain boxes with
# a light grey tint on the labels (no colored stripes), take-home as one plain square-bullet line at 6.24 in.
L = ("L", "mi")
T = ("t", "mi")
N = ("N", "mi")
TOP_Y, TOP_SIZE = 1.0, 18
GRID_Y, GRID_BOTTOM = 1.5, 6.12              # everything but the take-home stays above 6.12 in
TAKE_Y, TAKE_H, TAKE_SIZE = 6.24, 0.56, 20
TOP = [[("Pass line: 10% / ", ""), N, (" of the shot noise of one tilt, ", ""), N, (" particles averaged", "")]]
TAKE = "Compare at the same objective aperture and slit width as the data"
LABEL_FILL = RGBColor(0xF0, 0xF0, 0xF0)
LABEL_SUB = RGBColor(0x40, 0x40, 0x40)


def cards():
    """Rows of (label, sub-label, [(title, [lines])]): two or three of our tests per row, each with its number
    and source (anchors.md). Full citations are in the notes."""
    analytic = ("Analytic", "exact known answers", [
        ("Atomic potential", ["matches Kirkland tables"]),
        ("Flux conservation", ["exit + absorbed = incident"]),
        ("Random water", ["no seeding-lattice spots", "first version kept 14% of", "the lattice amplitude"]),
    ])
    code = ("Code against code", [("must agree to 10% / ", ""), N], [
        ("Second simulator", ["abTEM, same potential"]),
        ("Thinner slices", ["2.5 Å against 0.625 Å"]),
        ("Smaller pixels", ["0.25 Å against 0.05 Å"]),
    ])
    experiment = ("Experiment", "finds missing physics", [
        ("Zero-loss fraction", [[("exp(−", ""), T, (" / ", ""), L, ("), thickness ", ""), T],
                                [L, (": decay length of the zero-loss image", "")],
                                "20 eV slit, 100 µm aperture (14 mrad)",
                                "Rice 2018: 322 ± 6 nm; simulated 344 nm"]),
        ("Mean inner potential", ["liquid water 4.48 ± 0.19 V (2020)", "vitreous ice 3.5 ± 1.2 V (1998)",
                                  "protein: none found"]),
    ])
    return analytic, code, experiment


def text_line(slide, runs, y, size, x=0.35, w=12.6, bold=False):
    """One centred line, no bullet; the build stops if it would wrap."""
    return lines_box(slide, x, y, w, size / 72 * 1.25 + 0.06, [(runs, size, BLACK, bold)], anchor=MSO_ANCHOR.TOP)


def take_home(slide, text):
    """One square-bullet line, no fill, in the box all pieces share: x 0.35, y 6.24, 12.60 x 0.56 in."""
    x, w = 0.35, 12.6
    tb = bullets(slide, [text], size=TAKE_SIZE, x=x, y=TAKE_Y, w=w)
    tb.height = emu(TAKE_H)
    tb.text_frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    tb.text_frame.margin_left = tb.text_frame.margin_right = Inches(0.05)
    tb.text_frame.margin_top = tb.text_frame.margin_bottom = 0
    spare = w - 0.10 - 0.25 - text_width_in(text, TAKE_SIZE)                # margins and the bullet indent
    if spare < 1.0:
        WRAPS.append(f"take-home has only {spare:.2f} in to spare: {text}")
    SPARE.append((spare, text))


def slide_golden(s, V):
    for i, runs in enumerate(TOP):
        text_line(s, runs, TOP_Y + i * TOP_SIZE / 72 * 1.3, TOP_SIZE)
    x_lab, w_lab, gap, right = 0.35, 2.4, 0.12, 13.07
    x_card = x_lab + w_lab + gap
    vgap = 0.12
    h = (GRID_BOTTOM - GRID_Y - 2 * vgap) / 3
    for r, (name, sub, row) in enumerate(cards()):
        y = GRID_Y + r * (h + vgap)
        shape_box(s, x_lab, y, w_lab, h, LABEL_FILL)
        lines_box(s, x_lab, y, w_lab, h, [(name, 16, BLACK, True), (sub, 14, LABEL_SUB, False)])
        n = len(row)
        w_card = (right - x_card - (n - 1) * gap) / n
        for i, (title, lines) in enumerate(row):
            x = x_card + i * (w_card + gap)
            shape_box(s, x, y, w_card, h, WHITE, LINE, line_w=1.0)
            lines_box(s, x, y, w_card, h, [(title, 16, BLACK, True)] + [(ln, 14, INK2, False) for ln in lines])
    take_home(s, TAKE)
    pl = json.loads((TALK / "physics_ladder" / "aperture_loss_vs_angle.json").read_text())

    def lout(mrad):                            # first Born, ice at 0.94 g/cm³ with the scene's water S(q)
        return pl["L_out_nm_interference"][pl["theta_mrad"].index(float(mrad))]

    def l20(mrad):                             # with L_in = 435 nm, Rice's 20 eV slit
        return 1 / (1 / 435 + 1 / lout(mrad))

    assert round(l20(14)) == 344, l20(14)      # the number on the zero-loss card
    notes(s, "\n".join([                      # FEEDBACK.md rules 1 and 16: fragments, no empty lines
        "- Zero-loss fraction inside the objective aperture: L = 322 ± 6 nm, Rice et al., J Struct Biol 204:38 (2018), "
        "Krios, 20 eV slit, 100 µm aperture ≈ 14 mrad (f ≈ 3.5 mm); the simulated 344 nm is a first-Born calculation for pure ice at 0.94 g/cm³ "
        f"(physics ladder): L_out {lout(14) / 1000:.2f} µm at 14 mrad, with L_in 435 nm L = {l20(14):.0f} nm, "
        f"{100 * (l20(14) / 322 - 1):.0f}% above; the 280 nm on the scoring slides is the benchmark cell at 15 eV and "
        "10 mrad; L_in is a model input, not a test",
        "- Mean inner potential: liquid water 4.48 ± 0.19 V, holography in a liquid cell (Yesibolati et al., PRL 2020); "
        "vitreous ice 3.5 ± 1.2 V (Harscher and Lichte 1998), the only ice value; the simulations use 4.22 V for ice, the "
        "liquid value scaled to 0.94 g/cm³ (MIP slide); isolated atoms 8.7% high; none found for any protein, virus, "
        "lipid or nucleic acid",
        "- Pass line as on the scoring slides: a numerical error is the same in every copy, so under 10% / N of the "
        "shot noise of one tilt; exit waves agree with abTEM to 1 × 10⁻³ (24 × 24 × 20 Å, 0.05 Å pixels)",
        "- Analytic: Kirkland, Advanced Computing in Electron Microscopy (2010), one O atom to 2 × 10⁻⁴; exit plus "
        "absorbed within 7 × 10⁻⁵ of the incident flux; also the thin-sample limit and a weak phase grating",
        "- Random water: the first version kept 14% of the seeding-lattice amplitude, a wider jitter left 0.13%; a random "
        "offset per row then brought the lattice spots to 0.1 to 5.3 times the diffuse level in the 25 nm benchmark, so low but not zero",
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
    for sp, t in sorted(SPARE)[:6]:
        print(f"spare {sp:.2f} in: {t}")
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
