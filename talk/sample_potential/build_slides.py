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
    legend_row(s, ox, y, BLUE, 0.5, [("Inside the band limit ", ""), ("λ", "i"), (" / 3", ""), ("Δx", "i"),
                                      (": multislice wave", "")], size)
    legend_row(s, ox, y + dy, ORANGE, 0.5, "Band limit to aperture: absorbed, added back blurred", size)
    legend_row(s, ox, y + 2 * dy, GREY, 0.3, "Outside the 10 mrad aperture: absorbed and blocked", size)


def slide_potential(s):
    """Atomic potentials and pixel size: what the band limit removes, and where it goes."""
    zones_sketch(s)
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
        "transmission at 800 nm to within 0.2% and the image contrast to within 8.7% rms, at 0.033 s per slice "
        "instead of 0.95 s for 0.0625 Å pixels (1024 Å field). Without the term, 0.25 Å pixels transmit 21% too much.\n\n"
        "For pixels coarser than 0.66 Å the band limit falls inside the 10 mrad aperture. We then keep the absorbed "
        "intensity in a separate incoherent array and add the part that passes the aperture back as a background, "
        "blurred by the defocus of the depth where it was lost. The coarse-pixel slide tests this add-back at 0.98 and "
        "1.95 Å pixels."))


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
        "for proteins and RNA, but the potential builds only 1.4 times faster for water and 1.5 times faster for "
        "proteins and RNA (100 nm, on the GPU), because the FFTs do not change."))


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
    """Coarse pixels with the add-back of absorbed electrons, against the counting noise of one tilt."""
    zones_sketch(s, k=0.82, ox=0.45, oy=1.15, size=15)
    picture(s, "fig_coarse_pixel.png", h=4.3)
    nm = [("N", "i"), ("max", "s")]
    bullets(s, [
        [("Near 4 Å, the lowest ", "")] + nm + [(" up to 800 nm is 12 at 0.98 Å pixels and 89 at 0.49 Å", "")],
        [("Near 20 Å, 1.95 Å pixels give a lowest ", "")] + nm + [(" of 8 with the add-back and 4 without", "")],
        "Both coarse grids take 41 s for 800 nm, so pixels coarser than 1 Å do not run faster",
    ], y=5.42)
    notes(s, (
        "We ran the cell1000 lamellae (atomic water, one water seed) with multislice at 0.49, 0.98 and 1.95 Å "
        "pixels and compared each with multislice at 0.24 Å pixels, our best elastic model. The images are at "
        "300 kV with 3 µm underfocus at the lamella mid-plane and a 10 mrad aperture. We compare the error power "
        "near 20 Å (16 to 25 Å) and near 4 Å (3.2 to 5 Å) with the counting noise of one tilt at 3 e/Å² in the "
        "zero-loss image, as on the Tradeoffs grid. N_max is that noise divided by the error. The zero-loss noise "
        "rises quickly past 400 nm, so N_max is lowest near 400 nm.\n\n"
        "At 0.49 Å the band limit (13 mrad) lies outside the aperture, so the absorptive term alone is correct, and "
        "N_max stays above 80 in both bands. At 0.98 and 1.95 Å the band limit lies inside the aperture. The "
        "absorptive term alone then removes electrons that should reach the image: the transmission through 800 nm "
        "is 29% low at 0.98 Å and 44% low at 1.95 Å. With the add-back it is 7.7% and 8.2% low. Near 20 Å at "
        "1.95 Å pixels, the add-back raises the lowest N_max from 4 to 8. Near 4 Å, 0.98 Å pixels give N_max of 12 "
        "at 400 nm and 18 at 800 nm. The 1.95 Å grid cannot represent 4 Å, since its band limit is 5.9 Å. Every "
        "pixel size stays below the counting noise of one tilt up to 800 nm.\n\n"
        "Both coarse grids take 41 s on one Apple GPU for all six lamellae up to 800 nm, with the Mac running "
        "nothing else. Since 4 times fewer pixels gives no gain, we think the per-atom work (8 × 10⁸ atoms) now "
        "sets the cost. Making the scene on the CPU takes another 100 s, which does not depend on the pixel size. "
        "We timed the 0.49 Å and 0.24 Å grids while other runs shared the GPU, so we do not quote a speedup "
        "yet. The removed electrons do not scatter again coherently in this model, and every error is relative "
        "to our reference, not to experiment."))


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
