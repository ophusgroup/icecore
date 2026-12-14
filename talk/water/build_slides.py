"""Build the water slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 5 ("Sample: Water Representation") and 13 ("Learned Surrogates: Water Ice Scattering") of
20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only), adds the figures from fig_*.py, native-shape
sketches, short bullets and speaker notes. Never edits the source deck.
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_water_vNN.pptx
Helpers are copied from talk/sample_potential/build_slides.py so both pieces look the same.
"""
from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path(os.environ.get("TALK_DIR", Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"))
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "water"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_water_{VERSION}.pptx"
DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore"))

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
DARK = RGBColor(0x3A, 0x3A, 0x3A)
SLAB = RGBColor(0xEE, 0xF1, 0xF4)
SLAB_LINE = RGBColor(0x9A, 0xA5, 0xB1)
FIELD = RGBColor(0xD6, 0xE6, 0xF8)       # surrogate water
SHELL = RGBColor(0x7F, 0xB2, 0xEC)       # explicit water shell
SOLUTE = RGBColor(0xF4, 0x72, 0x30)

FIG_Y = 1.12
TEXT_Y = 5.5

# Per 2.5 A slice of the 1000 x 1000 A benchmark footprint (cell1000, 800 nm lamella, 3200 slices):
# atoms from runs/cell1000s_rowc and cell1000s_rowb summary.json; times from grid.json "potential_cost"
# (wall time of the benchmark runs on the M3 Max, which was running other jobs at the same time).
ATOMS_ALL, ATOMS_SOLUTE, SLICES = 790_072_178, 204_183_254, 3200
WATER_ATOMS_PER_SLICE = (ATOMS_ALL - ATOMS_SOLUTE) / SLICES          # 183k
COST = dict(stream_c=1828.99, potential_c=589.97, ms_c=269.99,       # row c: explicit water
            stream_b=91.91, potential_b=755.58, mask_b=1643.24, ms_b=245.49)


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


def poly(slide, pts, rgb, alpha=None, line=None, line_w=1.0):
    ff = slide.shapes.build_freeform(emu(pts[0][0]), emu(pts[0][1]), scale=1.0)
    ff.add_line_segments([(emu(x), emu(y)) for x, y in pts[1:]], close=True)
    return fill(ff.convert_to_shape(), rgb, alpha, line, line_w)


def rect(slide, x0, y0, x1, y1, rgb, alpha=None, line=None, shape=MSO_SHAPE.RECTANGLE, **kw):
    s = slide.shapes.add_shape(shape, emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0))
    return fill(s, rgb, alpha, line, **kw)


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
    """runs: str, or list of (text, style) with style a string of i (italic), b (bold), s (subscript), u (superscript)."""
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
        if "u" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


def label(slide, x, y, w, h, runs, size=16, color=BLACK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = textbox(slide, x, y, w, h, align, anchor)
    add_runs(tb.text_frame.paragraphs[0], runs, size, color)
    return tb


def lines_box(slide, x, y, w, items, align=PP_ALIGN.LEFT):
    """items: list of (runs, size, color), one paragraph each."""
    tb = textbox(slide, x, y, w, 0.3 * len(items) + 0.1, align)
    tf = tb.text_frame
    for i, (runs, size, color) in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        add_runs(p, runs, size, color)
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


def picture(slide, name, x=None, y=FIG_Y, h=4.4, right=13.05):
    pic = slide.shapes.add_picture(str(FIGS / name), emu(0), emu(y), height=emu(h))
    pic.left = emu(x) if x is not None else Emu(int(right * 914400) - pic.width)
    return pic


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def legend_row(slide, x, y, rgb, alpha, runs, size=16, line=None):
    rect(slide, x, y + 0.06, x + 0.24, y + 0.3, rgb, alpha, line, line_w=1.0)
    label(slide, x + 0.32, y, 4.0, 0.34, runs, size)


# ---------------------------------------------------------------- slide 1: water representation
def slide_water(s):
    per = lambda v: v / SLICES
    w_k = WATER_ATOMS_PER_SLICE / 1000
    tiles = [("tile_continuum.png", "Continuum", "no water atoms", f"mask {per(COST['mask_b']):.2f} s per slice"),
             ("tile_united.png", "United atom", f"{w_k / 3:.0f}k per slice", "potential 1.4× faster"),   # forward/runs/hydrogen_study/summary.json water_1000 speedup_potential 1.40
             ("tile_explicit.png", "Explicit", f"{w_k:.0f}k atoms per slice", f"water {per(COST['stream_c']):.2f} s per slice")]
    x0, size, y0, step = 0.35, 1.2, 1.15, 1.3
    for i, (f, name, l1, l2) in enumerate(tiles):
        y = y0 + i * step
        s.shapes.add_picture(str(FIGS / f), emu(x0), emu(y), width=emu(size), height=emu(size))
        lines_box(s, x0 + size + 0.1, y + 0.12, 2.75, [(name, 18, BLACK), (l1, 15, INK2), (l2, 15, INK2)])
    label(s, x0 - 0.05, y0 + 3 * step - 0.08, 4.2, 0.3, "Projected potential at 4 Å, enolase in water", 13, INK2)
    pic = picture(s, "fig_continuum.png", h=4.02, y=1.1)
    label(s, pic.left / 914400, 1.1 + 4.04, 8.6, 0.3,
          "Water: seeded random network at 0.94 g/cm³, not MD, no hydration shells", 13, INK2)
    bullets(s, [
        "Continuum water misses solvent texture: random, at most a third of the noise of one tilt",
        "Missing water scattering is a bias: solute contrast 5% too high at 100 nm, 50% at 800 nm",
        "United-atom water adds 1.4% to the noise of one tilt at 100 nm, with a third of the atoms",
    ])
    notes(s, (
        "Water is most of the atoms in a lamella. In our 800 nm benchmark lamella (1000 × 1000 Å), 586 million of "
        "the 790 million atoms are water, about 183,000 per 2.5 Å slice. We compared three ways to represent it. "
        "Continuum water is a uniform density wherever the scene allows a water molecule, with the "
        "orientation-averaged potential of one molecule. United-atom water puts one scatterer per molecule at the "
        "oxygen. Explicit water has every oxygen and hydrogen. The tiles show the projected potential of an enolase "
        "dimer in 120 Å of each, filtered to 4 Å, on one grey scale. They are projected potentials, not images, "
        "so they have no defocus.\n\n"
        "The plots compare benchmark row b (atomic proteins in continuum water) with row c (atomic proteins in "
        "atomic water), both energy-filtered multislice at 300 kV. On the left is the solute contrast in atomic "
        "water divided by the solute contrast in continuum water. It is flat in spatial frequency and falls with "
        "thickness, to 0.96 at 100 nm and 0.67 at 800 nm. Atomic water scatters electrons out of the unscattered "
        "wave, into a diffuse background inside the aperture and out of the aperture. Continuum water does "
        "neither, so it transmits 44% too much at 800 nm and its solute contrast is too high.\n\n"
        "All images behind both plots are at 300 kV with 3 µm underfocus. Defocus is measured from the mid-plane "
        "of the lamella: the exit wave is propagated back by half the thickness before the lens is applied. Cs is "
        "2.7 mm and the objective aperture 10 mrad. "
        "On the right, each error is divided by the counting noise of one tilt at 3 e/Å², as on the noise slide. "
        "There are two kinds of error. The solvent texture that continuum water leaves out is random: it is "
        "different in every copy of a particle, so it averages down with the noise and never stops an average. We "
        "measure it as the difference between two seeds of explicit water in the same lamella. It "
        "adds 9% to 33% to the noise of one tilt at 4 Å and 4% to 21% at 20 Å, so continuum water is adequate for "
        "one tomogram at every thickness we simulated. The contrast error is systematic: it is the same in every "
        "copy, so it limits averaging. The right axis reads it as N_max, the number of particles we can average "
        "before it shows: at 4 Å about 1,900 at 100 nm, 370 at 200 nm and 80 at 800 nm. Because it is a scale "
        "factor that is flat in spatial frequency, it could be corrected with one number per thickness. The two "
        "seeds also give all of the systematic error, not only the scale: at 4 Å it agrees with the scale part "
        "within its statistical noise. At 20 Å it is up to about twice the scale part, but stays below 6% of the "
        "noise of one tilt.\n\n"
        "United-atom water changes the solvent texture by about 5% of its power at 4 Å. That error is random and "
        "adds 1.4% to the noise of one tilt at 100 nm. Its systematic part is small: transmission and unscattered "
        "intensity agree with explicit water to 0.3% and 0.5% at 100 nm, against 5% for continuum water. We have "
        "not run united-atom water in the full benchmark.\n\n"
        "Cost: in our runs a slice costs more to make the water (0.57 s, explicit) or to rasterize the solvent "
        "mask (0.51 s, continuum as we coded it) than to build the potential and run the multislice. These times "
        "come from the benchmark runs on a laptop GPU that was running other jobs, so they are approximate. "
        "United-atom water builds the potential 1.4× faster. That is the time to spread the atoms and take one FFT "
        "per species for each slice, for the water of the 100 nm lamella on the Mac GPU (1.33× at 25 nm). The "
        "transmission and propagation FFTs do not change, so the whole slice gains less. Explicit and united-atom "
        "water ran back to back in one process on a shared GPU, so the ratio is more reliable than the times.\n\n"
        "Limits: our water is a seeded random network at the density of vitreous ice, 0.94 g/cm³, relaxed for 20 "
        "steps with a short-range network potential. It is not molecular dynamics. Its pair distribution is close "
        "to liquid water, its density fluctuations at 8 to 25 Å are about twice those of liquid water, and the "
        "hydrogens do not follow the ice rules. There are no hydration shells, ions or metabolites; water is "
        "removed by its distance to solute atoms."))


# ---------------------------------------------------------------- slide 2: surrogate
def blob(cx, cy, r, amps, phases, n=72):
    pts = []
    for k in range(n):
        t = 2 * math.pi * k / n
        rr = r * (1 + sum(a * math.cos(m * t + p) for m, (a, p) in zip((2, 3, 5), zip(amps, phases))))
        pts.append((cx + rr * math.cos(t), cy + rr * math.sin(t)))
    return pts


def offset(pts, cx, cy, d):
    out = []
    for x, y in pts:
        dx, dy = x - cx, y - cy
        r = math.hypot(dx, dy)
        out.append((x + d * dx / r, y + d * dy / r))
    return out


def slide_surrogate(s):
    # side view, beam vertical (down the slide)
    xl, xr, yt, yb = 0.45, 4.25, 1.85, 4.2
    xc = 0.5 * (xl + xr)
    arrow = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, emu(xc - 0.3), emu(1.12), emu(0.6), emu(0.66))
    fill(arrow, BLUE, 0.35)
    label(s, xc + 0.4, 1.25, 1.5, 0.4, "300 kV", 16, INK2)
    rect(s, xl, yt, xr, yb, FIELD, None, SLAB_LINE, line_w=1.25)
    for k in range(1, 12):
        y = yt + k * (yb - yt) / 12
        line(s, xl, y, xr, y, SLAB_LINE, 0.75, dash=True)
    for (cx, cy, r, amps, ph) in ((1.45, 2.7, 0.46, (0.10, 0.07, 0.04), (0.3, 1.1, 2.0)),
                                  (3.15, 3.45, 0.34, (0.12, 0.06, 0.05), (1.4, 0.2, 0.9))):
        b = blob(cx, cy, r, amps, ph)
        poly(s, offset(b, cx, cy, 0.17), SHELL, None, SLAB_LINE, 1.0)
        poly(s, b, SOLUTE, None, None)
    # border callout
    line(s, 1.45 + 0.6, 2.7 - 0.37, 2.75, 2.12, DARK, 1.0)
    label(s, 2.72, 1.92, 1.6, 0.35, "border", 15, DARK)
    y = 4.33
    legend_row(s, xl, y, SOLUTE, None, "Solute, atomic")
    legend_row(s, xl, y + 0.33, SHELL, None, "Explicit water shell", line=SLAB_LINE)
    legend_row(s, xl, y + 0.66, FIELD, None, "Surrogate field, one draw per slice", line=SLAB_LINE)
    pic = picture(s, "fig_surrogate.png", h=3.8, y=1.15)
    label(s, pic.left / 914400, 1.15 + 3.85, 8.4, 0.3,
          "Our water in a 128 Å box, 0.25 Å pixels, 2.5 Å slices, 300 kV, two seeds of each", 13, INK2)
    bullets(s, [
        "Surrogate: a seeded Gaussian field with the slice spectrum and slice correlation of our water",
        "It matches transmission to 0.1% and solvent noise at 4 Å to 4% through 200 nm of water",
        "Open: the shell border, motion and charging; validate against the atomic-water row",
    ])
    notes(s, (
        "Most of the cost of explicit water is making it. The idea here is to replace it by a lightweight model "
        "that gives the beam's response to a slab of ice directly, with the correct statistics, drawn from a seed. "
        "Before training anything we tested the simplest version that is not learned. From explicit water in a 128 Å "
        "box (0.25 Å pixels, 2.5 Å slices) we measured the mean potential of a slice, the power spectrum of each "
        "slice and the correlation between neighbouring slices. The surrogate draws each slice as a Gaussian random "
        "field with this spectrum and correlation, plus the mean absorptive potential. We then ran multislice "
        "through 25 to 200 nm of the surrogate and of explicit water made with new seeds. The images use the "
        "benchmark optics: 300 kV, 3 µm underfocus measured from the mid-plane of the water slab, 2.7 mm Cs and a "
        "10 mrad aperture. The noise ratio on the left does not depend on dose.\n\n"
        "The real slice potential is far from Gaussian, since it is made of atoms (kurtosis 22), but after many "
        "slices only its second-order statistics matter. With independent slices the solvent noise is 25% to 30% too "
        "high at 4 Å and 30% to 50% too high at 20 Å, because neighbouring 2.5 Å slices of water are anticorrelated "
        "(correlation −0.17 between 0.05 and 0.2 1/Å). With the measured correlation between neighbours the solvent "
        "noise agrees to 2% to 4% at 4 Å and 2% to 10% at 20 Å, which is inside the spread between two seeds of "
        "explicit water in this small box. Transmission inside the 10 mrad aperture agrees to 0.1%, and the spread of "
        "the exit-wave phase and amplitude to 1% and 2%. Uniform water transmits 12% too much at 200 nm.\n\n"
        "This baseline needs no water generation and no atom deposits, only one random field per slice. A learned "
        "surrogate would have to do better than it, for example on correlations beyond the nearest slice or on the "
        "water next to a surface.\n\n"
        "Open problems. Around each solute we would keep a shell of explicit water, because water at a protein "
        "surface is not bulk water and the shell keeps the solute to solvent boundary atomic. Where the shell meets "
        "the field, the density and the correlations have to match without a seam. For motion and charging, a "
        "field can be redrawn or shifted per frame, but correlated motion of real water is not a new seed. "
        "Validation: the atomic-water row of our benchmark, at every thickness from 25 to 800 nm with the same "
        "solutes, comparing solvent noise, transmission and solute contrast. The full-thickness test is in the run "
        "plan (talk/water/RUN_PLAN.md)."))


# ---------------------------------------------------------------- build
def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    keep = {5, 13}
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in keep:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s1, s2 = prs.slides[0], prs.slides[1]
    assert s1.shapes.title.text == "Sample: Water Representation", s1.shapes.title.text
    assert s2.shapes.title.text == "Learned Surrogates: Water Ice Scattering", s2.shapes.title.text
    slide_water(s1)
    slide_surrogate(s2)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
