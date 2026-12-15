"""Build the sample potential slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py

Keeps slides 3 and 4 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only), adds sketches drawn as native
shapes, the figures from fig_*.py, short text and speaker notes, then adds one backup slide on the mean inner
potential of ice. Never edits the source deck. Output: ../2026_CZI_cryoET/20261215_CZI_cryoET_sample_potential_vNN.pptx
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt
from lxml import etree

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "sample_potential"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_sample_potential_{VERSION}.pptx"

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
DARK = RGBColor(0x3A, 0x3A, 0x3A)
SLAB = RGBColor(0xEE, 0xF1, 0xF4)
SLAB_LINE = RGBColor(0x9A, 0xA5, 0xB1)
OXY = RGBColor(0xC8, 0x3A, 0x32)
CARB = RGBColor(0x5A, 0x5A, 0x5A)
HYD = RGBColor(0xFF, 0xFF, 0xFF)
SHELL = RGBColor(0xA9, 0xC8, 0xEC)
BLUE_L = RGBColor(0x92, 0xBE, 0xF0)        # BLUE at 50% on white, drawn solid so zones do not mix
ORANGE_L = RGBColor(0xF9, 0xB8, 0x97)
GREY_L = RGBColor(0xDD, 0xDD, 0xDD)
RED = RGBColor(0xA5, 0x1C, 0x1C)

FIG_Y, FIG_H = 1.1, 4.45                   # right-hand figure, inches
TEXT_Y = 5.72                               # top of the bullet box


# ---------------------------------------------------------------- helpers
def emu(v):
    return Emu(int(round(v * 914400)))


def set_alpha(shape, alpha):
    clr = shape.fill._xPr.find(qn("a:solidFill"))[0]
    a = etree.SubElement(clr, qn("a:alpha"))
    a.set("val", str(int(alpha * 100000)))


def fill(shape, rgb, alpha=None, line=None, line_w=1.0, dash=False):
    if rgb is None:                          # outline only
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


def poly(slide, pts, rgb, alpha):
    ff = slide.shapes.build_freeform(emu(pts[0][0]), emu(pts[0][1]), scale=1.0)
    ff.add_line_segments([(emu(x), emu(y)) for x, y in pts[1:]], close=True)
    return fill(ff.convert_to_shape(), rgb, alpha)


def rect(slide, x0, y0, x1, y1, rgb, alpha=None, line=None, shape=MSO_SHAPE.RECTANGLE, **kw):
    s = slide.shapes.add_shape(shape, emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0))
    return fill(s, rgb, alpha, line, **kw)


def circle(slide, cx, cy, r, rgb, alpha=None, line=None, **kw):
    return rect(slide, cx - r, cy - r, cx + r, cy + r, rgb, alpha, line, shape=MSO_SHAPE.OVAL, **kw)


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
    """runs: str, or list of (text, style) with style a string of i (italic), b (bold), s (subscript),
    m (Cambria Math, for equations: variables "mi", upright text and subscripts "m" / "ms")."""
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


# equation pieces (Cambria Math): theta_max = lambda / 3 Delta x
DX = [("Δ", "m"), ("x", "mi")]
LAM = [("λ", "mi")]
TMAX = [("θ", "mi"), ("max", "ms")]
QMAX = [("q", "mi"), ("max", "ms")]
FF = [("k", "mi")]   # fraction of Nyquist kept (k, not f: f is the scattering factor)
TMAX_EQ = TMAX + [(" = ", "m")] + FF + LAM + [(" / (2", "m")] + DX + [(")", "m")]
LAM_300 = 0.019687                          # A, 300 kV


def label(slide, x, y, w, h, runs, size=16, color=BLACK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = textbox(slide, x, y, w, h, align, anchor)
    add_runs(tb.text_frame.paragraphs[0], runs, size, color)
    return tb


def bullets(slide, items, size=20, x=0.35, y=TEXT_Y, w=12.6, h=None):
    tb = textbox(slide, x, y, w, h if h is not None else 0.47 * len(items) + 0.1)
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


def lines(slide, items, size=20, x=0.35, y=1.05, w=12.6, color=BLACK, dy=0.42):
    """Plain sentences, no bullets, one per line (rule 12)."""
    for i, runs in enumerate(items):
        label(slide, x, y + i * dy, w, dy, runs, size, color)


def take_home(slide, items, size=20, y=6.24, h=0.56):
    """The take-home line at the bottom (rule 11), with the deck's Wingdings square bullet, not bold, left.
    Deck rule (CONVENTIONS.md): one line, box top 6.24 in, height 0.56 in, clear of the logo at 6.97 in;
    everything else above 6.12 in (check_layout.py)."""
    assert len(items) == 1
    bullets(slide, items, size, y=y, h=h)


def picture(slide, name, x=None, y=FIG_Y, h=FIG_H, right=13.05):
    """Place a figure at height h; with x None its right edge sits at `right` inches."""
    pic = slide.shapes.add_picture(str(FIGS / name), emu(0), emu(y), height=emu(h))
    pic.left = emu(x) if x is not None else Emu(int(right * 914400) - pic.width)
    return pic


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def legend_row(slide, x, y, rgb, alpha, runs, size=16):
    rect(slide, x, y + 0.06, x + 0.22, y + 0.28, rgb, alpha)
    label(slide, x + 0.3, y, 6.0, 0.34, runs, size)


# ---------------------------------------------------------------- slides
def zones_sketch(s, k=1.0, ox=0.6, oy=1.2, size=16):
    """Side view (beam down): beam, sample slices, the scattering zones and the objective aperture.

    Drawn in slide-1 inches and mapped by x -> ox + k (x - 0.6), y -> oy + k (y - 1.2).
    """
    X = lambda x: ox + k * (x - 0.6)          # noqa: E731
    Y = lambda y: oy + k * (y - 1.2)          # noqa: E731
    x0 = 2.75
    # incident beam, sample with potential slices
    rect(s, X(x0 - 0.45), Y(1.2), X(x0 + 0.45), Y(1.95), BLUE, 0.22)
    label(s, X(x0 + 0.55), Y(1.3), 1.6, 0.4, "300 kV", size, INK2)
    rect(s, X(0.6), Y(1.95), X(4.9), Y(2.65), SLAB, None, SLAB_LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.25)
    for yy in (2.125, 2.3, 2.475):
        line(s, X(0.75), Y(yy), X(4.75), Y(yy), SLAB_LINE, 1.0, dash=True)
    label(s, X(5.0), Y(2.08), 2.0, 0.45, "potential slices", size, INK2)
    # scattering out of the sample, to the objective aperture plane
    ya, wb, wa, wo, yp = 2.65, 0.42, 0.85, 1.6, 4.45
    for sgn in (-1, 1):
        poly(s, [(X(x0), Y(ya)), (X(x0 + sgn * wo), Y(yp)), (X(x0 + sgn * wa), Y(yp))], GREY, 0.30)
        poly(s, [(X(x0), Y(ya)), (X(x0 + sgn * wa), Y(yp)), (X(x0 + sgn * wb), Y(yp))], ORANGE, 0.50)
    poly(s, [(X(x0), Y(ya)), (X(x0 - wb), Y(yp)), (X(x0 + wb), Y(yp))], BLUE, 0.50)
    rect(s, X(x0 - 2.0), Y(yp), X(x0 - wa), Y(yp + 0.1), DARK)
    rect(s, X(x0 + wa), Y(yp), X(x0 + 2.0), Y(yp + 0.1), DARK)
    label(s, X(5.0), Y(yp - 0.2), 2.0, 0.45, "objective aperture", size, INK2)
    # zones
    y, dy = Y(4.45) + 0.23, 0.32 * size / 16
    legend_row(s, ox, y, BLUE, 0.5, [("Inside the band limit ", "")] + TMAX + [(": kept in the multislice wave", "")],
               size)
    legend_row(s, ox, y + dy, ORANGE, 0.5, TMAX + [(" to the aperture: absorbed, added back blurred", "")],
               size)
    legend_row(s, ox, y + 2 * dy, GREY, 0.3, "Outside the 10 mrad aperture: absorbed and blocked", size)


def leader(s, x0, y0, x1, y1, rgb=INK2):
    line(s, x0, y0, x1, y1, rgb, 1.0)


def kplane_pixels(s, cx, cy, h, size=16):
    """In-plane scattering (kx, ky) for 0.25 A pixels at 300 kV, to scale, with the band-limit masks in use.

    Square: everything the pixels hold, up to Nyquist 1/(2 dx) (k = 1, no band limit: Parakeet default).
    Disk: round mask at k = 2/3 (abTEM, Kirkland). Dashed square: square mask at k = 1/2 (PRISM, Prismatic).
    Ring: the 10 mrad objective aperture."""
    dx = 0.25
    t_nyq = 1e3 * LAM_300 / (2 * dx)        # mrad at the square's edge
    r_bl = (2 / 3) * h
    hp = 0.5 * h
    r_ap = 10.0 / t_nyq * h
    rect(s, cx - h, cy - h, cx + h, cy + h, SLAB, None, SLAB_LINE, line_w=1.5)
    circle(s, cx, cy, r_bl, BLUE_L, None, BLUE, line_w=1.5)
    rect(s, cx - hp, cy - hp, cx + hp, cy + hp, None, None, DARK, line_w=1.75, dash=True)
    circle(s, cx, cy, r_ap, None, None, DARK, line_w=2.5)
    line(s, cx - h - 0.15, cy, cx + h + 0.15, cy, INK2, 0.75)
    line(s, cx, cy - h - 0.15, cx, cy + h + 0.15, INK2, 0.75)
    label(s, cx + h + 0.12, cy - 0.2, 0.6, 0.4, [("q", "mi"), ("x", "ms")], size, INK2)
    label(s, cx - 0.3, cy - h - 0.55, 0.6, 0.4, [("q", "mi"), ("y", "ms")], size, INK2)
    xl = cx + h + 0.55
    yd = -0.6
    rows = (
        (cx + h, cy - h + 0.18, cy - h + 0.18, FF + [(" = 1, no limit (Parakeet default)", "")]),
        (cx + math.sqrt(r_bl ** 2 - yd ** 2), cy + yd, cy + yd, FF + [(" = 2/3, round (abTEM, Kirkland)", "")]),
        (cx + hp, cy + 0.15, cy + 0.15, FF + [(" = 1/2, square (PRISM)", "")]),
        (cx + r_ap * 0.7071, cy + r_ap * 0.7071, cy + h - 0.3, [("Objective aperture, 10 mrad", "")]),
    )
    for x_at, y_at, y, runs in rows:
        line(s, x_at, y_at, xl - 0.08, y, INK2, 1.0)
        label(s, xl, y - 0.19, 4.0, 0.4, runs, size)
    label(s, cx - h - 0.1, cy + h + 0.12, 6.0, 0.34,
          [("0.25 Å pixels, 300 kV, to scale: ", "")] + TMAX +
          [(f" = {t_nyq:.0f}, {(2 / 3) * t_nyq:.0f}, {0.5 * t_nyq:.0f} mrad for ", "")] + FF +
          [(" = 1, 2/3, 1/2", "")], 13, INK2)


def kplane_zones(s, cx, cy, h, size=15):
    """In-plane scattering (qx, qy) for 0.98 A pixels, to scale, with the three zones of the coarse-pixel model."""
    dx = 1000.0 / 1024
    t_nyq = 1e3 * LAM_300 / (2 * dx)
    r_bl = (2 / 3) * h
    r_ap = 10.0 / t_nyq * h
    circle(s, cx, cy, 1.38 * h, GREY_L)
    circle(s, cx, cy, r_ap, ORANGE_L)
    circle(s, cx, cy, r_bl, BLUE_L)
    rect(s, cx - h, cy - h, cx + h, cy + h, None, None, SLAB_LINE, line_w=1.5)
    circle(s, cx, cy, r_ap, None, None, DARK, line_w=2.5)
    line(s, cx - 1.38 * h - 0.1, cy, cx + 1.38 * h + 0.1, cy, INK2, 0.75)
    line(s, cx, cy - 1.38 * h - 0.1, cx, cy + 1.38 * h + 0.1, INK2, 0.75)
    label(s, cx + 1.38 * h + 0.05, cy - 0.2, 0.6, 0.4, [("q", "mi"), ("x", "ms")], size, INK2)
    label(s, cx + 0.05, cy - 1.38 * h - 0.25, 0.6, 0.4, [("q", "mi"), ("y", "ms")], size, INK2)
    xl = cx + 1.38 * h + 0.3
    line(s, cx + h, cy - h, xl - 0.06, cy - 1.15 * h, INK2, 1.0)
    label(s, xl, cy - 1.15 * h - 0.32, 1.9, 0.6, "1 Å pixels\n(to scale)", 14, INK2)
    line(s, cx + 0.7071 * r_ap, cy + 0.7071 * r_ap, xl - 0.06, cy + 1.1 * h, INK2, 1.0)
    label(s, xl, cy + 1.1 * h - 0.32, 1.9, 0.6, "10 mrad\naperture", 14, INK2)
    return cy + 1.38 * h


def slide_potential(s):
    """Atomic potentials and pixel size: the band limit in the (kx, ky) plane, and what it removes."""
    lines(s, [
        [("The band limit is ", "")] + TMAX_EQ + [(" for pixel size ", "")] + DX + [(", fraction ", "")] + FF +
        [(" of Nyquist kept, ", "")] + LAM + [(" = 0.02 Å", "")],
        FF + [(" = 2/3 keeps aliasing out of the band (Orszag 1971); weak objects alias at second order", "")],
    ])
    kplane_pixels(s, cx=1.85, cy=4.0, h=1.45)
    picture(s, "fig_bandlimit.png", y=2.05, h=4.0)
    take_home(s, [TAKE_HOME_8])
    notes(s, NOTES_8)


TAKE_HOME_8 = [("0.35 Å at ", "")] + FF + [(" = 0.95 matches 0.25 Å at 2/3: half the time, within 0.01% of one "
                                                  "tilt’s shot noise", "")]
NOTES_8 = (
    "- Take-home: 0.35 Å at k = 0.95 and 0.25 Å at k = 2/3 both band-limit at θmax = 27 mrad, so the coarser grid gives the same physics on 2880² instead of 4096²; k alone at a fixed pixel size changes neither grid nor time\n- θmax = kλ/(2Δx), k = fraction of Nyquist kept: k = 2/3 round with a cosine taper (abTEM, Kirkland's book); "
    "k = 1/2 square (PRISM, Prismatic: S-matrix 4× smaller, Ophus 2017); k = 1, no band limit (Parakeet default; MULTEM band-limits as an option)\n"
    "- Why 2/3: the transmission step multiplies the wave by exp(iσV); wrapped products land at |q| ≥ (1 − k)/Δx, "
    "outside the kept band for k ≤ 2/3 (Orszag 1971); no published study relaxes k toward 1\n"
    "- k = 2/3 is conservative. Test on one L40S, cell, rung 4, 25 to 200 nm, against the 0.24 Å k = 2/3 reference "
    "(cell1000mip_rowc): at θmax = 27 mrad, k = 0.95 with 0.35 Å pixels (2880² against 4096²) takes 15.5 against "
    "30.5 s of GPU time; error at most 0.008% of the shot noise of one tilt, near the 0.003% of rerunning the "
    "reference grid; k = 0.79 (3456²) takes 23.6 s, 0.004%\n"
    "- At θmax = 13 mrad (0.49 Å, k = 2/3 against 0.69 Å, k = 0.95): 8.7 against 6.7 s, since building the "
    "potential dominates; error at 200 nm 0.46% against 0.49% (20 Å shapes) and 0.66% against 0.74% (3 Å side chains) of the shot "
    "noise of one tilt, both set by the band limit\n"
    "- At 1 Å pixels θmax is 4.9, 6.6, 9.8 mrad for k = 1/2, 2/3, 1; reaching the 10 mrad aperture needs "
    "Δx ≤ 0.66 Å at k = 2/3\n"
    "- Plot: elastic cross-section beyond θmax over the total, first Born, Kirkland isolated atoms, k = 2/3; "
    "O loses 5%, 16%, 44% at 0.125, 0.25, 0.5 Å")


def molecule(s, cx, cy, heavy_rgb, r_heavy, r_h, bond, angles, united):
    if united:
        circle(s, cx, cy, bond, SHELL, 0.45, SLAB_LINE, line_w=1.25, dash=True)
    else:
        for a in angles:
            t = math.radians(a)
            hx, hy = cx + bond * math.cos(t), cy + bond * math.sin(t)
            line(s, cx, cy, hx, hy, SLAB_LINE, 2.0)
    if not united:
        for a in angles:
            t = math.radians(a)
            circle(s, cx + bond * math.cos(t), cy + bond * math.sin(t), r_h, HYD, None, CARB, line_w=1.25)
    circle(s, cx, cy, r_heavy, heavy_rgb, None, None)


def united_eq(heavy, n, bond):
    """Orientation-averaged united atom: f_X(q) + n f_H(q) sinc(2 pi q r_XH), in Cambria Math."""
    return [("f", "mi"), (heavy, "ms"), ("(", "m"), ("q", "mi"), (f") + {n}", "m"), ("f", "mi"), ("H", "ms"),
            ("(", "m"), ("q", "mi"), (") sinc(2π", "m"), ("q", "mi"), ("r", "mi"), (bond, "ms"), (")", "m")]


def slide_hydrogen(s):
    """Explicit or united-atom hydrogen: sketches in a row, then error, compute per slice and potential build."""
    k = 0.8                                  # molecule scale
    yr = 2.0                                 # row centre
    pairs = ((0.95, "H₂O", OXY, (90 - 52.25, 90 + 52.25)), (4.95, "CH₃", CARB, (-90, 30, 150)))
    for x0, name, rgb, angles in pairs:
        xe, xu = x0 + 0.95, x0 + 2.45
        label(s, x0 - 0.75, yr - 0.2, 0.9, 0.4, name, 18, INK2)
        molecule(s, xe, yr, rgb, 0.3 * k, 0.17 * k, 0.62 * k, angles, False)
        molecule(s, xu, yr, rgb, 0.3 * k, 0.17 * k, 0.62 * k, (), True)
        arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, emu(xe + 0.47), emu(yr - 0.11), emu(0.5), emu(0.22))
        fill(arrow, GREY)
        label(s, xe - 0.8, 1.02, 1.6, 0.34, "explicit", 15, INK2, PP_ALIGN.CENTER)
        label(s, xu - 0.8, 1.02, 1.6, 0.34, "united atom", 15, INK2, PP_ALIGN.CENTER)
    label(s, 8.35, 1.38, 4.9, 0.4, united_eq("O", 2, "OH"), 18)
    label(s, 8.35, 1.86, 4.9, 0.4, united_eq("C", 3, "CH"), 18)
    label(s, 8.35, 2.34, 4.9, 0.32, [("f", "mi"), (": scattering factor,  ", ""), ("q", "mi"),
                                     (": spatial frequency,  ", ""), ("r", "mi"), (": bond length", "")], 13, INK2)
    label(s, 0.3, 2.47, 4.5, 0.3, "united atom: H merged into its heavy atom", 13, INK2)
    pic = picture(s, "fig_hydrogen.png", y=2.78, h=3.3)
    pic.left = emu((13.333 - pic.width / 914400) / 2)
    take_home(s, ["Explicit H: 17% more GPU time; keep it for averages"])
    notes(s, (
        "- United atom: orientation-averaged f_X(q) + n f_H(q) sinc(2π q r_XH); a PDB model then needs only the "
        "hydrogen count per heavy atom\n"
        "- Error: water alone and proteins and RNA alone, cut from cell1000 (25 and 100 nm), bonding-corrected rerun "
        "on the L40S; 0.244 Å pixels, 2.5 Å slices, 3 µm underfocus at the lamella mid-plane, 10 mrad; worst is "
        "water, 100 nm, 3 Å band, 1.3% of the shot noise of one tilt (3 e/Å²)\n"
        "- Right chart: whole cell, 100 nm lamella, 4096², per 2.5 Å slice, one L40S, estimate from two runs: "
        "potential of water 7.9 against 3.3 ms and of proteins and RNA 16.4 against 16.2 ms (hydrogen_study_mip, "
        "built apart), plus a 9.2 ms transmission and propagation step: 33.5 against 28.7 ms, 17% more; against "
        "the full 43 ms slice with atom binning, 13% (forward hpc_times.json). Not timed as one run\n"
        "- Water gains most from united atoms (2.7× fewer atoms); proteins and RNA barely, since one FFT per "
        "species sets their cost\n"
        "- Averages: the pass line for N particles is 10% / N of the shot noise of one tilt; united atoms exceed it "
        "for N = 10,000 (protein slide), so keep explicit H\n"
        "- Building the potential is about 70% of each multislice slice on the L40S (estimate) and nearly all of "
        "a projection"))


def slide_mip(s):
    """Backup: mean inner potential of vitreous ice."""
    picture(s, "fig_mip.png", x=2.35, y=1.1, h=4.5)
    bullets(s, [
        "The only vitreous ice measurement, 3.5 ± 1.2 V, cannot tell these values apart",
        "Liquid water measures 8% below isolated atoms (Yesibolati et al., PRL 2020)",
    ])
    notes(s, (
        "All values are scaled to 0.94 g/cm³ with the mean inner potential proportional to density. Isolated "
        "Kirkland atoms give 4.59 V for ice and 7.9 V for protein at 1.35 g/cm³, so protein minus ice is 3.3 V.\n\n"
        "The only measurement on vitreous ice is 3.5 ± 1.2 V (Harscher and Lichte, ICEM-14, 1998), from the phase "
        "shift through polystyrene spheres embedded in the ice. Yesibolati et al. note that it may include charging, "
        "thermal expansion and recrystallization errors. The best measurement is on liquid water, 4.48 ± 0.19 V by "
        "liquid-cell electron holography (Yesibolati et al., PRL 124, 065502, 2020), 8% below the isolated-atom "
        "value of 4.87 V at the same density. They match it to a DFT value of 4.32 ± 0.20 V that includes nuclear "
        "core and surface dipole terms (Remsing et al., JPCL 2014). Older DFT values of 3.1 to 3.8 V (Kathmann et "
        "al. 2008 and 2009; Leung 2010) and the 3.6 V used in cryoEM simulation (Shang and Sigworth, JSB 2012) are "
        "lower. If both protein and ice are 8% below isolated atoms, protein to ice contrast also drops by 8%."))


LOSS_025 = {50: 1.2, 200: 5.2, 800: 22}     # % removed by the absorptive term at 0.244 A (cell1000mip_rowc, seed 1)
TAKE_HOME_9 = "With the add-back, 1 Å pixels are good enough for 20/7 Å structures to 800 nm"
SPEEDUP_9 = 5.6                             # GPU time, 0.244 A / 0.98 A with add-back (coarse_pixel_mip_timing, L40S)


def slide_coarse(s):
    """Coarse pixels with the add-back of absorbed electrons, against the shot noise of one tilt."""
    l50, l200, l800 = (LOSS_025[t] for t in (50, 200, 800))
    lines(s, [
        [(f"0.25 Å pixels absorb {l50:g}, {l200:g}, {l800:g}% of the e⁻ at 50, 200, 800 nm: those past ", "")] + TMAX +
        [(" = 26 mrad", "")],
        [("The aperture blocks them anyway; coarser pixels bring ", "")] + TMAX_EQ + [(" below 10 mrad", "")],
    ])
    y_end = kplane_zones(s, cx=2.0, cy=3.6, h=0.95)
    y, dy = y_end + 0.12, 0.33
    legend_row(s, 0.45, y, BLUE_L, None, [("Inside ", "")] + TMAX + [(": kept in the multislice wave", "")], 14)
    legend_row(s, 0.45, y + dy, ORANGE_L, None, TMAX + [(" to 10 mrad: absorbed, added back blurred", "")], 14)
    legend_row(s, 0.45, y + 2 * dy, GREY_L, None, "Outside the aperture: absorbed and blocked", 14)
    picture(s, "fig_coarse_pixel.png", y=2.0, h=4.0)
    take_home(s, [TAKE_HOME_9 + (f", {SPEEDUP_9:g}× faster" if SPEEDUP_9 else "")])
    notes(s, NOTES_9)


NOTES_9 = (
    "- Take-home: 20 Å shapes and 7 Å helices and sheets pass the 10% line at 1 Å pixels up to 800 nm; 5.6× less GPU "
    "time than 0.25 Å pixels, one L40S, six lamellae of 25 to 800 nm; 3 Å side chains need finer pixels\n"
    "- Lost at 0.25 Å: scattered past θmax = 26 mrad (26.9 on the 0.244 Å grid), outside the aperture anyway; with energy losses as well "
    "(absorptive multislice), 91% are gone at 800 nm and the zero-loss image keeps 5.7%\n"
    "- θmax = kλ/(2Δx) with k = 2/3: 10 mrad at Δx = 0.66 Å; 1 Å pixels keep 6.7 mrad, so they cannot reach the 3 Å band\n"
    "- Add-back: absorbed intensity binned by depth; the part inside the aperture is added as an incoherent "
    "background, blurred by the defocus at that depth; it does not scatter again\n"
    "- Largest error at 400 nm: 0.98 Å pixels 7.6% (20 Å shapes) and 7.5% (7 Å helices) of the shot noise of one tilt with the add-back, "
    "10.2% and 8.5% absorption only; 1.95 Å fails at 400 nm (11.4% with the add-back), passes to about 330 nm\n"
    "- Left plot, missing points: the band lies past the grid's band limit (0.98 Å pixels reach 3.0 Å, 1.95 Å "
    "reach 6.0 Å)\n"
    "- Right plot, mean intensity against rung 4 of the 0.25 Å reference at 800 nm: no absorption is too bright "
    "because band-limited multislice has no scattering past θmax, so e⁻ that should leave the aperture stay in; "
    "absorption only is too dark because it also removes θmax to 10 mrad, which passes the aperture; the add-back "
    "returns that part, blurred\n"
    "- Mean intensity at 800 nm, 0.98 / 1.95 Å: +95% / +100% without absorption, −29% / −45% absorption only, "
    "−8.2% / −9.2% with the add-back; at 200 nm, 0.98 Å: +19%, −7.8%, −1.8%; 0.49 Å (θmax 13 mrad, past the "
    "aperture): +67% without absorption, −4.0% with it\n"
    "- GPU time for the 25-800 nm stack, one L40S, each pixel size alone (nvidia-smi: no other process): 123 s at "
    "0.24 Å, 37 s at 0.49 Å, 22 s at 0.98 Å with the add-back, 20 s at 1.95 Å; repeats within 0.2%; coarse grids are "
    "potential-bound (19 of 22 s), and reading the scene on the CPU then takes longer than the GPU\n"
    "- \"Physics: Slice and Pixel Size Convergence\" gives 3.7× for 0.25 to 1 Å pixels: also L40S, but one 200 nm image of water only, 1024 Å field, "
    "potential, transmission and propagation (13.9 against 3.8 s); the cell adds protein and RNA species, which "
    "cost more at 0.25 Å, and here the count is all six lamellae with images and the add-back\n"
    "- Reference: multislice at 0.24 Å, same water (bonding-corrected, L40S); 3 µm underfocus at the lamella "
    "mid-plane, 10 mrad; shot noise of one tilt, 3 e/Å², zero-loss")


# ---------------------------------------------------------------- v07: potential models, bonding and charges
def polyline(slide, pts, rgb, w=2.0, dash=False):
    ff = slide.shapes.build_freeform(emu(pts[0][0]), emu(pts[0][1]), scale=1.0)
    ff.add_line_segments([(emu(x), emu(y)) for x, y in pts[1:]], close=False)
    shp = ff.convert_to_shape()
    shp.fill.background()
    shp.line.color.rgb = rgb
    shp.line.width = Pt(w)
    if dash:
        shp.line.dash_style = MSO_LINE.DASH
    shp.shadow.inherit = False
    return shp


GREEN = RGBColor(0x00, 0xA8, 0x84)
PURPLE = RGBColor(0x6A, 0x4C, 0xE2)
ROW_C = (2.24, 3.30, 4.36, 5.42)            # row centres, shared with fig_projection.py
SK = 0.74                                   # size of one sketch, inches


def mix(rgb, a):
    """rgb at opacity a on white, as a solid color."""
    return RGBColor(*(int(round(255 + a * (c - 255))) for c in rgb))


def cross(g, x, y, r=0.055, rgb=BLACK, w=1.75):
    line(g, x - r, y, x + r, y, rgb, w)
    line(g, x, y - r, x, y + r, rgb, w)


def pixel_grid(g, x, y, n):
    """White square of n x n pixels with its top left corner at (x, y)."""
    rect(g, x, y, x + SK, y + SK, RGBColor(255, 255, 255), None, SLAB_LINE, line_w=1.0)
    for k in range(1, n):
        line(g, x + k * SK / n, y, x + k * SK / n, y + SK, SLAB_LINE, 0.5)
        line(g, x, y + k * SK / n, x + SK, y + k * SK / n, SLAB_LINE, 0.5)


def pixel_blob(g, x, y, n, atoms, rgb, peak=1.0, width=0.11):
    """Pixels shaded by the sum of one blurred peak per atom, atoms in inches from the corner."""
    p = SK / n
    for i in range(n):
        for j in range(n):
            v = sum(math.exp(-((i + 0.5) * p - ax) ** 2 / width ** 2 - ((j + 0.5) * p - ay) ** 2 / width ** 2)
                    for ax, ay in atoms)
            if v * peak > 0.04:
                rect(g, x + i * p, y + j * p, x + (i + 1) * p, y + (j + 1) * p, mix(rgb, min(v * peak, 1.0)))


def arrow(g, x, y, w=0.2):
    a = g.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, emu(x), emu(y - 0.07), emu(w), emu(0.14))
    fill(a, GREY)


def beam_panel(s, g, x, yc, rgb, share):
    """Three slices from the side (beam down), tinted by the share of the atom's potential each one gets, with the
    potential V(z) of one atom, centred in the middle slice just below its upper face. The curve goes on the slide
    itself: drawn inside the group it rendered as a dot (Quick Look)."""
    y0, hs, w = yc - SK / 2, SK / 3, SK
    for k, a in enumerate(share):
        rect(g, x, y0 + k * hs, x + w, y0 + (k + 1) * hs, mix(rgb, a) if a else SLAB)
    for k in range(4):
        line(g, x, y0 + k * hs, x + w, y0 + k * hs, SLAB_LINE, 1.25)
    za, b = y0 + hs + 0.09 * SK / 0.88, 0.1 * SK / 0.88
    zz = [y0 + SK * i / 80 for i in range(81)]
    polyline(s, [(x + 0.1 * SK / 0.88 + 0.62 * SK / 0.88 / (1 + ((z - za) / b) ** 2), z) for z in zz], BLACK, 2.0)


def slide_iam(s):
    """Four ways to build one slice's potential: stamped 2D lookup table, 2D projection by FFT, 2D integration per atom,
    3D integration. One row each: sketch in the plane, sketch along the beam, and the chart's row at the same height."""
    textbox_line = [("2D methods put each whole atom into one slice, 3D integration splits it in depth", "")]
    lines(s, [textbox_line])
    xs = (2.45, 3.63, 4.81)                  # the three sketches in the plane
    xb = 6.02
    label(s, xs[0], 1.50, 3.1, 0.28, "in the plane of the slice", 13, INK2, PP_ALIGN.CENTER)
    label(s, xb - 0.36, 1.50, SK + 0.72, 0.28, "along the beam", 13, INK2, PP_ALIGN.CENTER)
    f_q = [("f", "mi"), ("(", "m"), ("q", "mi"), (")", "m")]
    v_r = [("V", "mi"), ("(", "m"), ("r", "mi"), (")", "m")]
    rows = (
        (BLUE, "2D lookup table", ("patch per element, at", "5 × 5 sub-pixel shifts", "(0.2 pixel steps)"),
         ("atom in its pixel", "nearest shift", "patch added"), "one slice"),
        (GREEN, "2D FFT", ("one FFT per element", "exact atom position", "used in the benchmark"),
         ("atoms as points", [("FFT, × ", "")] + f_q, "potential"), "one slice"),
        (PURPLE, "2D integration", ("per atom, per pixel", "exact atom position", "no FFT"),
         ([("distance ", ""), ("r", "mi")], [("projected ", "")] + v_r, "added per pixel"), "one slice"),
        (ORANGE, "3D integration", ("per atom, per pixel,", "per slice", "abTEM: “finite”"),
         ("slice 1", "slice 2", "slice 3"), "all slices it reaches"),
    )
    groups = []
    for (rgb, name, sub, cap, depth), yc in zip(rows, ROW_C):
        label(s, 0.35, yc - 0.42, 2.1, 0.34, [(name, "b")], 17, rgb)
        for k, t in enumerate(sub):
            label(s, 0.35, yc - 0.09 + 0.20 * k, 2.1, 0.26, t, 12, INK2)
        for x, t in zip(xs, cap):
            label(s, x - 0.36, yc + SK / 2, SK + 0.72, 0.25, t, 12, INK2, PP_ALIGN.CENTER)
        label(s, xb - 0.50, yc + SK / 2, SK + 1.00, 0.25, depth, 12, INK2, PP_ALIGN.CENTER)
        groups.append(s.shapes.add_group_shape())
    g1, g2, gi, g3 = (type("G", (), dict(shapes=g.shapes))() for g in groups)
    # 1: the atom's place inside its pixel picks one of 5 x 5 precomputed patches
    y0 = ROW_C[0] - SK / 2
    n, p = 3, SK / 3
    pixel_grid(g1, xs[0], y0, n)
    sx, sy = 3, 1                            # the picked shift, 0 to 4
    q = p / 5
    rect(g1, xs[0] + p + sx * q, y0 + p + sy * q, xs[0] + p + (sx + 1) * q, y0 + p + (sy + 1) * q, BLUE_L)
    for k in range(1, 5):
        line(g1, xs[0] + p + k * q, y0 + p, xs[0] + p + k * q, y0 + 2 * p, SLAB_LINE, 0.5)
        line(g1, xs[0] + p, y0 + p + k * q, xs[0] + 2 * p, y0 + p + k * q, SLAB_LINE, 0.5)
    cross(g1, xs[0] + p + (sx + 0.6) * q, y0 + p + (sy + 0.4) * q)
    t = SK / 5
    rect(g1, xs[1], y0, xs[1] + SK, y0 + SK, RGBColor(255, 255, 255), None, SLAB_LINE, line_w=1.0)
    for i in range(5):
        for j in range(5):
            cx, cy = xs[1] + (i + 0.5) * t + 0.019 * (i - 2), y0 + (j + 0.5) * t + 0.019 * (j - 2)
            circle(g1, cx, cy, 0.034, mix(BLUE, 0.4))
            circle(g1, cx, cy, 0.017, BLUE)
    for k in range(1, 5):
        line(g1, xs[1] + k * t, y0, xs[1] + k * t, y0 + SK, SLAB_LINE, 0.5)
        line(g1, xs[1], y0 + k * t, xs[1] + SK, y0 + k * t, SLAB_LINE, 0.5)
    rect(g1, xs[1] + sx * t, y0 + sy * t, xs[1] + (sx + 1) * t, y0 + (sy + 1) * t, None, None, BLACK, line_w=2.0)
    f = SK / 0.88                            # the sketches were drawn for 0.88 in squares
    at = [(0.5 * SK + 0.03 * f, 0.5 * SK - 0.02 * f)]
    pixel_grid(g1, xs[2], y0, 9)
    pixel_blob(g1, xs[2], y0, 9, at, BLUE, width=0.17 * f)
    beam_panel(s, g1, xb, ROW_C[0], BLUE, (0, 0.75, 0))
    # 2: points, FFT times the scattering factor, potential
    y0 = ROW_C[1] - SK / 2
    pts = [(0.2 * f, 0.25 * f), (0.62 * f, 0.2 * f), (0.45 * f, 0.6 * f), (0.72 * f, 0.68 * f)]
    pixel_grid(g2, xs[0], y0, 9)
    for ax, ay in pts:
        cross(g2, xs[0] + ax, y0 + ay)
    rect(g2, xs[1], y0, xs[1] + SK, y0 + SK, RGBColor(255, 255, 255), None, SLAB_LINE, line_w=1.0)
    for r, a in ((0.42, 0.15), (0.31, 0.35), (0.2, 0.6), (0.1, 0.95)):
        circle(g2, xs[1] + SK / 2, y0 + SK / 2, r * f, mix(GREEN, a))
    pixel_grid(g2, xs[2], y0, 9)
    pixel_blob(g2, xs[2], y0, 9, pts, GREEN, width=0.13 * f)
    beam_panel(s, g2, xb, ROW_C[1], GREEN, (0, 0.75, 0))
    # 3: distance from the atom to each pixel, the projected profile at that distance, added to the pixel
    y0 = ROW_C[2] - SK / 2
    pixel_grid(gi, xs[0], y0, 9)
    ax, ay = xs[0] + at[0][0], y0 + at[0][1]
    c = SK / 9
    for i, j in ((7, 1), (7, 4), (6, 7), (2, 7), (1, 3), (3, 1)):
        px, py = xs[0] + (i + 0.5) * c, y0 + (j + 0.5) * c
        rect(gi, px - c / 2, py - c / 2, px + c / 2, py + c / 2, mix(PURPLE, 0.45))
        line(gi, ax, ay, px, py, PURPLE, 1.0)
    cross(gi, ax, ay)
    rect(gi, xs[1], y0, xs[1] + SK, y0 + SK, RGBColor(255, 255, 255), None, SLAB_LINE, line_w=1.0)
    prof = [(u, math.exp(-u / 0.16)) for u in (k / 40 for k in range(41))]
    polyline(s, [(xs[1] + 0.06 + (SK - 0.12) * u, y0 + SK - 0.07 - (SK - 0.15) * v) for u, v in prof], PURPLE, 2.25)
    pixel_grid(gi, xs[2], y0, 9)
    pixel_blob(gi, xs[2], y0, 9, at, PURPLE, width=0.17 * f)
    beam_panel(s, gi, xb, ROW_C[2], PURPLE, (0, 0.75, 0))
    # 4: the same atom's share of each slice it reaches
    y0 = ROW_C[3] - SK / 2
    share = (0.4, 0.75, 0.15)
    for x, a, w in zip(xs, share, (0.2, 0.17, 0.24)):
        pixel_grid(g3, x, y0, 9)
        pixel_blob(g3, x, y0, 9, at, ORANGE, peak=min(1.0, a / 0.75), width=w * f)
    beam_panel(s, g3, xb, ROW_C[3], ORANGE, share)
    for yc in ROW_C[:3]:
        for x in xs[:2]:
            arrow(s, x + SK + 0.12, yc)
    for a, b in zip(ROW_C[:-1], ROW_C[1:]):
        line(s, 0.4, (a + b) / 2 + 0.1, 6.95, (a + b) / 2 + 0.1, GREY_L, 0.75)
    s.shapes.add_picture(str(FIGS / "fig_projection.png"), emu(7.15), emu(1.40), width=emu(6.0))
    take_home(s, [TAKE_HOME_IAM])
    notes(s, NOTES_IAM)


