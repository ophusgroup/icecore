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
TEXT_Y = 6.24          # one take-home line: the only text at the bottom (FEEDBACK rule 11, v06)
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
    tb = textbox(slide, x, y, w, 0.56 * len(items))       # CONVENTIONS: top 6.24 in, height 0.56 in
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
    b = r["l40s"]["build_ms"]
    # every claim on the slide is checked against the numbers here (pass line 10%, 10% / N for averages)
    assert lam["20A_beads"] < 0.1 < min(lam["7A_beads"], lam["3A_beads"]), "coarse-grained take-home"
    assert lam["20A_map20"] > 0.1, "20 A map"
    assert r["box3A_ua"] < 1e-3 < r["box3A_map3"] and r["box3A_ua"] > 1e-5, "averages line"
    assert abs(r["l40s"]["ua_ratio"] - 1) < 0.05 and abs(r["build_ua"] - 1) < 0.05, "lede: protein H costs the same"
    cols = [(0.35, 1.6, PP_ALIGN.LEFT), (2.05, 3.0, PP_ALIGN.LEFT), (5.05, 1.4, PP_ALIGN.RIGHT)]
    head = ["", "Per 20S proteasome", "Build, L40S"]
    rows = [["Coarse-grained", f"{fmt(r['beads'])} beads, 1 per residue", ms(b["beads"])]]
    for d in ("20", "7", "3"):
        rows.append([f"Map at {d} Å", f"{fmt(r['vox' + d])} voxels", ms(b["map" + d])])
    rows += [["United atom", f"{fmt(r['ua'])} heavy atoms, H merged", ms(b["ua"])],
             ["All atoms + H", f"{fmt(r['all'])} atoms", ms(b["all"])]]
    lede(s, ["Error of each protein model against all atoms plus explicit H, with everything else the same",
             "For averages of N = 10,000 at 3 Å, united atoms exceed 10% / N of the shot noise of one tilt; "
             "protein H costs the same"])                   # water H costs 17% more (deck slide 12)
    y0, dy = 1.85, 0.37
    for (x, w, al), h in zip(cols, head):
        label(s, x, y0, w, 0.34, h, 14, INK2, al)
    line(s, 0.4, y0 + 0.4, 6.45, y0 + 0.4, RULE, 1.0)
    for i, row in enumerate(rows):
        y = y0 + 0.47 + i * dy
        for (x, w, al), txt in zip(cols, row):
            label(s, x, y, w, 0.34, txt, 14, BLACK, al)
    yb = y0 + 0.47 + len(rows) * dy
    line(s, 0.4, yb - 0.03, 6.45, yb - 0.03, RULE, 1.0)
    caption = ["Map at d: atomic potential blurred to resolution d",
               "Build: one 20S proteasome in a lamella, one L40S GPU (estimate)",
               "Beads cost more only because each bead type needs its own FFT"]
    for i, t in enumerate(caption):
        label(s, 0.35, yb + 0.06 + i * 0.29, 6.25, 0.3, t, 14, BLACK)
    picture(s, "fig_representation.png", y=1.78, h=4.3)
    bullets(s, ["Coarse-grained proteins: under 10% of the shot noise of one tilt only at 20 Å; finer needs atoms"])
    notes(s, N["notes_rep"])


