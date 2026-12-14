"""Build the protein slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 6 ("Sample: Protein Representation") and 14 ("Learned Surrogates: Coarse Graining Proteins")
of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only), adds the figures from fig_representation.py and
fig_stamp.py, a native table, a native-shape sketch, bullets and speaker notes. Never edits the source deck.
Numbers come from numbers.json (written by slide_numbers.py from the saved runs).
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_protein_<version>.pptx
"""
from __future__ import annotations

import json
import math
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

HERE = Path(__file__).resolve().parent
TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "protein"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_protein_{VERSION}.pptx"
N = json.loads((Path.home() / "data/icecore/talk/protein/numbers.json").read_text())

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
DARKBLUE = RGBColor(0x0F, 0x4A, 0x96)
GREY = RGBColor(0x8C, 0x8C, 0x8C)
RULE = RGBColor(0xB0, 0xB0, 0xB0)
BODY = RGBColor(0xEE, 0xF1, 0xF4)
BODY_LINE = RGBColor(0x9A, 0xA5, 0xB1)
SLICE = RGBColor(0x9A, 0xA5, 0xB1)

FIG_Y, FIG_H = 1.1, 4.45
TEXT_Y = 6.2           # one take-home line: the only text at the bottom (FEEDBACK rule 11, v06)
LEDE_Y = 1.0           # plain sentences under the title (what is shown, definitions, cost)


# ---------------------------------------------------------------- helpers (as talk/sample_potential)
def emu(v):
    return Emu(int(round(v * 914400)))


def fill(shape, rgb, line=None, line_w=1.0, dash=False):
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
        if dash:
            shape.line.dash_style = MSO_LINE.DASH
    shape.shadow.inherit = False
    return shape


def no_fill(shape, line, line_w=1.25, dash=False):
    shape.fill.background()
    shape.line.color.rgb = line
    shape.line.width = Pt(line_w)
    if dash:
        shape.line.dash_style = MSO_LINE.DASH
    shape.shadow.inherit = False
    return shape


def rect(slide, x0, y0, x1, y1, shape=MSO_SHAPE.RECTANGLE):
    return slide.shapes.add_shape(shape, emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0))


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
        f.bold = "b" in st
        if "s" in st:
            r._r.get_or_add_rPr().set("baseline", "-25000")
        if "p" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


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


def lede(slide, lines, size=16, x=0.35, y=LEDE_Y, w=12.6):
    """Plain sentences at the top of the slide, one paragraph each, no bullets."""
    tb = textbox(slide, x, y, w, 0.34 * len(lines) + 0.05)
    for i, runs in enumerate(lines):
        p = tb.text_frame.paragraphs[0] if i == 0 else tb.text_frame.add_paragraph()
        add_runs(p, runs, size)
    return tb


def picture(slide, name, y=FIG_Y, h=FIG_H, right=13.05):
    pic = slide.shapes.add_picture(str(FIGS / name), emu(0), emu(y), height=emu(h))
    pic.left = Emu(int(right * 914400) - pic.width)
    return pic


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def arrow_down(slide, cx, y0, y1, rgb=GREY, w=0.26):
    a = slide.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, emu(cx - w / 2), emu(y0), emu(w), emu(y1 - y0))
    return fill(a, rgb)


def about(x):
    """Two significant figures with separators, as slide_numbers.about."""
    e = int(math.floor(math.log10(abs(x))))
    return f"{round(x, 1 - e):,.0f}"


def sig1(x):
    """One significant figure (timings from a shared CPU)."""
    e = int(math.floor(math.log10(abs(x))))
    v = round(x, -e)
    e = int(math.floor(math.log10(abs(v))))          # 0.099 rounds to 0.1: one figure, not "0.10"
    return f"{v:.{max(0, -e)}f}"


def fmt(n):
    return f"{n:,.0f}"