def charge_sketch(s, ox, oy, W, H, size=13):
    """Potential of one charge against distance: bare, screened by ions (Debye 8 A), and by ions and water
    (bare inside the first water shell, a = 3 A, divided by 80 and Debye-screened beyond), as in the kernels."""
    r0, r1, a, lam, eps = 0.8, 16.0, 3.0, 8.0, 80.0
    X = lambda r: ox + W * (r - r0) / (r1 - r0)          # noqa: E731
    vmax = 1.0 / r0
    Y = lambda v: oy - H * min(v / vmax, 1.0)            # noqa: E731
    n = 120
    rr = [r0 + (r1 - r0) * i / n for i in range(n + 1)]
    bare = lambda r: 1.0 / r                             # noqa: E731
    ions = lambda r: math.exp(-r / lam) / r              # noqa: E731
    water = lambda r: math.exp(-r / lam) / (eps * r) + ((1 - 1 / eps) * (1 / r - 1 / a) if r < a else 0.0)  # noqa: E731
    line(s, ox, oy, ox + W + 0.1, oy, INK2, 1.0)
    line(s, ox, oy, ox, oy - H - 0.1, INK2, 1.0)
    line(s, X(a), oy, X(a), oy - H, GREY, 1.0, dash=True)
    for f, rgb in ((bare, RED), (ions, ORANGE), (water, BLUE)):
        polyline(s, [(X(r), Y(f(r))) for r in rr], rgb, 2.5)
    label(s, X(a) + 0.03, oy - H - 0.05, 1.6, 0.25, "first water", 12, INK2)
    label(s, X(a) + 0.03, oy - H + 0.17, 1.6, 0.25, "shell, 3 Å", 12, INK2)
    for i, (txt, rgb) in enumerate((("bare", RED), ("screened by ions", ORANGE), ("by ions and water", BLUE))):
        yy = oy - H + 0.62 + 0.3 * i
        line(s, X(5.6), yy, X(5.6) + 0.3, yy, rgb, 2.5)
        label(s, X(5.6) + 0.36, yy - 0.16, 2.0, 0.3, txt, size, rgb)
    label(s, ox - 0.05, oy + 0.03, W + 0.2, 0.3, [("distance ", ""), ("r", "mi"), (" from a charge, 1 to 16 Å", "")],
          12, INK2)
    label(s, ox - 0.05, oy - H - 0.42, 2.4, 0.3, "potential of one charge", 13, INK2)


