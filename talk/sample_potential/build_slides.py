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
    """runs: str, or list of (text, style) with style a string of i (italic), b (bold), s (subscript)."""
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
def slide_potential(s):
    """Atomic potentials and pixel size: what the band limit removes, and where it goes."""
    x0 = 2.75
    # incident beam, sample with potential slices
    rect(s, x0 - 0.45, 1.2, x0 + 0.45, 1.95, BLUE, 0.22)
    label(s, x0 + 0.55, 1.3, 1.6, 0.4, "300 kV", 16, INK2)
    rect(s, 0.6, 1.95, 4.9, 2.65, SLAB, None, SLAB_LINE, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.25)
    for yy in (2.125, 2.3, 2.475):
        line(s, 0.75, yy, 4.75, yy, SLAB_LINE, 1.0, dash=True)
    label(s, 5.0, 2.08, 2.0, 0.45, "potential slices", 16, INK2)
    # scattering out of the sample, to the objective aperture plane
    ya, wb, wa, wo, yp = 2.65, 0.42, 0.85, 1.6, 4.45
    for sgn in (-1, 1):
        poly(s, [(x0, ya), (x0 + sgn * wo, yp), (x0 + sgn * wa, yp)], GREY, 0.30)
        poly(s, [(x0, ya), (x0 + sgn * wa, yp), (x0 + sgn * wb, yp)], ORANGE, 0.50)
    poly(s, [(x0, ya), (x0 - wb, yp), (x0 + wb, yp)], BLUE, 0.50)
    rect(s, x0 - 2.0, yp, x0 - wa, yp + 0.1, DARK)
    rect(s, x0 + wa, yp, x0 + 2.0, yp + 0.1, DARK)
    label(s, 5.0, yp - 0.2, 2.0, 0.45, "objective aperture", 16, INK2)
    # zones
    y = 4.68
    legend_row(s, 0.6, y, BLUE, 0.5, [("Inside the band limit ", ""), ("λ", "i"), (" / 3", ""), ("Δx", "i"),
                                       (": multislice wave", "")])
    legend_row(s, 0.6, y + 0.32, ORANGE, 0.5, "Band limit to aperture: absorbed, added back blurred")
    legend_row(s, 0.6, y + 0.64, GREY, 0.3, "Outside the 10 mrad aperture: absorbed and blocked")
    picture(s, "fig_bandlimit.png")
    bullets(s, [
        "Each atom uses its isolated-atom potential (Kirkland), from one lookup table per element",
        "With the absorptive term, 0.25 Å pixels give the transmission through 800 nm to within 0.2%",
    ])
    notes(s, (
        "Each atom contributes its isolated-atom potential from the Kirkland scattering factors, with one lookup "
        "table per element. We sum these potentials into 2.5 Å slices. The pixel size sets the band limit of the "
        "multislice, λ/(3Δx), which is 13 mrad for 0.5 Å pixels at 300 kV. Scattering beyond the band limit is "
        "never generated, so a thick lamella transmits too much: oxygen loses 44% of its elastic cross-section at "
        "0.5 Å pixels, 16% at 0.25 Å, and 5% at 0.125 Å (first Born, isolated atoms).\n\n"
        "We remove this scattering with an absorptive (imaginary) potential. In our pixel study (a 64 × 64 Å "
        "column of water with ubiquitin, compared with 0.05 Å pixels), 0.25 Å pixels with this term give the "
        "transmission at 800 nm to within 0.2% and the image contrast to within 8.7% rms, at 0.034 s per slice "
        "instead of 0.95 s for 0.0625 Å pixels (1024 Å field). Without the term, 0.25 Å pixels transmit 21% too much.\n\n"
        "For pixels coarser than 0.66 Å the band limit falls inside the 10 mrad aperture. We then keep the absorbed "
        "intensity in a separate incoherent array and add the part that passes the aperture back as a background, "
        "blurred by the defocus of the depth where it was lost. The test of this add-back at coarse pixels is "
        "running now. If it works, a 20 Å target may allow 1 to 2 Å pixels. The cost per slice falls roughly with "
        "the square of the pixel size."))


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