# ---------------------------------------------------------------- slide 1
def slide_representation(s):
    r = N["rep"]
    lam = r["lamella"]
    # every claim on the slide is checked against the numbers here (pass line 10%, 10% / N for averages)
    assert lam["20A_beads"] < 0.1 < min(lam["7A_beads"], lam["3A_beads"]), "coarse-grained bullet"
    assert lam["20A_map20"] > 0.1, "20 A map bullet"
    assert r["box3A_ua"] < 1e-3 < r["box3A_map3"] and r["box3A_ua"] > 1e-5, "averages bullet"
    cols = [(0.35, 1.45, PP_ALIGN.LEFT), (1.7, 1.7, PP_ALIGN.RIGHT), (3.45, 0.75, PP_ALIGN.RIGHT),
            (4.25, 0.8, PP_ALIGN.RIGHT), (5.2, 1.35, PP_ALIGN.LEFT)]
    head = ["", "Per 20S", "Make", "Build", "Input"]
    rows = [["Coarse-grained", f"{fmt(r['beads'])} beads", "", f"{sig1(r['build_beads'])}×", "residues"]]
    for d in ("20", "7", "3"):
        rows.append([f"Map at {d} Å", f"{fmt(r['vox' + d])} voxels", f"{sig1(r['make_map' + d])}×",
                     f"{sig1(r['build_map' + d])}×", "EM map"])
    rows += [["United atom", f"{fmt(r['ua'])} atoms", "", f"{r['build_ua']:.1f}×", "atomic model"],
             ["All atoms + H", f"{fmt(r['all'])} atoms", "", "1", "model + H"]]
    assert r["box3A_ua"] > 1e-5 and abs(r["build_ua"] - 1) < 0.05, "lede: united atoms fail N = 10,000, H costs the same"
    lede(s, ["Errors of each protein model against all atoms with explicit H; everything else the same",
             "Averages of 10,000 at 3 Å: united atoms exceed 10% / N of the shot noise of one tilt; explicit H costs "
             "the same"])
    y0, dy = 1.8, 0.36
    for (x, w, al), h in zip(cols, head):
        label(s, x, y0, w, 0.34, h, 14, INK2, al)
    line(s, 0.4, y0 + 0.4, 6.45, y0 + 0.4, RULE, 1.0)
    for i, row in enumerate(rows):
        y = y0 + 0.47 + i * dy
        for (x, w, al), txt in zip(cols, row):
            label(s, x, y, w, 0.34, txt, 14, BLACK, al)
    yb = y0 + 0.47 + len(rows) * dy
    line(s, 0.4, yb - 0.03, 6.45, yb - 0.03, RULE, 1.0)
    caption = [f"Time against all atoms: {r['t_all']:.2f} s for one 20S on an M3 Max CPU",
               f"Make: the map from an atomic model; build: all {r['slices']} slice potentials",
               f"Beads: {sig1(r['build_beads'])}× slower only because each bead type needs its own FFT"]
    defs = ["Coarse-grained: one bead per residue, at its centre of mass",
            "Map at d: atomic potential blurred to half amplitude at 1/d",
            "United atom: each H merged into the heavy atom it is bonded to"]
    for i, t in enumerate(caption + defs):
        label(s, 0.35, yb + 0.02 + i * 0.27 + (0.1 if i >= len(caption) else 0), 6.25, 0.3, t, 14, BLACK)
    picture(s, "fig_representation.png", y=1.78, h=4.3)
    bullets(s, ["Coarse-grained proteins: under 10% of the shot noise of one tilt only at 20 Å; finer needs atoms"])
    notes(s, N["notes_rep"])