CHARGE_COLS = (2.45, 2.45, 1.0, 1.85, 1.4)          # inches: effect, error, N, added time, include
CHARGE_HEAD = (("Effect", ""), ("Error if left out: 20 Å shapes", "/ 7 Å helices / 3 Å side chains"),
               ("Fails for an", "average of"), ("Added GPU time", "per slice"), ("Include?", ""))
CHARGE_ROWS = (
    (GREY, ("Bonding factor", "mean inner potential 8% lower"),
     ("0.9 / 0.2 / 0.1%", "of the shot noise of one tilt"), ("N ≥ 12", "particles"),
     ("none", "correction to f(q)"), ("yes, always", "in the benchmark")),
    (BLUE, ("Charged residues", "screened by ions and water"),
     ("5.5 / 2.6 / 0.3%", "of the shot noise of one tilt"), ("N ≥ 2", "particles"),
     ("+4%", "estimate"), ("yes, always", "small cost")),
    (None, ("Poisson-Boltzmann", "computed charge screening"), ("not run", ""), ("–", ""),
     ("not timed", "CPU, once per protein"), ("to test", "the screening")),
    (None, ("Real bonding", "density functional theory"), ("not run", ""), ("–", ""),
     ("2,500 core-hours", "12,000-atom protein"), ("no", "low q covered")),
)
CHARGE_FOOT = (
    "200 nm lamella. An average of N particles fails when the error passes 10% / N; 20 Å shapes fail first",
    "Unscreened charges: error 73× the shot noise for 20 Å shapes, an upper bound; frozen water dipoles screen them",
    "Yesibolati 2020 (water); Yonekura 2015, Bartesaghi 2014 (charges in maps); Vulović 2013; Gavini 2023 (DFT)",
)