def slide_hydrogen(s):
    """Explicit or united-atom hydrogen: sketches of both, and the error of the united atom."""
    xe, xu = 1.55, 4.55
    label(s, xe - 1.0, 1.12, 2.0, 0.4, "explicit", 18, INK2, PP_ALIGN.CENTER)
    label(s, xu - 1.0, 1.12, 2.0, 0.4, "united atom", 18, INK2, PP_ALIGN.CENTER)
    # water: H-O-H 104.5 degrees, O-H 0.96 A
    yw, bw = 2.2, 0.62
    molecule(s, xe, yw, OXY, 0.3, 0.17, bw, (90 - 52.25, 90 + 52.25), False)
    molecule(s, xu, yw, OXY, 0.3, 0.17, bw, (), True)
    arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, emu(2.7), emu(yw - 0.14), emu(0.7), emu(0.28))
    fill(arrow, GREY)
    label(s, 0.3, yw - 0.2, 0.9, 0.4, [("H", ""), ("2", "s"), ("O", "")], 18, INK2)
    label(s, 0.55, 3.02, 5.0, 0.4, [("f", "i"), ("O", "s"), ("(", ""), ("q", "i"), (") + 2 ", ""), ("f", "i"),
                                   ("H", "s"), ("(", ""), ("q", "i"), (") sinc(2π", ""), ("q", "i"), (" ", ""),
                                   ("r", "i"), ("OH", "s"), (")", "")], 18, BLACK, PP_ALIGN.CENTER)
    # methyl group: three H at C-H 1.09 A, in projection along the C-R bond
    yc, bc = 4.15, 0.7
    molecule(s, xe, yc, CARB, 0.3, 0.17, bc, (-90, 30, 150), False)
    molecule(s, xu, yc, CARB, 0.3, 0.17, bc, (), True)
    arrow = s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, emu(2.7), emu(yc - 0.14), emu(0.7), emu(0.28))
    fill(arrow, GREY)
    label(s, 0.3, yc - 0.2, 0.9, 0.4, [("CH", ""), ("3", "s")], 18, INK2)
    label(s, 0.55, 5.05, 5.0, 0.4, [("f", "i"), ("C", "s"), ("(", ""), ("q", "i"), (") + 3 ", ""), ("f", "i"),
                                   ("H", "s"), ("(", ""), ("q", "i"), (") sinc(2π", ""), ("q", "i"), (" ", ""),
                                   ("r", "i"), ("CH", "s"), (")", "")], 18, BLACK, PP_ALIGN.CENTER)
    picture(s, "fig_hydrogen.png")
    bullets(s, [
        "Water has 3 times fewer atoms, with an error at 4 Å of 5.6% of its solvent noise power",
        "Proteins and RNA have 2 times fewer atoms, with a 2.0% error at 4 Å that repeats in every copy",
    ])
    notes(s, (
        "In the united-atom model we never add hydrogens to the slices. A water molecule is one scatterer at its "
        "oxygen, with the orientation-averaged form factor f_O(q) + 2 f_H(q) sinc(2π q r_OH), where "
        "sinc(x) = sin(x)/x. The hydrogens bonded to a protein or RNA atom are folded into that atom in the same "
        "way, so PDB models need hydrogen counts per atom but no hydrogen coordinates.\n\n"
        "We ran multislice with explicit and united-atom hydrogens on water alone and on the "
        "proteins and RNA alone, cut from the cell1000 scene (25 and 100 nm, 300 kV, 0.244 Å pixels, 2.5 Å "
        "slices). The plot gives the error power over the power of each sample alone; for water that is its own "
        "solvent noise. At 20 Å the error is 0.3% for water and 0.02% for the macromolecules. At 4 Å it is 5.6% for "
        "water and 2.0% for the macromolecules. The ring correlation between the two exit waves at 4 Å is 0.97 for "
        "water and 0.996 for the macromolecules. The curves for 25 and 100 nm overlap.\n\n"
        "The water error changes the solvent noise, which is random. The macromolecule error comes from hydrogens at "
        "fixed positions, so it is the same in every copy and averaging does not remove it. Whether 2% matters "
        "depends on the averaging criterion on the noise slide. The atom count drops by a factor of 3 for water and 2 "
        "for proteins and RNA, but the potential builds only 1.3 to 1.5 times faster, because the FFTs do not "
        "change."))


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
    slide_potential(s1)
    slide_hydrogen(s2)
    slide_mip(s3)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
