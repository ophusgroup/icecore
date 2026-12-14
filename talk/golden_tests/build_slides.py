"""Build the golden tests slide from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [vNN]

Keeps slide 12 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx ("Golden Tests for Correctness Validation", title
only), draws the three test levels as native shapes with the values from golden_values.json, adds bullets and
speaker notes, then adds one backup slide on the residual water lattice (fig_water_lattice.png). Never edits the
source deck. Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_golden_tests_vNN.pptx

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
def cards_from_values(V):
    l1, l2, rec = V["level1"], V["level2"], V["recorded"]
    mip = l1["mean_inner_potential"]
    mfp = rec["mfp_outside_10mrad"]
    ms10, ms14 = ALS["multislice"]["10.0mrad"], ALS["multislice"]["14.1mrad"]
    ms_lo, ms_hi = min(mfp["multislice_nm"]) / 1000, max(mfp["multislice_nm"]) / 1000
    sl, px = rec["slice_2p5_vs_0p625_image_err_pct"], rec["pixel_0p25_vs_0p05_image_err_pct"]
    err = lambda x: [("error ", "")] + sci(x)                     # noqa: E731
    level1 = [
        ("One-atom potential", "Kirkland f(q), q < 1.3/Å", err(l1["one_atom"]["f_q_rel_err"]["to_half"]), "pass"),
        ("Free propagation", "Gaussian beam width", err(l1["propagation"]["max_rel_err"]), "pass"),
        ("Weak phase object", [("2", ""), ("ε", "i"), (" sin ", ""), ("χ", "i"), ("(", ""), ("q", "i"), (")", "")],
         err(l1["weak_phase_grating"]["max_rel_err"]), "pass"),
        ("Phase per thickness", [("σV", "i"), ("0", "s"), (f" = {mip['phase_mrad_per_A_094']:.1f} mrad/Å", "")],
         err(mip["rel_err"]), "pass"),
        ("Flux conservation", "exit + absorbed = 1", err(abs(l2["conservation"]["total_minus_one"])), "pass"),
    ]
    level2 = [
        ("Potential vs abTEM", "q < 0.5/Å, 0.05 Å pixels", err(l2["potential_vs_abtem"]["infinite"]["err"]), "pass"),
        ("Exit wave vs abTEM", "20 Å water and protein", err(l2["exit_wave_vs_abtem"]["err"][0]), "pass"),
        ("Scattering >10 mrad", f"first Born {mfp['born_interference_nm_094'] / 1000:.2f} µm",
         f"ours {ms_lo:.2f}–{ms_hi:.2f} µm", "pass"),
        ("Slice thickness", "2.5 vs 0.625 Å", f"error {sl[0]:.1f}–{sl[1]:.1f}%", "pass"),
        ("Pixel size", "0.25 vs 0.05 Å", f"error {px[0]:.1f}–{px[1]:.1f}%", "pass"),
    ]
    level3 = [
        ("Mean inner potential", "water 4.48 ± 0.19 V",
         f"ours {mip['V0_isolated_atoms_0997']:.2f} V, {mip['n_sigma']:.0f}σ high", "off"),
        ("Attenuation length", f"322 ± 6 vs {ms10['with_20eV_slit_nm']:.0f}–{ms14['with_20eV_slit_nm']:.0f} nm",
         "consistent", "consistent", "angle not stated"),
        ("Inelastic scattering", [("L", "i"), ("in", "s"), (" = 395 or 314 nm", "")], "model input", "open"),
        ("Thon rings of ice", "3.7 Å ring, 300 kV", "not compared", "open"),
        ("Particle in thick film", "Au on 2000 Å carbon", "not compared", "open"),
    ]
    return level1, level2, level3


def slide_golden(s, V):
    x_lab, w_lab, x_card, gap = 0.35, 1.95, 2.42, 0.12
    w_card = (13.0 - x_card - 4 * gap) / 5
    y0, h, vgap = 1.2, 1.32, 0.15
    labels = [("Analytic", "known answers"), ("Code vs code", "abTEM, convergence"),
              ("Experiment", "measured anchors")]
    for lev, (cards, (name, sub)) in enumerate(zip(cards_from_values(V), labels), 1):
        y = y0 + (lev - 1) * (h + vgap)
        shape_box(s, x_lab, y, w_lab, h, TINT[lev])
        lines_box(s, x_lab, y, w_lab, h, [(name, 18, BLACK, True), (sub, 13, INK2, False)])
        for i, (title, ref, result, status, *extra) in enumerate(cards):
            x = x_card + i * (w_card + gap)
            if status == "pass":
                shape_box(s, x, y, w_card, h, CARD, LINE, line_w=1.0)
                col = GREEN
            elif status == "consistent":      # compared, agrees, but a condition of the experiment is unknown
                shape_box(s, x, y, w_card, h, WHITE, GREY, line_w=1.25)
                col = INK2
            elif status == "off":
                shape_box(s, x, y, w_card, h, WHITE, ORANGE, line_w=1.5)
                col = ORANGE
            else:
                shape_box(s, x, y, w_card, h, WHITE, GREY, dash=True, line_w=1.25)
                col = GREY
            lines_box(s, x, y, w_card, h, [(title, 14, BLACK, True), (ref, 12.5, INK2, False),
                                           (result, 14, col, True)] + [(e, 12.5, col, False) for e in extra])
    bullets(s, [
        "Tests caught a residual lattice in our water that added up coherently through thickness",
        "Proposal: a public seeded scene, fixed imaging conditions, and reference outputs",
    ])
    l1, l2, rec = V["level1"], V["level2"], V["recorded"]
    mip = l1["mean_inner_potential"]
    mfp = rec["mfp_outside_10mrad"]
    ms10, ms14 = ALS["multislice"]["10.0mrad"], ALS["multislice"]["14.1mrad"]
    notes(s, (
        "A digital twin is only as useful as our confidence that its forward model is right. Every group checks "
        "its own code in its own way, so we propose one fixed set of tests with known answers that every "
        "implementation should pass, in three levels. All numbers here are for 300 kV, and each error is relative.\n\n"
        "Analytic results. The grid potential of one oxygen atom reproduces the Kirkland scattering factor to "
        f"{sci_text(l1['one_atom']['f_q_rel_err']['to_half'])} below 1.3 per Å and "
        f"{100 * l1['one_atom']['f_q_rel_err']['3q_to_limit']:.0f}% next to the band limit (0.125 Å pixels). Free-space "
        "propagation reproduces the spreading of a Gaussian wave, a weak cosine phase grating images as "
        "2ε sin χ(q) at 3 µm underfocus, and the mean potential of a water block equals the isolated-atom mean "
        f"inner potential of {mip['V0_isolated_atoms_094']:.2f} V at 0.94 g/cm³, which is a phase shift of "
        f"{mip['phase_mrad_per_A_094']:.1f} mrad per Å, or 2π every {mip['thickness_for_2pi_nm_094']:.0f} nm. "
        "The exit intensity plus the intensity removed by the absorptive term equals the incident flux to "
        f"{sci_text(abs(l2['conservation']['total_minus_one']))}, 1% of the absorbed part.\n\n"
        "Code against code. Our engine agrees with abTEM to "
        f"{sci_text(l2['potential_vs_abtem']['infinite']['err'])} for the projected potential and "
        f"{sci_text(l2['exit_wave_vs_abtem']['err'][0])} for the exit wave of 20 Å of water and protein, inside the 10 mrad "
        "imaging band at 0.05 Å pixels. The transmission of our multislice through 25 to 800 nm of water gives a "
        f"mean free path for scattering outside 10 mrad of {min(mfp['multislice_nm']) / 1000:.2f} to "
        f"{max(mfp['multislice_nm']) / 1000:.2f} µm, and a separate first-Born calculation on the scene's water "
        f"gives {mfp['born_interference_nm_094'] / 1000:.2f} µm. Interference between neighboring molecules matters "
        f"here: independent atoms give {mfp['born_independent_nm_094'] / 1000:.2f} µm. Against 0.625 Å slices, our "
        "2.5 Å slices change the image by 1.0 to 1.5%; against 0.05 Å pixels, 0.25 Å pixels change it by 0.8 to "
        "8.7%.\n\n"
        "These tests have already caught errors. Our first water kept 14% of the amplitude of its 3.16 Å seeding "
        "grid, which showed up as sharp spots. The next version kept 0.13%, invisible in any thin slab, but with "
        "the same phase at every depth, so the spots grew with thickness: 30 times the diffuse level in the "
        "25 nm benchmark lamella, and several hundred times expected at 800 nm. A random offset for every grid "
        "row fixed it (backup slide).\n\n"
        "Experiment is mostly open. Two anchors can be compared today. The mean inner potential: isolated "
        f"atoms give {mip['V0_isolated_atoms_0997']:.2f} V for liquid water, and Yesibolati et al. (PRL 2020) "
        f"measured 4.48 ± 0.19 V, so our potential is {100 * mip['isolated_over_measured']:.0f}% high, "
        f"{mip['n_sigma']:.1f} times their uncertainty (equivalently, the measurement is 8% below isolated atoms, as on "
        "the sample potential backup slide). The attenuation length of the zero-loss beam through the aperture: "
        "Rice et al. (JSB 2018) measured 322 ± 6 nm on a Krios at 300 kV with a 100 µm objective aperture and a 20 eV slit. Losses "
        "outside the aperture and in the slit add as rates. Our multislice loses electrons outside 10 mrad with a "
        f"mean free path of {ms10['engine_mean_nm'] / 1000:.2f} µm and outside 14.1 mrad with "
        f"{ms14['engine_mean_nm'] / 1000:.2f} µm. With their inelastic mean free path for a 20 eV slit, L_in = 435 ± 30 nm, "
        f"this gives {ms10['with_20eV_slit_nm']:.0f} nm at 10 mrad and {ms14['with_20eV_slit_nm']:.0f} nm at "
        "14.1 mrad. Rice does not state the aperture angle, so the slide says consistent rather than pass: their "
        "value matches ours for any angle between about 9 and 13 mrad, which is plausible but not confirmed. "
        "Their remark that the Krios without a filter passes information to about 1.4 Å would mean 14.1 mrad. Their attenuation length without an energy filter, 3.3 µm, came from ice of only 15 to 20 nm and "
        "would need about 23 mrad in our model, so it does not fit the same aperture.\n\n"
        "The inelastic mean free path L_in is an input to our model, not a test, and the values in use differ: 395 nm "
        "(Rice et al. 2018, 15 eV slit, thickness from tomography), and 314 nm for ice at 0.93 g/cm³, which "
        "Dickerson et al. (Ultramicroscopy 2022) took from Yesibolati et al. (Nanoscale 2020). We "
        "have not compared the Thon rings of pure amorphous ice (McMullan, Vinothkumar and Henderson 2015), or the "
        "fading with defocus of the gold 111 reflection for energy-loss electrons through 2000 Å of carbon, which "
        "Dickerson et al. measured and reproduced with multislice (5600 ± 800 Å measured against 5800 Å simulated "
        "at 9 eV). Our model does not yet image energy-loss electrons. We found no equivalent measurement for a "
        "protein in ice of known thickness.\n\n"
        "We propose a public reference: the benchmark scene, regenerated from its code and seed (about 70 MB of "
        "inputs, against 7 to 10 GB for the atoms with water), one stated set of imaging conditions (300 kV, "
        "C_s 2.7 mm, 3 µm underfocus at the mid-plane, 10 mrad aperture, 0.244 Å pixels, 2.5 Å slices, 25 to "
        "800 nm), and reference images and exit waves for every forward model, about 3.5 GB per sample "
        "representation and water seed in float32. Any group could then test its own code against the same "
        "numbers, with the measured anchors as the experimental part of the same test set."))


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