def ms(t):
    """Build-time estimate in ms: two significant figures from 10 ms, below that one."""
    return f"{about(t)} ms" if t >= 10 else f"{sig1(t)} ms"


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
    g = st["l40s"]["20S"]
    s.shapes.title.text = "Surrogates: Precomputed Protein Stamps"          # nothing is learned (v06 review)
    k100 = max(st["Kmax_3A_N100_20S"], st["Kmax_3A_N100_ribo"])
    k20, kr = st["Kmax_3A_N10000_20S"], st["Kmax_3A_N10000_ribo"]
    assert k100 == 2 and k20 > 2 and kr > 2 and st["n_orient_20S"] == st["n_orient_ribo"], "stamp counts"
    assert st["copy_ms"]["2"] < st["atoms_deposit_ms"] < st["copy_ms"]["8"], "take-home: faster only up to 2"
    assert 3 * st["copy1_ms"] > st["atoms_deposit_ms"], "take-home: 3 stamps slower than atoms"
    assert round(st["place_ratio"]) == 2, "lede: placing a copy 2x faster"
    dirs = round(g["dirs_3A"], -3)
    set_min = 5 * round(g["set_3A_min"] / 5)                                 # estimate: nearest 5 min
    lede(s, [f"Stamp: all-atom projected potential of a molecule for one beam direction; 3 Å needs about "
             f"{dirs:,.0f} directions",
             f"Making them: about {set_min:.0f} min per 20S proteasome on one L40S GPU (estimate); placing a copy: "
             f"{st['place_ratio']:.0f}× faster than its atoms"])
    molecule_column(s, 1.15, "Multislice", 0, n_slices=12)
    molecule_column(s, 3.1, "1 stamp", 1)
    molecule_column(s, 5.05, "2 stamps", 2)
    ys = 3.0 + 1.95 + 0.47
    label(s, 0.05, ys, 2.2, 0.35, "2.5 Å slices", 14, INK2, PP_ALIGN.CENTER)
    label(s, 2.15, ys, 1.9, 0.35, "one phase grating", 14, INK2, PP_ALIGN.CENTER)
    label(s, 4.1, ys, 1.9, 0.35, "each at its depth", 14, INK2, PP_ALIGN.CENTER)
    picture(s, "fig_stamp.png", y=2.45, h=3.65)
    bullets(s, [f"One stamp places {st['place_ratio']:.0f}× faster than atoms, so 1 or {k100} stamps pay: averages of 100 "
                "at 3 Å, not 10,000"])
    notes(s, N["notes_stamp"])


# ---------------------------------------------------------------- slide 3 (backup): radiation damage
ORANGE = RGBColor(0xE0, 0x6A, 0x1F)
DMG = json.loads((Path.home() / "data/icecore/talk/protein/damage.json").read_text())
BANDS3 = ("20A", "7A", "3A")


def err_txt(v):
    """Error in % of the shot noise of one tilt: 0 under 0.01%, one significant figure under 1%, else two."""
    v = 100 * v
    if v < 0.01:
        return "0"
    if v < 1:
        return sig1(v)
    return f"{round(v, 1 - int(math.floor(math.log10(v)))):.{0 if v >= 10 else 1}f}"


def ladder(s, x0, title, rows, size=13):
    """One half of the damage slide: rung name, tilt 1 and tilt 41 in three bands, cost against a static tilt.
    rows: (name runs, tilt-1 values or text, tilt-41 values or text, cost, estimate?)."""
    wn, wc, wcost = 2.05, 0.6, 0.5
    xs1 = [x0 + wn + i * wc for i in range(3)]
    xs41 = [x0 + wn + 3 * wc + 0.1 + i * wc for i in range(3)]
    xc = x0 + wn + 6 * wc + 0.1
    y0 = 1.85
    label(s, x0, y0, wn, 0.34, title, 16, BLACK)
    label(s, xs1[0], y0, 3 * wc, 0.3, "Tilt 1", size, INK2, PP_ALIGN.CENTER)
    label(s, xs41[0], y0, 3 * wc, 0.3, "Tilt 41", size, INK2, PP_ALIGN.CENTER)
    label(s, xc - 0.1, y0, wcost + 0.15, 0.3, "Cost", size, INK2, PP_ALIGN.RIGHT)
    for xs in (xs1, xs41):
        for x, b in zip(xs, ("20 Å", "7 Å", "3 Å")):
            label(s, x - 0.1, y0 + 0.28, wc + 0.1, 0.3, b, size, INK2, PP_ALIGN.RIGHT)
    line(s, x0 + 0.05, y0 + 0.64, xc + wcost + 0.02, y0 + 0.64, RULE, 1.0)
    dy = 0.4
    for i, (name, t1, t41, cost, est) in enumerate(rows):
        y = y0 + 0.72 + i * dy
        label(s, x0, y, wn, 0.34, name, size, BLACK)
        for xs, v in ((xs1, t1), (xs41, t41)):
            if v is None:
                continue
            if isinstance(v, str):
                tb = label(s, xs[0] - 0.05, y, 3 * wc + 0.1, 0.34, v, size, INK2, PP_ALIGN.RIGHT)
                tb.text_frame.paragraphs[0].runs[0].font.italic = est
                continue
            for x, b in zip(xs, BANDS3):
                tb = label(s, x - 0.15, y, wc + 0.15, 0.34, err_txt(v[b]), size, ORANGE if v[b] >= 0.1 else BLACK,
                           PP_ALIGN.RIGHT)
                tb.text_frame.paragraphs[0].runs[0].font.italic = est
        label(s, xc - 0.1, y, wcost + 0.15, 0.34, cost, size, BLACK, PP_ALIGN.RIGHT)
    yb = y0 + 0.72 + len(rows) * dy
    line(s, x0 + 0.05, yb - 0.04, xc + wcost + 0.02, yb - 0.04, RULE, 1.0)
    return yb


