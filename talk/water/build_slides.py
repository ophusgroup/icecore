"""Build the water slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 5 ("Sample: Water Representation") and 13 (retitled "Surrogates: Bulk Water as a Random Field") of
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
# One take-home line at top 6.24 in, height 0.56 in; all other content stays
# above 6.12 in so nothing reaches the Stanford logo at 6.97 in (CONVENTIONS, Dec 14). check_layout.py checks this.
TAKE_Y, TAKE_H = 6.24, 0.56
BOX_BG, BOX_LINE = RGBColor(0xF6, 0xF4, 0xF2), RGBColor(0xDF, 0xDA, 0xD4)   # the deck's framed cost box (v17)

# Per 2.5 A slice of the 1000 x 1000 A benchmark footprint (cell1000, 800 nm lamella, 3200 slices):
# atoms from runs/cell1000m_rowc and cell1000s_rowb summary.json (identical atom counts in both runs).
ATOMS_ALL, ATOMS_SOLUTE, SLICES = 790_072_178, 204_183_254, 3200
WATER_ATOMS_PER_SLICE = (ATOMS_ALL - ATOMS_SOLUTE) / SLICES          # 183k
# Clean per-slice timings (time_water.py on one unshared GPU); none are shown until this file exists.
# Continuum water against atomic water on the benchmark rows (continuum_error.py, then fig_continuum.py writes this).
CE = json.loads((DATA / "talk" / "water" / "continuum_summary.json").read_text())
TIMING_FILE = DATA / "talk" / "water" / "time_water.json"
TIMING = json.loads(TIMING_FILE.read_text()) if TIMING_FILE.exists() else None
# Explicit H against united atom on one L40S (estimate): potential build per slice from the forward hydrogen study with the MIP fix
# (runs/hydrogen_study_mip, 100 nm = 400 slices, water and proteins built separately) plus the multislice step from
# time_water.json. United atom speeds up the water potential 2.4x; the protein potential hardly changes.
HS = json.loads((DATA / "forward" / "runs" / "hydrogen_study_mip" / "summary.json").read_text())
HS_SLICES = 1000 / 2.5
L40S = {m: (HS["water_1000"]["potential_s"][m] + HS["macromolecules_1000"]["potential_s"][m]) / HS_SLICES
        for m in ("ex", "ua")}
# Times to quote (forward README "HPC times", commit 9efa281; forward/hpc_times.json): one L40S GPU and 32 CPU
# threads, one 200 nm image of the benchmark cell (100 x 100 nm field, 4096^2, 800 slices). No Mac numbers.
HPC = json.loads((Path(__file__).resolve().parents[2] / "forward" / "hpc_times.json").read_text())
HPC_SLICES = 800
WATER_MAKE_S = HPC["water"]["l40s_s_200nm"]                                # about 2 min on 32 CPU threads
RUNG5_S = HPC["rungs"]["5 absorptive multislice"]["l40s_s"]                # 34 s on one L40S
_EH = HPC["explicit_h_vs_united_atom"]
# Thermal vibration. Benchmark atoms are static (forward README; water displaced once by 0.05 A per axis in
# scene/water.py, part of the frozen arrangement). Ice O at 50 to 100 K: u_rms = 0.12 A per axis, mostly zero-point
# motion (Herrero & Ramirez 2011, PRB 84:224112; talk/deck/LITERATURE.md). Contrast lost to vibration at 3 A:
# 1 - exp(-2 pi^2 u^2 q^2) = 1 - exp(-B / (4 d^2)), B = 8 pi^2 u^2 = 1.1 A^2.
U_VIB = 0.12                                                         # A per axis, ice O
DW_LOSS = {d: 1 - math.exp(-2 * math.pi ** 2 * U_VIB ** 2 / d ** 2) for d in (3.0, 7.0)}   # 3.1%, 0.6%
# Forward frozen-phonon test (forward README "Thermal vibration", commit a7afac1; runs/phonon_effect_lit): cell1000 row c
# seed 1, rung 5 (rung 4 the same), Einstein model, 12 configurations, u = 0.12 A heavy atoms and 0.16 A H per axis,
# one unshared L40S. Over the shot noise power of one tilt: bias = static atoms against the thermal average
# (systematic), var = one configuration against the thermal average. Frozen phonons with N configurations are closer
# to the thermal average than static atoms only when var / N < bias.
_PH = json.loads((DATA / "forward" / "runs" / "phonon_effect_lit" / "phonon_effect.json").read_text())
_PR = _PH["results"][0]
PHONON = dict(u=_PR["u_A"], u_h=_PR["u_H_A"], configs=_PR["configs"], static_s=_PH["wall_static_s"],
              config_s=_PR["wall_one_s"], rows={int(r["thickness_nm"]): r for r in _PR["rows"] if r["rung"] == 5})
PHONON["break_even"] = {t: r["var_over_shot"]["3A"] / r["bias_over_shot"]["3A"] for t, r in PHONON["rows"].items()}
# Why continuum water misses more in the pure-water test (slide 2) than on the benchmark (slide 1): the benchmark
# lamella is 75.6% water (forward README, row b: continuum water fraction on a 50 A mid-plane slab), and the surrogate
# test used isolated-atom water; the MIP fix scales water noise power by f(q)^2 = 0.92 at 3 A.
WATER_FRAC = 0.756
F2_3A = (1 - 0.079 * math.exp(-((1 / 3) / 0.42) ** 2)) ** 2           # bonding factor f(q) at 3 A, squared: 0.92


def sig2(v):
    """Two significant figures, plain: 312 -> 310, 8.1 -> 8.1."""
    return f"{float(f'{v:.2g}'):g}"


def ms(v):
    return f"{v * 1e3:.0f} ms" if v >= 0.0095 else f"{v * 1e3:.1f} ms"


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
    """items: list of (runs, size, color) or (runs, size, color, space before in pt), one paragraph each."""
    tb = textbox(slide, x, y, w, 0.3 * len(items) + 0.1, align)
    tf = tb.text_frame
    for i, item in enumerate(items):
        runs, size, color = item[:3]
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        if len(item) > 3:
            p.space_before = Pt(item[3])
        add_runs(p, runs, size, color)
    return tb


def no_effects(shape):
    """No theme shadow on a shape (an empty effect list, as in the assembled deck)."""
    spPr = shape._element.spPr
    for e in spPr.findall(qn("a:effectLst")):
        spPr.remove(e)
    etree.SubElement(spPr, qn("a:effectLst"))
    return shape


def take_home(slide, text, size=20, x=0.35, y=TAKE_Y, w=12.6, h=TAKE_H):
    """One take-home line, the deck's standard style (as in talk/mip): square Wingdings bullet, 150% spacing, no fill,
    no label. Deck rule (CONVENTIONS, PowerPoint for Mac): top 6.24 in, height 0.56 in, clear of the logo at 6.97 in."""
    tb = textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.MIDDLE)
    tb.name = "Take home"
    p = tb.text_frame.paragraphs[0]
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", "228600")
    pPr.set("indent", "-228600")
    ln = etree.SubElement(pPr, qn("a:lnSpc"))
    etree.SubElement(ln, qn("a:spcPct")).set("val", "150000")
    bf = etree.SubElement(pPr, qn("a:buFont"))
    bf.set("typeface", "Wingdings")
    bf.set("panose", "05000000000000000000")
    bf.set("pitchFamily", "2")
    bf.set("charset", "2")
    etree.SubElement(pPr, qn("a:buChar")).set("char", "§")
    add_runs(p, text, size)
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
def top_text(slide, lines, size=16, y=1.0, x=0.35, w=12.6):
    """Plain sentences under the title, one paragraph each (v04 review: text at the top, take-home at the bottom)."""
    return lines_box(slide, x, y, w, [(l, size, BLACK) for l in lines])


def slide_water(s):
    ua_err = json.loads((DATA / "talk" / "water" / "ua_water_check.json").read_text())
    ua_max = max(v[f"err_over_shot_{b}"] for v in ua_err.values() for b in ("20A", "7A", "3A"))
    bias200 = PHONON["rows"][200]["bias_over_shot"]
    n_lo, n_hi = min(PHONON["break_even"].values()), max(PHONON["break_even"].values())
    c_lo, c_hi = (n * PHONON["config_s"] / PHONON["static_s"] for n in (n_lo, n_hi))
    b_dw = {k: 8 * math.pi ** 2 * u ** 2 for k, u in (("heavy", PHONON["u"]), ("H", PHONON["u_h"]))}   # 1.1, 2.0 A^2
    n_bias = round(0.1 / max(bias200.values()), -1)                         # 10% / N passes up to N about 70
    hi = CE["contrast_too_high"]
    top_text(s, [
        "Continuum water is a uniform potential with no molecules, so the image is wrong in two ways",
        "Error: difference from atomic water, as a fraction of the shot noise of one tilt (3 e/Å²)",
    ])
    # left column: the two water models, what the small tiles are, the colors of both plots
    x0, size, y0, step = 0.35, 1.08, 1.68, 1.2
    for i, (f, name, ls) in enumerate([
            ("tile_continuum.png", "Continuum", ["no molecules", "uniform potential"]),
            ("tile_explicit.png", "Atomic", ["every O and H", f"about {WATER_MAKE_S / 60:.0f} min (CPU)", "to make 200 nm"])]):
        y = y0 + i * step
        s.shapes.add_picture(str(FIGS / f), emu(x0), emu(y), width=emu(size), height=emu(size))
        lines_box(s, x0 + size + 0.08, y - 0.02, 2.2, [(name, 17, BLACK)] + [(l, 14, INK2) for l in ls])
    lines_box(s, x0 - 0.05, y0 + 2 * step - 0.06, 3.3, [
        ("Enolase, projected potential at 3 Å", 13, INK2),
        ("Error tiles: continuum minus atomic", 13, INK2, 5), ("water (sketch)", 13, INK2)])
    for i, (b, text) in enumerate((("B6D5F8", "20 Å shapes"), ("6AAAF0", "7 Å helices"), ("257DE0", "3 Å side chains"))):
        legend_row(s, x0, 5.02 + 0.32 * i, RGBColor.from_string(b), None, text, 14)
    # two columns, one per error: what it is, the error in two particles and in an average, the plot
    w_fig, h_fig, tile, gap = 4.6, 2.42, 1.08, 0.13
    for x, head, ls, tiles, fig in (
            (3.72, "Different in every particle: averages out",
             ["Solvent noise, the water speckle, is missing", "It falls as 1 / N in an average, like shot noise"],
             ("err_speckle_1.png", "err_speckle_2.png", "err_speckle_avg.png"), "fig_err_different.png"),
            (8.45, "Same in every particle: stays in the average",
             [f"Protein contrast is {100 * hi['1000']:.0f}% too high at 100 nm,",
              f"{100 * hi['8000']:.0f}% at 800 nm; averaging never removes it"],
             ("err_contrast.png",) * 3, "fig_err_same.png")):
        lines_box(s, x, 1.62, 4.7, [([(head, "b")], 15, BLACK)] + [(l, 14, INK2) for l in ls])
        xt = x + 0.215 * w_fig                                        # tiles start at the plot's left axis
        for k, (f, name) in enumerate(zip(tiles, ("particle 1", "particle 2", "average of 100"))):
            xk = xt + k * (tile + gap)
            s.shapes.add_picture(str(FIGS / f), emu(xk), emu(2.42), width=emu(tile), height=emu(tile))
            label(s, xk - 0.25, 3.49, tile + 0.5, 0.24, name, 12.5, INK2, align=PP_ALIGN.CENTER)
        s.shapes.add_picture(str(FIGS / fig), emu(x), emu(3.69), width=emu(w_fig), height=emu(h_fig))
    take_home(s, f"Use atomic water: continuum water misses solvent noise, up to {100 * CE['solvent_max']:.0f}% "
                "of the shot noise of one tilt")
    rng = {b: f"{100 * min(v):.0f}–{100 * max(v):.0f}%" for b, v in CE["solvent_over_shot"].items()}
    sys20 = dict(zip(CE["thicknesses_A"], CE["sys1_over_shot"]["20A"]))      # the worst band for the contrast error
    cp = json.loads((DATA / "talk" / "water" / "contrast_physics.json").read_text())["800"]
    frag = [
        f"Different in every particle: speckle power falls as 1 / N, shot noise too, so the ratio holds for any N; "
        f"25 to 800 nm: 20 Å {rng['20A']}, 7 Å {rng['7A']}, 3 Å {rng['3A']} of the shot noise of one tilt",
        f"Same in every particle: one contrast factor in all three bands, {100 * hi['1000']:.0f}% too high at 100 nm, "
        f"{100 * hi['8000']:.0f}% at 800 nm; 20 Å shapes pass 10% / N to N ≈ {sig2(0.1 / sys20[1000])} at 100 nm, "
        f"{sig2(0.1 / sys20[8000])} at 800 nm",
        "Why too high: contrast is the protein wave interfering with the undeflected beam; water molecules scatter "
        f"electrons out of that beam, uniform water does not; at 800 nm the beam is {cp['beam_ratio']:.1f}× too strong, "
        f"the mean image {cp['mean_intensity_ratio']:.2f}×, contrast {cp['expected']:.2f}×",
        f"Rows {CE['rowb']} and {CE['rowc']} (2 water seeds): 300 kV absorptive multislice, 3 µm underfocus; water is a "
        "random network at 0.94 g/cm³, no hydration shells, no beam motion; united atom water (one scatterer per H₂O) "
        f"is under {100 * ua_max:.1f}% of the shot noise of one tilt from explicit; explicit H {_EH['l40s_more_pct']:.0f}% "
        "more GPU time (estimate)",
        f"Vibration: {PHONON['u']:g} Å rms O, {PHONON['u_h']:g} Å H at 100 K (Herrero & Ramírez 2011); static atoms "
        f"off by {100 * bias200['3A']:.2f}% at 3 Å, 200 nm, so they pass 10% / N to N ≈ {n_bias:.0f}; frozen phonons "
        f"beat static atoms past {n_lo:.0f} (200 nm) to {n_hi:.0f} (100 nm) configurations, {c_lo:.0f} to "
        f"{c_hi:.0f}× the L40S time; Debye-Waller factor B = 8π²u² = {b_dw['heavy']:.1f} Å² O, {b_dw['H']:.1f} Å² H "
        "(atomic vibration, not the image B-factor), not tested",
    ]
    notes(s, "\n".join("• " + f for f in frag))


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
    top_text(s, [
        "Surrogate water: no atoms; each slice is random noise with the power spectrum of atomic water",
        "Not tested yet: the shell border, beam motion, charging, the same water at every tilt",
    ])
    # side view, beam vertical (down the slide), moved down under the top text
    dy = 0.45
    xl, xr, yt, yb = 0.45, 4.25, 1.8 + dy, 4.1 + dy
    xc = 0.5 * (xl + xr)
    arrow = s.shapes.add_shape(MSO_SHAPE.DOWN_ARROW, emu(xc - 0.3), emu(1.12 + dy), emu(0.6), emu(0.62))
    fill(arrow, BLUE, 0.35)
    label(s, xc + 0.4, 1.22 + dy, 1.5, 0.4, "300 kV", 16, INK2)
    rect(s, xl, yt, xr, yb, FIELD, None, SLAB_LINE, line_w=1.25)
    for k in range(1, 12):
        y = yt + k * (yb - yt) / 12
        line(s, xl, y, xr, y, SLAB_LINE, 0.75, dash=True)
    for (cx, cy, r, amps, ph) in ((1.45, 2.62 + dy, 0.46, (0.10, 0.07, 0.04), (0.3, 1.1, 2.0)),
                                  (3.15, 3.38 + dy, 0.34, (0.12, 0.06, 0.05), (1.4, 0.2, 0.9))):
        b = blob(cx, cy, r, amps, ph)
        poly(s, offset(b, cx, cy, 0.17), SHELL, None, SLAB_LINE, 1.0)
        poly(s, b, SOLUTE, None, None)
    # border callout
    line(s, 1.45 + 0.6, 2.62 + dy - 0.37, 2.75, 2.07 + dy, DARK, 1.0)
    label(s, 2.72, 1.87 + dy, 1.6, 0.35, "border", 15, DARK)
    y = yb + 0.1
    legend_row(s, xl, y, SOLUTE, None, "Protein, all atoms")
    legend_row(s, xl, y + 0.33, SHELL, None, "Atomic water shell", line=SLAB_LINE)
    legend_row(s, xl, y + 0.66, FIELD, None, "Surrogate water, one draw per slice", line=SLAB_LINE)
    summ_f = DATA / "talk" / "water" / ("surrogate_summary_L512.json" if (DATA / "talk" / "water" / "surrogate_summary_L512.json").exists()
                                         else "surrogate_summary.json")
    S = json.loads(summ_f.read_text())
    L, t_fig = int(S["L"]), int(S["thickness_for_figure"])
    E = S["errors"]
    worst = max(E[x][b]["correlated"] for x in E for b in E[x])
    worst_ind = max(E[x]["7A"]["independent"] for x in E)
    tmax = max(int(x) for x in E) / 10
    T = TIMING["per_slice_s"] if TIMING else None
    cont3 = E[str(t_fig)]["3A"]["uniform"]
    ce3 = CE["solvent_over_shot"]["3A"][CE["thicknesses_A"].index(t_fig)]
    fy, fh = 1.7, 3.65
    err = picture(s, "fig_surrogate.png", h=fh, y=fy, right=10.1)
    label(s, err.left / 914400, fy + fh + 0.03, 6.0, 0.3,
          f"{L / 10:.0f} × {L / 10:.0f} nm field, two draws each; the benchmark lamella is "
          f"{100 * WATER_FRAC:.0f}% water", 13, INK2)
    # one 200 nm image on one L40S GPU and 32 CPU threads (forward HPC times). Surrogate water (estimate): rung 5
    # minus the water share of the potential (hydrogen study proportions) plus the surrogate draw (time_water), minus
    # binning the water atoms. Shell water and the CPU time to read the water are not counted.
    assert T, "time_water.json is needed"
    hs_ex = {k: HS[k]["potential_s"]["ex"] for k in ("water_1000", "macromolecules_1000")}
    w_pot = HPC["per_slice"]["potential_ms_per_slice"] / 1e3 * hs_ex["water_1000"] / sum(hs_ex.values())
    bin_w = WATER_ATOMS_PER_SLICE * HPC_SLICES * HPC["per_slice"]["binning_ns_per_atom"] * 1e-9
    sur_s = RUNG5_S - HPC_SLICES * (w_pot - T["surrogate"]) - bin_w
    take = f"Surrogate water: error under {100 * worst:.0f}% of the shot noise of one tilt, and no bulk water to make"
    rows = [("One 200 nm image", 15, BLACK), ("100 × 100 nm field, 4096² pixels", 13, INK2),
            ("Making atomic water", 15, BLACK, 9), (f"about {WATER_MAKE_S / 60:.0f} min, 32 CPU threads", 13, INK2),
            ("once per tilt series", 13, INK2),
            ("Absorptive multislice", 15, BLACK, 9), (f"atomic water: {RUNG5_S:.0f} s, one L40S", 13, INK2),
            (f"surrogate water: about {sur_s:.0f} s", 13, BLUE), ("estimate, one L40S", 13, INK2)]
    # frame: the assembled deck's light box; height from the lines (1.2 x size per line, plus space before)
    text_h = sum(1.2 * r[1] / 72 + (r[3] / 72 if len(r) > 3 else 0) for r in rows) + 0.04
    bx0, bx1, by0 = 10.2, 13.12, fy + 0.05
    no_effects(rect(s, bx0, by0, bx1, by0 + text_h + 0.24, BOX_BG, None, BOX_LINE, line_w=0.8,
                    shape=MSO_SHAPE.ROUNDED_RECTANGLE)).adjustments[0] = 0.05
    lines_box(s, bx0 + 0.07, by0 + 0.12, bx1 - bx0 - 0.14, rows)
    take_home(s, take)
    frag = [
        "Surrogate slice: Gaussian random field with the power spectrum and neighbor-slice correlation (−0.17) "
        "measured on atomic water, plus its mean potential (11.5 V·Å per 2.5 Å slice); nothing is learned; one "
        "draw per slice, so the water is not the same at every tilt",
        f"Test: pure water, {L / 10:g} nm field, 25 to {tmax:g} nm, two random draws each; surrogate error at most "
        f"{100 * worst:.1f}% of the shot noise of one tilt; two atomic draws differ by up to "
        f"{100 * max(E[x][b]['seed_to_seed'] for x in E for b in E[x]):.1f}%",
        f"Continuum water, 3 Å, 200 nm: {100 * cont3:.0f}% here, {100 * ce3:.0f}% on the benchmark; the benchmark "
        f"lamella is {100 * WATER_FRAC:.0f}% water and the mean inner potential fix scales noise by {F2_3A:.2f}, "
        f"so {100 * cont3 * WATER_FRAC * F2_3A:.0f}%",
        f"Slices drawn without the neighbor correlation: 7 Å error up to {100 * worst_ind:.0f}% of the shot noise "
        "of one tilt",
        f"Times (forward HPC times): one L40S GPU, 32 CPU threads; making water {WATER_MAKE_S:.0f} s per 200 nm "
        f"(time_water measured {(WATER_ATOMS_PER_SLICE / 3) / TIMING['make_molecules_per_s'] * HPC_SLICES:.0f} s), "
        "absorptive "
        f"multislice {RUNG5_S:.0f} s; surrogate {sur_s:.0f} s is an estimate (water potential "
        f"{w_pot * 1e3:.1f} → {T['surrogate'] * 1e3:.1f} ms per slice, no water atoms to bin, {bin_w:.1f} s), shell "
        "water not counted; test water has no mean inner potential fix (noise powers 0.85 to 0.92 lower with it)",
    ]
    notes(s, "\n".join("• " + f for f in frag))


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
    # v06 review: nothing is learned; one run keeps the template's title formatting
    runs = s2.shapes.title.text_frame.paragraphs[0].runs
    assert len(runs) == 1
    runs[0].text = "Surrogates: Bulk Water as a Random Field"
    slide_water(s1)
    slide_surrogate(s2)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