def slide_charge(s):
    """Bonding and charged residues as a decision: size, the average where each starts to matter, cost, verdict."""
    lines(s, [[("Neutral isolated atoms miss bonding (mean inner potential 8% too high) and charged residues", "")]])
    x0, y0, dy = 0.35, 1.66, 0.72
    xs = [x0 + 0.25 + sum(CHARGE_COLS[:k]) for k in range(len(CHARGE_COLS))]
    x_end = x0 + 0.25 + sum(CHARGE_COLS)
    for x, w, (a, b) in zip(xs, CHARGE_COLS, CHARGE_HEAD):
        label(s, x, y0, w - 0.02, 0.3, a, 12, INK2)
        if b:
            label(s, x, y0 + 0.23, w - 0.02, 0.3, b, 12, INK2)
    yr = y0 + 0.6
    line(s, x0, yr, x_end, yr, INK2, 1.25)
    for k, (rgb, *cells) in enumerate(CHARGE_ROWS):
        y = yr + k * dy
        if rgb is not None:
            rect(s, x0, y + 0.13, x0 + 0.17, y + 0.30, rgb)
        for x, w, (a, b) in zip(xs, CHARGE_COLS, cells):
            label(s, x, y + 0.04, w - 0.02, 0.34, a, 16)
            if b:
                label(s, x, y + 0.37, w - 0.02, 0.28, b, 12, INK2)
        line(s, x0, y + dy, x_end, y + dy, GREY_L if k < len(CHARGE_ROWS) - 1 else INK2, 0.75)
    yf = yr + len(CHARGE_ROWS) * dy + 0.1
    for k, txt in enumerate(CHARGE_FOOT):
        label(s, x0, yf + k * 0.25, x_end - x0, 0.28, txt, 12, INK2)
    picture(s, "fig_charge_small.png", y=1.62, h=3.6)
    take_home(s, [TAKE_HOME_CHARGE])
    notes(s, NOTES_CHARGE)


