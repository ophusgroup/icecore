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


def slide_potential(s):
    """Atomic potentials and pixel size: what the band limit removes, and where it goes."""
    zones_sketch(s, k=0.88, ox=0.5, oy=1.15)
    picture(s, "fig_bandlimit.png", h=4.2)
    bullets(s, [
        [("The pixel size ", "")] + DX + [(" sets the band limit ", "")] + TMAX + [(" = ", "m")] + LAM +
        [(" / 3", "m")] + DX + [(", where ", "")] + LAM + [(" = 0.020 Å is the wavelength at 300 kV", "")],
        [("Electrons scattered past ", "")] + TMAX + [(" are lost, so thick samples transmit too much", "")],
        "With an absorptive potential, 0.25 Å pixels give the transmission through 800 nm to 0.2%",
    ], y=5.42)
    notes(s, (
        "- Band limit: 2/3 of the Nyquist frequency 1/(2Δx) to avoid aliasing, so q_max = 1/(3Δx); "
        "θ_max = 26 mrad at 0.25 Å, 13 mrad at 0.5 Å, equal to the 10 mrad aperture at 0.66 Å\n"
        "- Plot: elastic cross-section beyond θ_max over the total, first Born, Kirkland isolated atoms; "
        "O loses 5%, 16%, 44% at 0.125, 0.25, 0.5 Å\n"
        "- Pixel study: 64 Å column of water with ubiquitin against 0.05 Å pixels; without the absorptive term, "
        "0.25 Å pixels transmit 21% too much at 800 nm\n"
        "- Cost per slice, 1024 Å field, engine benchmark (slice_cost_F1024): 0.033 s at 0.25 Å, 0.95 s at 0.0625 Å\n"
        "- Coarser than 0.66 Å: absorbed electrons inside the aperture are added back (coarse-pixel slide)"))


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
    """Explicit or united-atom hydrogen: sketches of both, the error of united atoms in one tilt, and the cost."""
    xe, xu = 1.5, 4.3
    label(s, xe - 1.0, 1.08, 2.0, 0.4, "explicit", 18, INK2, PP_ALIGN.CENTER)
    label(s, xu - 1.0, 1.08, 2.0, 0.4, "united atom", 18, INK2, PP_ALIGN.CENTER)
    # water: H-O-H 104.5 degrees
    yw, bw = 2.05, 0.62
    molecule(s, xe, yw, OXY, 0.3, 0.17, bw, (90 - 52.25, 90 + 52.25), False)
    molecule(s, xu, yw, OXY, 0.3, 0.17, bw, (), True)
    arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, emu(2.62), emu(yw - 0.14), emu(0.62), emu(0.28))
    fill(arrow, GREY)
    label(s, 0.25, yw - 0.2, 0.9, 0.4, [("H", ""), ("2", "s"), ("O", "")], 18, INK2)
    label(s, 0.3, 2.72, 4.8, 0.4, united_eq("O", 2, "OH"), 18, BLACK, PP_ALIGN.CENTER)
    # methyl group, in projection along the C-R bond
    yc, bc = 3.97, 0.62
    molecule(s, xe, yc, CARB, 0.3, 0.17, bc, (-90, 30, 150), False)
    molecule(s, xu, yc, CARB, 0.3, 0.17, bc, (), True)
    arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, emu(2.62), emu(yc - 0.14), emu(0.62), emu(0.28))
    fill(arrow, GREY)
    label(s, 0.25, yc - 0.2, 0.9, 0.4, [("CH", ""), ("3", "s")], 18, INK2)
    label(s, 0.3, 4.62, 4.8, 0.4, united_eq("C", 3, "CH"), 18, BLACK, PP_ALIGN.CENTER)
    label(s, 0.2, 5.0, 5.0, 0.32, [("f", "mi"), (": scattering factor,  ", ""), ("q", "mi"),
                                  (": spatial frequency,  ", ""), ("r", "mi"), (": bond length", "")],
          13, INK2, PP_ALIGN.CENTER)
    picture(s, "fig_hydrogen.png", h=3.9)
    bullets(s, [
        "United atoms fold each hydrogen into its heavy atom, with errors below 2% of the shot noise",
        "But explicit hydrogens cost only 1% more GPU time per slice, so we just use them",
        "Building the potential takes about 3/4 of each multislice slice, and nearly all of a projection",
    ], y=5.42)
    notes(s, (
        "- United atom: orientation-averaged f_X(q) + n f_H(q) sinc(2π q r_XH); a PDB model then needs only the "
        "hydrogen count per heavy atom\n"
        "- Error: water alone and proteins and RNA alone, cut from cell1000 (25 and 100 nm); 0.244 Å pixels, 2.5 Å "
        "slices, 3 µm underfocus at the lamella mid-plane, 10 mrad; shot noise of one tilt, 3 e/Å²; worst is water, "
        "100 nm, 3 Å band, 1.4%\n"
        "- Compute: forward h_cost, multislice (rung 4) through 100 nm of the cell, 4096², Mac M3 Max GPU, "
        "396 slices: 83.3 against 82.3 ms per slice, 33 s per lamella either way; CPU scene streaming 0.24 s per "
        "slice in both (busy machine)\n"
        "- No gain because one FFT per species sets the cost: united atoms cut atoms 2.7 times (247k to 91k per "
        "slice) but add channels (whole water, bonded H per element)\n"
        "- Potential share: weak and strong phase are one projected potential, single scattering one per 50 Å "
        "slab; multislice 77% on the Mac GPU, about 70% on the L40S (estimate from the row (c) pass)"))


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