def slide_damage(s):
    D = DMG
    s.shapes.title.text = "Sample: Radiation Damage, Ice and Protein"
    nv, ej, sp, th, bu = D["none_vs_env"], D["env_vs_jumps_tilt1"], D["specific"], D["thinning"], D["bubbles"]
    c = D["cost"]
    # claims checked against the numbers
    assert max(th["tilt_41"][b] for b in BANDS3) < 0.1, "ice thinning under 10% at tilt 41"
    assert max(sp["tilt_1"][b] for b in BANDS3) < 1e-3 and max(sp["tilt_41"][b] for b in BANDS3) < 1e-3, "specific small"
    assert min(nv["tilt_1"][b] for b in BANDS3) > 0.1 / 1000 and max(nv["tilt_1"][b] for b in BANDS3) > 0.1 / 50, \
        "envelope needed for averages over 50 (10% / N at tilt 1)"
    assert 80 < bu["t7_onset_300kv"] < 100 and 150 < bu["leapman_onset_300kv"] < 250 and D["disulfides"] == 0
    assert 3 <= round(c["water_x"]) <= 4 and round(c["frames_x"]) == 6 and abs(c["static_s"] - 34) < 1
    lede(s, ["Error in % of the shot noise of one tilt from leaving each effect out: 100 nm lamella, one 20S "
             "proteasome, 41 tilts of 3 e/Å²",
             "Cost: × a static tilt, 34 s on one L40S GPU; italic: estimate; orange: 10% or more; 0: under 0.01%"])
    ne = [("Envelope exp(−N / 2N", ""), ("e", "s"), (")", "")]
    ice = [("No damage", None, None, "1", False),
           ("Thinning", th["tilt_1"], th["tilt_41"], "≈1", True),
           ([("H", ""), ("2", "s"), (" bubbles", "")], "0", "visible if reached", "≈3", True),
           ("Radiolysis chemistry", None, "not modeled", "", False)]
    prot = [("No damage", None, None, "1", False),
            (ne, nv["tilt_1"], nv["tilt_41"], "≈1", False),
            ("Atom jumps, per frame", ej, "not run", "≈6", False),
            ("Carboxyl, S loss", sp["tilt_1"], sp["tilt_41"], "≈1", True),
            ([("Mass loss, H", ""), ("2", "s")], "0", "with bubbles", "≈1", True)]
    yb = ladder(s, 0.3, "Ice", ice)
    defs_ice = ["Thinning: 100 Å per 170 e/Å² at 300 kV (Wright 2006), 71 Å by 120 e/Å²",
                f"Bubbles: from about {round(bu['t7_onset_300kv'], -1):.0f} to {round(bu['leapman_onset_300kv'], -2):.0f} e/Å² "
                "at 300 kV (estimate); far more in pure ice",
                "Bubble cost: ≈3× with atomic water, ≈1× with continuum water"]
    yp = ladder(s, 6.8, "Protein", prot)
    defs_prot = [[("N: dose so far; N", ""), ("e", "s"), (": critical dose, 39, 9.1, 4.3 e/Å² at 20, 7, 3 Å", "")],
                 [("Carboxyl: Asp/Glu lose CO", ""), ("2", "s"), (" over about 50 e/Å² (estimate); no S–S bonds", "")],
                 [("Mass loss: H", ""), ("2", "s"), (" gathers in bubbles, so it starts with them", "")]]
    yd = max(yb, yp) + 0.05
    for x, defs in ((0.3, defs_ice), (6.8, defs_prot)):
        for i, t in enumerate(defs):
            label(s, x, yd + i * 0.29, 6.3, 0.3, t, 13, BLACK)
    bullets(s, ["Protein: add the damage envelope (≈1×); ice: thinning is small, bubbles start near "
                f"{round(bu['t7_onset_300kv'], -1):.0f} e/Å²"])
    notes(s, notes_damage(D))