TAKE_HOME_IAM = "All 2D methods are within 1% of the shot noise, and lookup and FFT are >15× faster than 3D"
NOTES_IAM = (
    "- All four start from isolated neutral atoms, Kirkland scattering factors. The 2D methods put the whole atom in "
    "the slice that holds it; only 3D integration splits it in depth\n"
    "- 2D lookup table: projected potential of each element, band-limited, precomputed as patches of ±3 Å (25 × 25 "
    "pixels at 0.25 Å, 7 × 7 at 1 Å) at 5 × 5 sub-pixel shifts (0.2 pixel); each atom adds the nearest one, no FFT. "
    "The patch edge is tapered and the integral lost with the tail put back, so the mean inner potential is exact\n"
    "- 2D FFT: atoms spread on the grid as points (cubic B-spline), one FFT per element, times the projected scattering "
    "factor, one FFT back. This is the benchmark's engine\n"
    "- 2D integration: each atom's potential integrated along the whole beam direction, then calculated on every pixel "
    "within 3.2 to 5.1 Å of the exact atom position. The integral along the beam is the same for every atom of an "
    "element, so it is done once; the time goes into the pixels around each atom\n"
    "- 3D integration: the same, but integrated between the faces of every slice the atom reaches, abTEM's "
    "projection=\"finite\". The reference here does it in Fourier space, exact along z, atom heights to 0.25 Å; the "
    "time is for the real-space version, with abTEM's cutoffs of 3.2 to 5.1 Å\n"
    "- abTEM (1.0.8): projection=\"infinite\", its default, integrates each atom in 2D and does it with an FFT (points × "
    "scattering factor, Van den Broek 2015); projection=\"finite\" integrates in 3D. It has no lookup table of patches\n"
    "- Why 2D is enough: over all slices the 3D parts add back to the same projection, and the wave hardly changes "
    "within the few Å an atom spans\n"
    "- Test: 250 Å crop of the cell around the 20S proteasome, 2.5 Å slices, multislice with absorption, 3 µm "
    "underfocus, 10 mrad, 3 e/Å² (projection_error.py). 1 Å pixels stop short of the 3 Å band\n"
    "- Error at 100 nm, 0.25 Å pixels, % of the shot noise of one tilt for 20 Å shapes / 7 Å helices / 3 Å side "
    "chains: lookup 0.009 / 0.017 / 0.038, FFT 0.0001 / 0.0001 / 0.0003, 2D integration 0.0005 / 0.0004 / 0.0007; "
    "mean intensity within 0.1%\n"
    "- The lookup error is the 0.2 pixel rounding at 0.25 Å pixels; 0.1 pixel shifts cut it 4 to 5× (random atoms). "
    "At 1 Å the cut at 3 to 5 Å from the atom limits the lookup and 2D integration, the FFT has no cut\n"
    "- GPU time: elastic potential of one 2.5 Å slice of the whole cell, 1000 Å wide, 247,000 atoms, 12 elements. "
    "Estimates for one L40S from the ratio to the benchmark's engine on a second GPU; the range is how well "
    "adding patches scales, and the spread of the runs\n"
    "- 2D integration is about 4× slower than the FFT and about 4× faster than 3D at 0.25 Å pixels. At 0.25 Å the "
    "lookup is about 2× faster than the FFT, at 1 Å they tie\n"
    "- The benchmark also needs the absorption terms, which come from the same FFTs, so there the lookup saves little "
    "unless they are tabulated too; energy loss is 10 Å wide, too wide for a 3 Å patch")