# ---------------------------------------------------------------- slide 2
def molecule_column(s, cx, title, stamps, n_slices=0, top=3.0, h=1.95):
    """One column of the sketch: beam arrow, molecule outline, slices or stamps. Beam is vertical."""
    w, bot = 1.25, top + h
    arrow_down(s, cx, top - 0.65, top - 0.12)
    body = rect(s, cx - w / 2, top, cx + w / 2, bot, MSO_SHAPE.ROUNDED_RECTANGLE)
    body.adjustments[0] = 0.32
    if stamps == 0:
        fill(body, BODY, BODY_LINE, 1.25)
        for k in range(n_slices + 1):
            y = top - 0.12 + k * (bot - top + 0.24) / n_slices
            line(s, cx - w / 2 - 0.22, y, cx + w / 2 + 0.22, y, SLICE, 1.0, dash=True)
    else:
        no_fill(body, BODY_LINE, 1.25, dash=True)
        h = (bot - top) / stamps
        for k in range(stamps):
            yc = top + (k + 0.5) * h
            bar = rect(s, cx - w / 2 - 0.12, yc - 0.06, cx + w / 2 + 0.12, yc + 0.06)
            fill(bar, DARKBLUE)
            if k > 0:
                line(s, cx - w / 2 - 0.2, top + k * h, cx + w / 2 + 0.2, top + k * h, SLICE, 1.0, dash=True)
    label(s, cx - 0.95, bot + 0.12, 1.9, 0.4, title, 17, BLACK, PP_ALIGN.CENTER)


def slide_stamp(s):
    st = N["stamp"]
    s.shapes.title.text = "Surrogates: Precomputed Protein Stamps"          # nothing is learned (v06 review)
    k100 = max(st["Kmax_3A_N100_20S"], st["Kmax_3A_N100_ribo"])
    k20, kr = st["Kmax_3A_N10000_20S"], st["Kmax_3A_N10000_ribo"]
    assert k100 == 2 and k20 < 900 and kr < 900 and st["n_orient_20S"] == st["n_orient_ribo"], "stamp counts"
    assert st["copy_ms"]["2"] < st["atoms_deposit_ms"] < st["copy_ms"]["8"], "take-home: faster only up to 2"
    assert 3 * st["copy1_ms"] > st["atoms_deposit_ms"], "take-home: 3 stamps slower than atoms"
    lede(s, ["Stamp: the all-atom projected potential of a molecule, or of a slab of it, precomputed per beam direction; "
             "not coarse-grained",
             f"3 Å, worst of {st['n_orient_20S']} directions, under 10% / N of the shot noise of one tilt: {k100} stamps "
             f"for N = 100, {k20} to {kr} for 10,000",
             f"Make, M3 Max CPU, 20S: {st['make_s']:.1f} s per beam direction; about {st['make_set_h']['3']:.0f} h for the "
             f"{st['dirs']['3']:,.0f} directions a 3 Å set needs",
             f"Place one copy, M3 Max CPU: {st['copy1_ms']:.0f} ms per stamp, against {st['atoms_deposit_ms']:.0f} ms to "
             "spread the 20S atoms onto the slice grid"])
    molecule_column(s, 1.15, "Multislice", 0, n_slices=12)
    molecule_column(s, 3.1, "1 stamp", 1)
    molecule_column(s, 5.05, "2 stamps", 2)
    ys = 3.0 + 1.95 + 0.47
    label(s, 0.05, ys, 2.2, 0.35, f"20S: {st['slices_20S']} slices", 14, INK2, PP_ALIGN.CENTER)
    label(s, 2.15, ys, 1.9, 0.35, "one phase grating", 14, INK2, PP_ALIGN.CENTER)
    label(s, 4.1, ys, 1.9, 0.35, "each at its depth", 14, INK2, PP_ALIGN.CENTER)
    picture(s, "fig_stamp.png", y=2.45, h=3.65)
    bullets(s, [f"Stamps place faster than atoms only up to {k100} per molecule: enough for N = 100 at 3 Å, not 10,000"])
    notes(s, N["notes_stamp"])


def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    keep = {6, 14}
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in keep:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s1, s2 = prs.slides[0], prs.slides[1]
    assert s1.shapes.title.text == "Sample: Protein Representation", s1.shapes.title.text
    assert s2.shapes.title.text.startswith("Learned Surrogates: Coarse Graining"), s2.shapes.title.text   # source deck
    slide_representation(s1)
    slide_stamp(s2)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
