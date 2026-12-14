"""Build the beam and detection slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 10, 23, 24, 25 and 29 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only) and adds the
figures from fig_*.py, equations and sketches as native shapes and text, short bullets and speaker notes. Never
edits the source deck. Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_beam_detection_vNN.pptx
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

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "beam_detection"
DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore")) / "talk" / "beam_detection"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_beam_detection_{VERSION}.pptx"
KEEP = [10, 23, 24, 25, 29]

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
ORANGE = RGBColor(0xF4, 0x72, 0x30)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
DARK = RGBColor(0x3A, 0x3A, 0x3A)
SLAB = RGBColor(0xEE, 0xF1, 0xF4)
SLAB_LINE = RGBColor(0x9A, 0xA5, 0xB1)

FIG_Y, FIG_H = 1.1, 4.2
TEXT_Y = 5.42             # three one-line bullets end above the footer


# ---------------------------------------------------------------- helpers (as in talk/sample_potential)
def emu(v):
    return Emu(int(round(v * 914400)))


def set_alpha(shape, alpha):
    clr = shape.fill._xPr.find(qn("a:solidFill"))[0]
    etree.SubElement(clr, qn("a:alpha")).set("val", str(int(alpha * 100000)))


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


def rect(slide, x0, y0, x1, y1, rgb, alpha=None, line=None, shape=MSO_SHAPE.RECTANGLE, **kw):
    s = slide.shapes.add_shape(shape, emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0))
    return fill(s, rgb, alpha, line, **kw)


def line(slide, x0, y0, x1, y1, rgb, w=1.0, dash=False, head=None, tail=None):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, emu(x0), emu(y0), emu(x1), emu(y1))
    c.line.color.rgb = rgb
    c.line.width = Pt(w)
    if dash:
        c.line.dash_style = MSO_LINE.DASH
    ln = c.line._get_or_add_ln()
    for tag, kind in (("a:headEnd", head), ("a:tailEnd", tail)):
        if kind:
            e = etree.SubElement(ln, qn(tag))
            e.set("type", kind)
            e.set("w", "med")
            e.set("len", "med")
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
    """runs: str, or list of (text, style); style letters: i italic, b bold, s subscript, u superscript."""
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


def lines_box(slide, x, y, w, items, size=20, color=BLACK, spacing=1.15):
    """Several unbulleted lines (equations), one paragraph each."""
    tb = textbox(slide, x, y, w, 0.42 * len(items) * spacing + 0.1)
    tf = tb.text_frame
    for i, runs in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        ln = etree.SubElement(pPr, qn("a:lnSpc"))
        etree.SubElement(ln, qn("a:spcPct")).set("val", str(int(spacing * 100000)))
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


def picture(slide, name, x=None, y=FIG_Y, h=FIG_H, right=13.05, w=None):
    if w is not None:
        pic = slide.shapes.add_picture(str(FIGS / name), emu(0), emu(y), width=emu(w))
    else:
        pic = slide.shapes.add_picture(str(FIGS / name), emu(0), emu(y), height=emu(h))
    pic.left = emu(x) if x is not None else Emu(int(right * 914400) - pic.width)
    return pic


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def table():
    return json.loads((DATA / "effects_table.json").read_text())


def nmax(err):
    """N_max = counting noise of one tilt / error power, from err = P_err / P_count; two significant figures."""
    n = 1.0 / err
    if n < 10:
        return f"{n:.2g}"
    e = int(math.floor(math.log10(n))) - 1
    return f"{round(n / 10 ** e) * 10 ** e:,.0f}"


def fmt(v):
    """Short number for notes: 0.012, 1.3e-4 style."""
    if v >= 0.095:
        return f"{v:.2g}"
    e = int(math.floor(math.log10(v)))
    if e >= -3:
        return f"{v:.2g}"
    return f"{v / 10 ** e:.1g}e{e}"


# ---------------------------------------------------------------- slides
def slide_main(s):
    """Beam and detection: effects by priority."""
    picture(s, "fig_ranked.png", x=0.42, y=1.05, w=12.45)
    bullets(s, [
        "Version one needs defocus per tilt, tilt geometry and magnification calibration",
        "Apart from multislice itself, each costs under 1% of a 200 nm run; the tilt path adds 28%",
        "Poisson noise, dose fractionation and charging are on the noise and motion slides",
    ])
    t = table()
    r = t["rows"]

    def v(k, b, th="2000"):
        return nmax(r[k][th][b])

    notes(s, (
        "This slide ranks everything between the exit wave and the recorded counts. For each effect we take the "
        "exit wave of the cell1000 benchmark (multislice with atomic water and zero-loss attenuation, 300 kV), "
        "form the image with and without that one effect, and measure the power of the difference near 20 Å and "
        "near 4 Å. The axis is N_max, the counting noise of one tilt at 3 e/Å² over that error power: the number of "
        "particles we can average before leaving the effect out shows. Below 1, a single tomogram already sees it. "
        "The dot is a 200 nm lamella and the bar spans 100 to 400 nm. The setup is a typical Krios: 3 µm "
        "underfocus, measured from the mid-plane of the lamella, Cs and Cc of 2.7 mm, 10 mrad aperture, a 1 µm field and ±60° in 3° steps.\n\n"
        "The tiers are my proposal. Version one is anything with N_max below 10 near 20 Å, since it changes a "
        "single tomogram. Later is anything with N_max near 4 Å below that of multislice itself, 30,000 at 200 nm "
        "on the Tradeoffs grid: once we pay for multislice, these are the weakest link of a 4 Å average. "
        f"Near 20 Å four effects qualify: magnification distortion (N_max {v('mag', '20A')}), the CTF itself "
        f"({v('ctf', '20A')}), the longer path at 60° ({v('path', '20A')}) and the defocus gradient across the field "
        f"({v('gradient', '20A')}, averaged over the tilt series). Near 4 Å, Cs ({v('cs', '4A')}), focus through "
        f"the thickness ({v('dof', '4A')}) and the defocus gradient ({v('gradient', '4A')}) are near 1, astigmatism "
        f"is {v('astig', '4A')}, beam tilt {v('beam_tilt', '4A')} and the detector MTF {v('mtf', '4A')}. The energy "
        f"spread of an X-FEG gives {v('temporal', '4A')}, just below multislice. Only the illumination angle, at a "
        f"measured 2 µrad, is above it ({v('spatial', '4A')}).\n\n"
        "The cost column is the part I want to stress. Everything after the exit wave is a multiply, a resampling "
        "or a sum of a few images, and one image costs about the same as one multislice slice. A 200 nm lamella "
        "needs 800 slices. The real cost of version one is measuring the parameters: defocus "
        "and astigmatism per tilt, the illumination angle, the magnification distortion and the detector MTF.\n\n"
        "Sources: Cs and Cc 2.7 mm and the 1 to 2 µrad illumination angle from Glaeser 2021, energy spread 0.7 eV "
        "(X-FEG) and 0.3 eV (cold FEG) from Nakane 2020, astigmatism from Mastronarde 2024, beam tilt from "
        "Zivanov 2018, magnification distortion from the Krios specification, slit leakage from Himes and "
        "Grigorieff 2021, Falcon 4i DQE from the datasheet. Estimates: 1 µm field, 1.5 Å pixel, 50 nm "
        "astigmatism, 0.2 mrad beam tilt, 0.5% magnification distortion, 9% coincidence loss, and an MTF "
        "derived from the DQE."))


def slide_aberrations(s):
    lines_box(s, 0.45, 1.35, 6.0, [
        [("χ", "i"), ("(", ""), ("q", "bi"), (") = πλ", ""), ("q", "i"), ("² (", ""), ("C", "i"), ("s", "s"),
         ("λ²", ""), ("q", "i"), ("²/2 − Δ", ""), ("f", "i"), (" − ", ""), ("A", "i"),
         (" cos 2", ""), ("φ", "i"), ("/2)", "")],
        [("          + 2π", ""), ("C", "i"), ("s", "s"), ("λ²", ""), ("τ", "i"), (" ", ""), ("q", "i"),
         ("³ cos ", ""), ("φ", "i")],
    ], size=22)
    lines_box(s, 0.45, 2.55, 6.0, [
        [("Δ", ""), ("f", "i"), (" defocus, ", ""), ("A", "i"), (" astigmatism, ", ""), ("τ", "i"), (" beam tilt", "")],
    ], size=18, color=INK2)
    lines_box(s, 0.45, 3.35, 6.0, [
        [("Phase error ", ""), ("δ", "i"), (":  ", ""), ("N", "i"), ("max", "s"), (" = ", ""), ("P", "i"), ("count", "s"),
         (" / (", ""), ("δ", "i"), ("² ", ""), ("P", "i"), ("sig", "s"), (")", "")],
        [("One tilt at 20 Å:  ", ""), ("δ", "i"), (" < 0.8 rad", "")],
        [("Multislice level at 4 Å:  ", ""), ("δ", "i"), (" < 0.0075 rad", "")],
    ], size=20, spacing=1.3)
    picture(s, "fig_aberrations.png")
    bullets(s, [
        "Cs and astigmatism are in the same multiply as defocus, with values from the CTF fit of each tilt",
        "At 20 Å none reach the counting noise of one tilt; at 4 Å all fall below multislice",
        "Defocus to 0.4 µm is enough for one tomogram; matching multislice at 4 Å needs 0.2 nm",
    ])
    notes(s, (
        "The coherent aberrations enter as one phase χ(q) in the wave transfer function exp(−iχ). We use the "
        "Krios values Cs = 2.7 mm and 3 µm underfocus, measured from the mid-plane of the lamella. For astigmatism we assume a residual defocus difference "
        "of 50 nm and for beam tilt 0.2 mrad, which are typical values after alignment, not measurements.\n\n"
        "A small phase error δ gives an error power of about δ² times the signal, so N_max is the counting "
        "noise of one tilt over δ² times the signal. Near 20 Å the signal of a 200 nm lamella is 1.45 times the "
        "counting noise of one tilt, so a single tomogram is fine while δ < 0.8 rad. Near 4 Å the signal is 0.59 "
        "times the noise. Multislice itself reaches N_max of 30,000 there, and an aberration matches that only "
        "below 0.0075 rad.\n\n"
        "Cs, astigmatism and beam tilt are all well below 0.8 rad at 20 Å. At 4 Å, Cs gives about 1 rad, 50 nm of "
        "astigmatism 1 rad and 0.2 mrad of beam tilt 0.2 rad. In the cell1000 images, leaving out Cs gives an error "
        "near 4 Å with N_max of 0.93.\n\n"
        "For defocus, the simulations give N_max of 1 at 0.4 µm near 20 Å and at 35 nm near 4 Å. Matching the "
        "30,000 of multislice at 4 Å would need 0.2 nm, which no CTF fit reaches. In practice the defocus error of each tilt is random, so it acts more like an envelope than a "
        "repeated error."))


def slide_incoherence(s):
    lines_box(s, 0.45, 1.35, 6.2, [
        [("E", "i"), ("t", "s"), ("(", ""), ("q", "i"), (") = exp[−(πλΔ", ""), ("q", "i"), ("²)²/2]", "")],
        [("E", "i"), ("s", "s"), ("(", ""), ("q", "i"), (") = exp[−(π", ""), ("α", "i"), ("/λ)²(", ""),
         ("C", "i"), ("s", "s"), ("λ³", ""), ("q", "i"), ("³ − Δ", ""), ("f", "i"), ("λ", ""), ("q", "i"), (")²]", "")],
    ], size=22, spacing=1.35)
    lines_box(s, 0.45, 2.75, 6.2, [
        [("Δ = ", ""), ("C", "i"), ("c", "s"), ("σ", "i"), ("E", "s"), ("/", ""), ("E", "i"), ("*", ""),
         (" = 33 Å rms at 0.7 eV, 15 Å at 0.3 eV", "")],
        [("α", "i"), (" = 1/e illumination semi-angle", "")],
        [("200 nm lamella: ", ""), ("t", "i"), (" / √12 = 580 Å rms", "")],
    ], size=18, color=INK2, spacing=1.3)
    picture(s, "fig_incoherence.png")
    bullets(s, [
        [("N", "i"), ("max", "s"), (" at 4 Å: 12,000 for 0.7 eV, 280,000 for 0.3 eV, 330,000 for 2 µrad", "")],
        "Simulators assume 30 to 100 µrad, which cuts the 4 Å transfer by 40 to 99%",
        "An envelope on the wave overstates the 20 Å error 60 to 390 times; sum 9 tilted images",
    ])
    t = table()
    r = t["rows"]
    notes(s, (
        "Partial coherence is usually written as two envelopes on the CTF. Temporal coherence comes from the "
        "energy spread: with Cc = 2.7 mm the focal spread is 33 Å rms for 0.7 eV (an X-FEG) and 15 Å for 0.3 eV "
        "(a cold FEG), using the spreads Nakane measured in 2020. Spatial coherence comes from the illumination "
        "angle α and grows with defocus; the curves use 3 µm underfocus, measured from the mid-plane of the lamella. Glaeser and coworkers measured 1 to 2 µrad in 2021; we take 2 µrad as "
        "the 1/e angle, which is our estimate of how their value maps onto this formula. Simulators often use "
        "30 to 100 µrad, which would cut the transfer near 4 Å by 40 to 99%.\n\n"
        "The focus spread of the lamella itself is much larger than the energy spread. Through 200 nm it is "
        "580 Å rms, 15 times the focal spread of the gun. This term is coherent, so multislice or a CTF per slab "
        "includes it, and a projection model leaves it out. It is the orange curve.\n\n"
        "On the cell1000 exit waves at 200 nm, the full incoherent sums give N_max near 4 Å of "
        f"{nmax(r['temporal']['2000']['4A'])} for the energy spread of an X-FEG, 280,000 for a cold FEG and "
        f"{nmax(r['spatial']['2000']['4A'])} for 2 µrad of illumination. Multislice itself reaches 30,000, so the "
        "X-FEG energy spread is worth including for a 4 Å average and the measured illumination angle is not. "
        "At the simulator values of 50 and 100 µrad, N_max drops to about 4 and 5.\n\n"
        "One failure mode: multiplying the wave by the envelope, which is the usual one-line shortcut, also damps "
        "the interference between scattered beams. Partial coherence leaves that interference almost intact. At "
        "100 nm and 0.02 mrad, the shortcut gives an error near 20 Å 60 times larger than the effect it models. "
        "The fix is to sum images over illumination angles and defocus. Sums over 3 × 3 tilts and 3 defocus "
        "values agree with 7 × 7 and 7 to 0.5%, so the cost is 9 and 3 images, about as much as 9 and 3 "
        "multislice slices."))


def slide_tilt(s):
    # side view, beam from the top; lamella tilted by theta about an axis normal to the page
    cx, cy, Ls, ts, th = 3.0, 3.05, 4.3, 0.42, 30.0
    tt = math.radians(th)
    for xb in (cx - 1.6, cx, cx + 1.6):
        line(s, xb, 1.2, xb, 1.7, BLUE, 2.0, tail="triangle")
    label(s, cx + 1.8, 1.17, 1.4, 0.4, "300 kV", 16, INK2)
    slab = rect(s, cx - Ls / 2, cy - ts / 2, cx + Ls / 2, cy + ts / 2, SLAB, None, SLAB_LINE, line_w=1.5)
    slab.rotation = th                       # clockwise: the right end is lower, farther from the lens above
    line(s, 0.55, cy, 5.45, cy, GREY, 1.25, dash=True)
    label(s, 4.0, cy - 0.42, 1.6, 0.4, "focal plane", 15, INK2, PP_ALIGN.RIGHT)

    def mid(x):                              # slab mid-plane height at x (screen y grows downwards)
        return cy + (x - cx) * math.tan(tt)

    xo = 1.5
    for sg in (-1, 1):
        x = cx + sg * xo
        line(s, x, cy, x, mid(x), ORANGE, 2.0, head="triangle", tail="triangle")
    label(s, cx + xo + 0.12, cy + 0.2, 2.4, 0.4, [("Δ", ""), ("f", "i"), (" = Δ", ""), ("f", "i"), ("0", "s"),
                                                (" + ", ""), ("x", "i"), (" tan ", ""), ("θ", "i")], 18, ORANGE)
    # path through the slab, just left of the tilt axis
    xp = cx - 0.45
    h = ts / 2 / math.cos(tt)
    line(s, xp, mid(xp) - h, xp, mid(xp) + h, DARK, 1.75, head="triangle", tail="triangle")
    label(s, 0.45, cy + 1.0, 2.4, 0.4, [("L", "i"), (" = ", ""), ("t", "i"), (" / cos ", ""), ("θ", "i")], 18, DARK)
    line(s, xp - 0.03, mid(xp) + h * 0.6, 1.55, cy + 1.05, DARK, 0.75)
    rect(s, cx - 0.06, cy - 0.06, cx + 0.06, cy + 0.06, DARK, shape=MSO_SHAPE.OVAL)
    label(s, 0.45, 4.85, 5.4, 0.4, "Tilt axis normal to the page, 1 µm field across it", 15, INK2)
    picture(s, "fig_tilt.png")
    g = json.loads((DATA / "geometry.json").read_text())
    bullets(s, [
        "At 60° the defocus changes by 1.7 µm across a 1 µm field: one CTF per strip, from the tilt angle",
        "The path grows as 1 / cos θ, which costs 1.28 times more slices over ±60°",
        "A tilted multislice in the beam frame includes both, with the field depth as extra empty slices",
    ])
    notes(s, (
        "STEM is not part of this talk, so this slide covers the tilt geometry only. Defocus is 3 µm underfocus at "
        "the tilt axis, measured from the mid-plane of the lamella. In a tilted lamella the "
        "defocus changes across the field as x tan θ, with x the distance from the tilt axis. For a 1 µm field "
        "at 60° that is a 1.7 µm range. The plot shows the error of a twin that uses the defocus of the tilt axis "
        "for the whole field, averaged over the field, from the cell1000 exit waves, as N_max. Near 20 Å it falls "
        "to 1 at about 60°. Near 4 Å it is near 1 from about 10°. Averaged over a ±60° series near 20 Å, N_max is "
        f"{nmax(g['gradient']['2000']['20A']['series_mean'])} for 200 nm.\n\n"
        "Near 20 Å one defocus is adequate up to about 0.4 µm of error, so one CTF per tilt is fine below 45° "
        "and two strips are enough at 60°. Near 4 Å the defocus must follow each pixel. A multislice through the "
        "tilted lamella, in the frame of the beam, does this automatically: the field depth just becomes empty "
        "slices, which are one propagation each.\n\n"
        "The path through the lamella grows as 1/cos θ, a factor of 2 at 60°. Averaged over ±60° in 3° steps it "
        f"is {g['mean_path_factor']:.2f}, so a tilt series costs 28% more slices than the untilted lamella. "
        "Leaving out the longer path is like imaging a 100 nm lamella where the beam sees 200 nm: N_max near "
        f"20 Å is {nmax(g['path60']['1000']['20A'])}, and the zero-loss intensity drops "
        f"from {g['path60']['1000']['mean_I_t']:.2f} to {g['path60']['1000']['mean_I_2t']:.2f}."))


def slide_detector(s):
    lines_box(s, 0.45, 1.35, 6.2, [
        [("I", "i"), ("det", "s"), ("(", ""), ("q", "i"), (") = MTF(", ""), ("q", "i"), (") ", ""), ("I", "i"),
         ("(", ""), ("q", "i"), (") + noise", "")],
        [("DQE(", ""), ("q", "i"), (") = MTF(", ""), ("q", "i"), (")² / NPS(", ""), ("q", "i"), (")", "")],
        [("P", "i"), ("noise", "s"), (" = ", ""), ("P", "i"), ("count", "s"), (" / DQE(", ""), ("q", "i"), (")", "")],
    ], size=22, spacing=1.35)
    lines_box(s, 0.45, 3.35, 6.2, [
        [("NPS noise power spectrum, ", ""), ("P", "i"), ("count", "s"), (" = 1 / (", ""), ("D", "i"),
         ("⟨", ""), ("I", "i"), ("⟩)", "")],
        [("Falcon 4i DQE: 0.92, 0.72, 0.50 at 0, ½, 1 Nyquist", "")],
        [("MTF dashed: estimate from the DQE", "")],
    ], size=18, color=INK2, spacing=1.3)
    picture(s, "fig_detector.png")
    bullets(s, [
        "MTF is one multiply on the image and DQE one multiply on the noise",
        "With 1.5 Å pixels, 4 Å sits at 0.75 of Nyquist, where the Falcon 4i DQE is about 0.6",
        "Coincidence loss scales the contrast by one minus the loss, about 9% at 4 e/px/s",
    ])
    t = table()
    r = t["rows"]
    notes(s, (
        "The detector enters twice. The MTF multiplies the image, and the DQE sets how much noise each counted "
        "electron carries. Only the MTF belongs in the twin's image; the DQE belongs on the noise slide.\n\n"
        "The Falcon 4i datasheet gives a DQE of 0.92 at zero, 0.72 at half Nyquist and 0.50 at Nyquist. I found "
        "no published MTF, so the dashed curve is an estimate: the square root of DQE over its zero value, which "
        "holds if the noise spectrum is flat. With 1.5 Å pixels, an estimate, 4 Å is at 0.75 of Nyquist. Leaving "
        f"out this MTF gives N_max near 4 Å of {nmax(r['mtf']['2000']['4A'])} for 200 nm, far below the 30,000 "
        "of multislice.\n\n"
        "Coincidence loss: the Falcon 4i application note gives 17% at 8 e per pixel per second. At 4 e per pixel "
        "per second we estimate 9%. It lowers the contrast by the same factor at all frequencies, so it is one "
        "number per dose rate."))


# ---------------------------------------------------------------- build
def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in KEEP:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    sl = list(prs.slides)
    slide_main(sl[0])
    slide_aberrations(sl[1])
    slide_incoherence(sl[2])
    slide_tilt(sl[3])
    if (FIGS / "fig_detector.png").exists():
        slide_detector(sl[4])
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