TAKE_HOME_CHARGE = "Include both: the bonding factor adds no GPU time, screened charges add 4%"
NOTES_CHARGE = (
    "- Question: do we need bonding and charged residues, and what do they cost\n"
    "- No added time means this simple approximation: one low-q correction factor multiplies the tabulated "
    "scattering factor before the run. Real bonding (the density moved between atoms) needs DFT, the last row\n"
    "- Error if left out: change against neutral isolated atoms, % of the shot noise of one tilt (3 e/Å²), for 20 Å "
    "shapes / 7 Å helices / 3 Å side chains. "
    "200 nm: bonding 0.87 / 0.23 / 0.12, screened charges 5.5 / 2.6 / 0.33. 100 nm: bonding 0.40 / 0.17 / 0.08, "
    "screened charges 2.9 / 1.8 / 0.14\n"
    "- An average of N particles fails when the change passes 10% / N. 20 Å shapes, 200 nm: bonding fails for N ≥ 12, "
    "screened charges for N ≥ 2. At 100 nm: N ≥ 26 and N ≥ 4\n"
    "- Bonding: f(q) × (1 − 0.079 exp(−(q/0.42 Å⁻¹)²)) on water and organic atoms (ICEFWD_BONDING=all, on in the "
    "benchmark); 0.079 from liquid water, 4.48 measured against 4.87 V for isolated atoms (Yesibolati 2020); "
    "no added GPU time\n"
    "- Charges: Mott-Bethe, Δf = 0.023934 ΔQ / s² Å with s = q/2, so ±0.096 / q² Å per charge: 38 Å at 20 Å, "
    "4.7 Å at 7 Å, 0.86 Å at 3 Å, against 2.0 to 2.5 Å for a neutral C, N or O; + and − mostly cancel over 20 Å\n"
    "- Screening: in vitreous ice the water dipoles freeze in the arrangement they had around each charge, so the "
    "beam sees the screened potential. Neutral-atom water in the model has no dipoles, so the screening is added: "
    "bare within 3 Å (first water shell), ÷80 and Debye length 8 Å (150 mM ions) beyond\n"
    "- Other cases, 200 nm: unscreened 7,300 / 120 / 110% of the shot noise of one tilt (73× for 20 Å shapes), upper bound, not physical; "
    "ions only 230 / 26 / 26% of it\n"
    "- Formal charges at pH 7 from the heavy-atom bonds: Asp, Glu, C termini −1; Lys, N termini, Arg, choline +1; "
    "phosphates −1; His neutral. 200 nm crop: 19,660 carboxylates, 13,826 amines, 6,593 Arg, 11,708 phosphates, "
    "net −8,225 e. AMBER ff14SB backbone partial charges on top change little (5.6 / 3.1 / 0.6% at 200 nm)\n"
    "- Time: charges per atom type are one more deposit and FFT per slice; the potential takes 29 ms over 16 species and 2 "
    "inverse FFTs, about 1.6 ms per channel, about 4% of the 43 ms L40S slice (forward hpc_times.json), estimate\n"
    "- Poisson-Boltzmann: not run, not timed. It would be solved once per protein on a CPU and reused for every copy, "
    "not for the whole cell; then the same one channel per slice. InSilicoTEM "
    "uses it; it changed the total potential by under 10% (Vulović 2013, JSB)\n"
    "- Full DFT: BigDFT, 12,000-atom protein, about 2,500 core-hours per snapshot (Gavini 2023); 100,000 atoms "
    "about 20,000, before any ice (extrapolated). The bonding correction covers the low-q mean; aspherical bonding "
    "density changes 1 to 4 Å maps by 5 to 15% at atoms (IUCrJ 2025), not tested here\n"
    "- Maps: Asp density vanishes with 8 Å data (Yonekura 2015, PNAS); Glu and Asp about 30% weaker than Gln and "
    "Asn at 3.2 Å (Bartesaghi 2014, PNAS). No published value found for this effect on a 3 to 20 Å cryo-ET image\n"
    "- Same crop and optics as \"Sample: 2D and 3D Atomic Potentials\" (potential_models.py)")