def slide_coarse(s):
    """Coarse pixels with the add-back of absorbed electrons, against the shot noise of one tilt."""
    zones_sketch(s, k=0.76, ox=0.45, oy=1.1, size=15)
    picture(s, "fig_coarse_pixel.png", h=3.75)
    bullets(s, [
        "With coarse sampling, we're band limited to lower scattering angles",
        [("Band limit ", "")] + QMAX + [(" = 1/(3", "m")] + DX + [(")", "m"), (", 2/3 of the pixels' ", ""),
         ("1/(2", "m")] + DX + [(")", "m"), (" to avoid aliasing; angle ", "")] + TMAX + [(" = ", "m")] + LAM + QMAX,
        [("Above ", "")] + DX + [(" = 0.66 Å, ", "")] + TMAX +
        [(" is inside the 10 mrad aperture, so we add back the absorbed electrons", "")],
        "With the add-back, 1 Å pixels pass in the 20 Å band to 800 nm, 9 times faster than 0.24 Å",
    ], y=5.02)
    notes(s, (
        "- 2/3 of Nyquist so that multiplying by the transmission function does not alias (Kirkland); "
        "θ_max = λ q_max = 10 mrad at Δx = 0.66 Å\n"
        "- Add-back: absorbed intensity binned by depth; the part inside the aperture is added as an incoherent "
        "background, blurred by the defocus at that depth; it does not scatter again\n"
        "- At 800 nm, 0.98 / 1.95 Å: transmission +96% / +102% without absorption, −29% / −44% absorption only, "
        "−7.7% / −8.2% with the add-back\n"
        "- Time, Mac GPU, nothing else running: 41 s at 0.98 and at 1.95 Å (six nested lamellae to 800 nm), 372 s "
        "for one 800 nm lamella at 0.24 Å; 1.95 Å is no faster, likely because the per-atom work then dominates\n"
        "- Reference: multislice at 0.24 Å, same water; 3 µm underfocus at the lamella mid-plane, 10 mrad; "
        "shot noise of one tilt, 3 e/Å², zero-loss; 1.95 Å fails at 400 nm (13% of the shot noise)"))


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
    slide_potential(s1)
    slide_hydrogen(s2)
    slide_mip(s3)
    slide_coarse(s4)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