def notes_damage(D):
    sp, bu = D["specific"], D["bubbles"]
    sh = D["share"]
    return "\n".join([
        "- Reused from the motion run (one L40S): 20S proteasome signal 0.71, 0.25, 0.099; no damage against the "
        "envelope; atom jumps against the envelope at tilt 1 (tilt 41 not run). The envelope is the same in every copy "
        "(an average of N needs 10% / N); jumps differ between copies and average out",
        "- Envelope: Grant and Grigorieff 2015, eLife 4:e06980, doi 10.7554/eLife.06980. Asp/Glu: Bartesaghi et al. "
        "2014, PNAS, doi 10.1073/pnas.1402809111, three residues lost 10, 22, 26% of their density from 10 to 30 e/Å², "
        "so a dose constant of about 50 e/Å² (30 to 100, estimate); Hattne et al. 2018, Structure 26:759, doi 10.1016/j.str.2018.03.021 (abstract only); "
        "S loss: no cryo-EM dose found, given the same constant",
        f"- Specific damage (estimate): {D['n_asp'] + D['n_glu']} Asp/Glu lose C + 2 O, {D['n_met'] + D['n_cys']} "
        f"Met/Cys lose S, at random with p = 1 − exp(−N / {D['dc_carboxyl']:.0f}); "
        f"{100 * sh['carboxyl']['3A']['power_share']:.1f}% and {100 * sh['sulfur']['3A']['power_share']:.1f}% of the "
        f"scattering power at 3 Å; same in every copy at tilt 1: {100 * sp['tilt_1']['7A_systematic']:.3f}% at 7 Å, under "
        f"10% / N up to about {round(0.1 / sp['tilt_1']['7A_systematic'], -2):,.0f} copies",
        "- Thinning: Wright et al. 2006, J Struct Biol 153:241, doi 10.1016/j.jsb.2005.12.003, as cited by McMullan "
        "et al. 2015, Ultramicroscopy 158:26, doi 10.1016/j.ultramic.2015.05.017; error = thinning / 1000 Å × water "
        "texture power",
        f"- Bubbles: {bu['t7_onset_120kev']:.0f} e/Å² at 120 keV in T7 phage cores, 3× later with 10 min gaps (Cheng "
        "et al. 2014, J Struct Biol, doi 10.1016/j.jsb.2013.12.004); about 10⁴ e/nm² at 100 keV in hydrated liver "
        "and BSA, much higher in pure water (Leapman and Sun 1995, Ultramicroscopy 59:71, doi 10.1016/0304-3991(95)00019-W); "
        "scaled to 300 kV by 1/β², a 40 nm bubble is visible in the image",
    ])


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
    s3 = prs.slides.add_slide(s1.slide_layout)                 # backup: radiation damage, same layout as slide 1
    for ph in list(s3.placeholders):
        if ph.placeholder_format.idx != 0:                      # keep the title only
            ph._element.getparent().remove(ph._element)
    slide_damage(s3)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