# ---------------------------------------------------------------- build
def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    keep = {3, 4}
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in keep:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])   # slide1.xml, slide2.xml, so add_slide does not collide
    s1, s2 = prs.slides[0], prs.slides[1]
    s1.shapes.title.text = "Physics: Pixel Size and Band Limit"
    s3 = prs.slides.add_slide(s1.slide_layout)
    for ph in list(s3.placeholders):
        if ph.placeholder_format.type != 1:     # keep the title only
            ph._element.getparent().remove(ph._element)
    s3.shapes.title.text = "Sample: Mean Inner Potential of Ice"
    s4 = prs.slides.add_slide(s1.slide_layout)
    for ph in list(s4.placeholders):
        if ph.placeholder_format.type != 1:
            ph._element.getparent().remove(ph._element)
    s4.shapes.title.text = "Physics: Coarse Pixels, Absorbed Electrons"
    s5 = prs.slides.add_slide(s1.slide_layout)
    s6 = prs.slides.add_slide(s1.slide_layout)
    for sl, title in ((s5, "Sample: 2D and 3D Atomic Potentials"),
                      (s6, "Sample: Bonding and Charged Residues")):
        for ph in list(sl.placeholders):
            if ph.placeholder_format.type != 1:
                ph._element.getparent().remove(ph._element)
        sl.shapes.title.text = title
    slide_potential(s1)
    slide_hydrogen(s2)
    slide_mip(s3)
    slide_coarse(s4)
    slide_iam(s5)
    slide_charge(s6)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
