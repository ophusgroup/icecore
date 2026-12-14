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
TAKE_Y = 6.35                            # the one take-home line at the bottom

# Per 2.5 A slice of the 1000 x 1000 A benchmark footprint (cell1000, 800 nm lamella, 3200 slices):
# atoms from runs/cell1000m_rowc and cell1000s_rowb summary.json (identical atom counts in both runs).
ATOMS_ALL, ATOMS_SOLUTE, SLICES = 790_072_178, 204_183_254, 3200
WATER_ATOMS_PER_SLICE = (ATOMS_ALL - ATOMS_SOLUTE) / SLICES          # 183k
# Clean per-slice timings (time_water.py on one unshared GPU); none are shown until this file exists.
# Continuum water against atomic water on the benchmark rows (continuum_error.py, then fig_continuum.py writes this).
CE = json.loads((DATA / "talk" / "water" / "continuum_summary.json").read_text())
TIMING_FILE = DATA / "talk" / "water" / "time_water.json"
TIMING = json.loads(TIMING_FILE.read_text()) if TIMING_FILE.exists() else None
# Explicit H against united atom, whole multislice (rung 4) through 100 nm of cell1000, 4096^2, Mac M3 Max GPU,
# clean (forward h_cost; united atom there covers water and proteins, so a water-only saving is no larger).
HCOST = json.loads((DATA / "forward" / "runs" / "h_cost" / "h_cost_t1000.json").read_text())
HC = {r["mode"]: sum(v for k, v in r["per_slice_s"].items() if k != "streaming") for r in HCOST["rows"]}
UA_SAVING = 1 - HC["united atom"] / HC["explicit"]                    # 0.012
# The same choice on one L40S (estimate): potential build per slice from the forward hydrogen study with the MIP fix
# (runs/hydrogen_study_mip, 100 nm = 400 slices, water and proteins built separately) plus the multislice step from
# time_water.json. United atom speeds up the water potential 2.4x; the protein potential hardly changes.
HS = json.loads((DATA / "forward" / "runs" / "hydrogen_study_mip" / "summary.json").read_text())
HS_SLICES = 1000 / 2.5
L40S = {m: (HS["water_1000"]["potential_s"][m] + HS["macromolecules_1000"]["potential_s"][m]) / HS_SLICES
        for m in ("ex", "ua")}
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
def top_text(slide, lines, size=16, y=1.0, x=0.35, w=12.6):
    """Plain sentences under the title, one paragraph each (v04 review: text at the top, take-home at the bottom)."""
    return lines_box(slide, x, y, w, [(l, size, BLACK) for l in lines])


def slide_water(s):
    w_k = WATER_ATOMS_PER_SLICE / 1000
    t_step = TIMING["per_slice_s"]["step"] if TIMING else 0.0
    # explicit H against united atom, GPU time per slice (potential + multislice step), as on slide 11 (v06)
    h_l40s = (L40S["ex"] + t_step) / (L40S["ua"] + t_step) - 1            # about 0.17
    h_mac = HC["explicit"] / HC["united atom"] - 1                         # about 0.012
    cost_u = [f"explicit H: {100 * h_l40s:.0f}% more GPU time", f"on the L40S (estimate), {100 * h_mac:.0f}% on the Mac"]
    ua_err = json.loads((DATA / "talk" / "water" / "ua_water_check.json").read_text())
    ua_max = max(v[f"err_over_shot_{b}"] for v in ua_err.values() for b in ("20A", "7A", "3A"))
    # making explicit water for one benchmark slice: water molecules per slice / clean making rate (estimate)
    make_s = (WATER_ATOMS_PER_SLICE / 3) / TIMING["make_molecules_per_s"] if TIMING else None
    cost_e = f"{make_s:.1f} s per slice to make ({TIMING['cpu_threads']} CPU threads)" if make_s else ""
    bias200 = PHONON["rows"][200]["bias_over_shot"]
    n_lo, n_hi = min(PHONON["break_even"].values()), max(PHONON["break_even"].values())
    c_lo, c_hi = (n * PHONON["config_s"] / PHONON["static_s"] for n in (n_lo, n_hi))
    b_dw = {k: 8 * math.pi ** 2 * u ** 2 for k, u in (("heavy", PHONON["u"]), ("H", PHONON["u_h"]))}   # 1.1, 2.0 A^2
    n_bias = round(0.1 / max(bias200.values()), -1)                         # 10%/N passes up to N about 70
    top_text(s, [
        "Errors against explicit atomic water, as a fraction of the shot noise of one tilt (3 e/Å²)",
        "Water arrangement: different around each particle, so random errors average out; it also moves under the beam",
        f"Thermal vibration, {PHONON['u']:g} Å rms at 100 K: frozen phonons beat static atoms at 3 Å past "
        f"{n_lo:.0f} configurations, {c_lo:.0f}× the L40S time",
    ])
    tiles = [("tile_continuum.png", "Continuum", ["no water atoms", "uniform potential", "needs only a solvent mask"]),
             ("tile_united.png", "United atom (water)", ["one scatterer per H₂O", "proteins keep all atoms"] + cost_u),
             ("tile_explicit.png", "Explicit", ["every O and H", f"{w_k:.0f}k atoms per slice", cost_e])]
    x0, size, y0, step = 0.35, 1.06, 1.84, 1.24
    for i, (f, name, ls) in enumerate(tiles):
        y = y0 + i * step
        s.shapes.add_picture(str(FIGS / f), emu(x0), emu(y), width=emu(size), height=emu(size))
        lines_box(s, x0 + size + 0.1, y - 0.02, 3.6, [(name, 17, BLACK)] + [(l, 14, INK2) for l in ls if l])
    label(s, x0 - 0.05, y0 + 3 * step - 0.06, 4.2, 0.3, "Projected potential at 3 Å, enolase in water", 13, INK2)
    fy, fh = 1.86, 3.7
    pic = picture(s, "fig_continuum.png", h=fh, y=fy)
    label(s, pic.left / 914400, fy + fh + 0.02, 8.0, 0.3,
          "Water: seeded random network at 0.94 g/cm³, not MD, no hydration shells; 3 µm underfocus", 13, INK2)
    bullets(s, [f"Use atomic water: continuum water misses up to {100 * CE['solvent_max']:.0f}% of the shot noise "
                "of one tilt",
                f"Static atoms: {100 * max(bias200.values()):.2f}% of the shot noise of one tilt; Debye-Waller "
                f"B ≈ {b_dw['heavy']:.0f} Å² should fix averages past {n_bias:.0f}"], y=TAKE_Y - 0.43)
    rng = {b: f"{100 * min(v):.0f}–{100 * max(v):.0f}%" for b, v in CE["solvent_over_shot"].items()}
    h_at = {t: (min(CE["H"][t].values()), max(CE["H"][t].values())) for t in ("1000", "8000")}
    frag = [
        f"Rows: atomic proteins in continuum water ({CE['rowb']}) vs in atomic water ({CE['rowc']}, 2 water seeds); "
        "300 kV, absorptive multislice, 3 µm underfocus at mid-plane; MIP corrected (bonding factor on water and "
        "proteins, ice 4.22 V); water frozen, beam-induced motion (about 1.8 Å rms over one tilt) not simulated",
        f"Random: water-arrangement noise = PSD of (seed 1 − seed 2)/√2; 20 Å {rng['20A']}, 7 Å {rng['7A']}, "
        f"3 Å {rng['3A']} of the shot noise of one tilt, 25 to 800 nm",
        "Systematic: (1 − H)² P_b, H = protein contrast in atomic / continuum water, flat in q "
        f"({h_at['1000'][0]:.2f}–{h_at['1000'][1]:.2f} at 100 nm, {h_at['8000'][0]:.2f}–{h_at['8000'][1]:.2f} at "
        f"800 nm); 10%/N passes to N ≈ {sig2(CE['n_pass_7A']['1000'])} (7 Å) at 100 nm, "
        f"{sig2(CE['n_pass_7A']['8000'])} at 800 nm",
        "United atom: water only, v_O + 2 v_H sinc(2πq r_OH) at the O; error at most "
        f"{100 * ua_max:.1f}% of the shot noise of one tilt (hydrogen_study_mip, 25 and 100 nm); explicit H vs united "
        f"atom, GPU time per slice: Mac M3 Max whole multislice {HC['explicit'] * 1e3:.1f} vs "
        f"{HC['united atom'] * 1e3:.1f} ms (h_cost, {100 * h_mac:.1f}% more); L40S potential "
        f"{L40S['ex'] * 1e3:.1f} vs {L40S['ua'] * 1e3:.1f} ms (hydrogen_study_mip) + step {t_step * 1e3:.1f} ms "
        f"(time_water), {100 * h_l40s:.0f}% more, estimate"
        + (f"; making explicit water {TIMING['make_molecules_per_s'] / 1e6:.2f} M molecules/s on "
           f"{TIMING['cpu_threads']} CPU threads (time_water.py, mallard), so {make_s:.2f} s per slice, estimate"
           if make_s else ""),
        "Vibration: benchmark atoms static (water displaced once by 0.05 Å per axis); thermal "
        f"{PHONON['u']:g} Å heavy, {PHONON['u_h']:g} Å H per axis at 100 K (Herrero & Ramírez 2011); forward test "
        f"(Einstein model, {PHONON['configs']} configurations, row c, one L40S): static vs thermal average "
        + "/".join(f"{100 * v:.2g}" for v in PHONON["rows"][100]["bias_over_shot"].values()) + "% (100 nm), "
        + "/".join(f"{100 * v:.2g}" for v in bias200.values()) + "% (200 nm) at 20/7/3 Å, the Debye-Waller "
        f"damping; one configuration vs thermal average {100 * PHONON['rows'][200]['var_over_shot']['3A']:.1f}% at "
        f"3 Å, 200 nm; 10%/N passes to N ≈ {sig2(0.1 / max(bias200.values()))}; a Debye-Waller factor on the static "
        f"potential, B = 8π²u² = {b_dw['heavy']:.1f} Å² heavy, {b_dw['H']:.1f} Å² H, should remove the bias at no cost "
        f"(not run); transmission "
        f"−{-PHONON['rows'][200]['transmission_change_pct']:.2f}% at 200 nm; static {PHONON['static_s']:.0f} s, each "
        f"configuration {PHONON['config_s']:.0f} s",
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
        "Surrogate water: no atoms; each slice is random noise with the spectrum of atomic water, drawn from a seed",
        "Atomic water only in a shell around each protein; the rest of the lamella is surrogate water",
        "Not yet tested: the shell border, beam motion, charging, tilt consistency (new draws per tilt are not one 3D water)",
    ])
    # side view, beam vertical (down the slide), moved down under the top text
    dy = 0.7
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
    L, t_fig = S["L"], int(S["thickness_for_figure"])
    E = S["errors"]
    worst = max(E[x][b]["correlated"] for x in E for b in E[x])
    worst_ind = max(E[x]["7A"]["independent"] for x in E)
    tmax = max(int(x) for x in E) / 10
    T = TIMING["per_slice_s"] if TIMING else None
    cont3 = E[str(t_fig)]["3A"]["uniform"]
    ce3 = CE["solvent_over_shot"]["3A"][CE["thicknesses_A"].index(t_fig)]
    fy, fh = 1.95, 3.65
    err = picture(s, "fig_surrogate.png", h=fh, y=fy, right=10.2)
    label(s, err.left / 914400, fy + fh + 0.03, 6.0, 0.3,
          f"{L} Å box, two seeds each; the benchmark lamella is {100 * WATER_FRAC:.0f}% water", 13, INK2)
    # compute time per slice and for a whole lamella, native text
    cx = 10.35
    if T:
        make, gpu = TIMING["make_s_per_slice"], TIMING["device"]
        atomic, draw, step = make + T["explicit"], T["surrogate"], T["step"]
        v = dict(atomic=ms(atomic), make=ms(make), pot=ms(T["explicit"]), draw=ms(draw), step=ms(step),
                 tot_a=f"{SLICES * (atomic + step) / 60:.1f} min", tot_s=f"{SLICES * (draw + step):.0f} s")
        machine = "one L40S" if "L40S" in gpu else f"one {gpu}"
        take = (f"Surrogate water: error under {100 * worst:.0f}% of the shot noise of one tilt, {ms(draw)} per "
                f"slice on one L40S")
    else:                                   # placeholders until time_water.json comes back from mallard
        v = {k: "–" for k in ("atomic", "make", "pot", "draw", "step", "tot_a", "tot_s")}
        machine = "one L40S"
        take = f"Surrogate water: error under {100 * worst:.0f}% of the shot noise of one tilt"
    threads = TIMING["cpu_threads"] if T else 32
    rows = [("Time per slice", 18, BLACK), ("100 × 100 nm field, 4096² pixels", 14, INK2),
            (f"{machine}, {threads} CPU threads", 14, INK2), ("", 6, INK2),
            (f"Atomic water: {v['atomic']}", 16, BLACK), (f"make {v['make']} (CPU)", 14, INK2),
            (f"potential {v['pot']} (GPU)", 14, INK2), ("", 6, INK2), (f"Surrogate water: {v['draw']}", 16, BLUE),
            ("draw a slice (GPU)", 14, INK2), ("", 6, INK2), (f"Multislice step: {v['step']}", 16, BLACK),
            ("", 10, INK2), ("800 nm lamella (estimate)", 16, BLACK), ("water and multislice only", 14, INK2),
            (f"atomic water: {v['tot_a']}", 14, INK2), (f"surrogate water: {v['tot_s']}", 14, INK2)]
    lines_box(s, cx, fy + 0.05, 2.95, rows)
    bullets(s, [take], y=TAKE_Y)
    frag = [
        "Surrogate slice: Gaussian random field with the measured slice spectrum and neighbour correlation "
        "(about −0.17 at 0.05 to 0.2 1/Å), plus the mean potential (11.47 V·Å per 2.5 Å slice); one draw per slice "
        "from a seed; nothing is learned, both are measured on atomic water; a new draw per tilt is not one 3D "
        "water seen at every tilt (not tested)",
        f"Test: pure water, {L} Å box, 25 to {tmax:g} nm, two seeds each; benchmark optics; error = |noise power, "
        "surrogate − atomic| / shot noise power of one tilt (benchmark lamella, same thickness); new seed = floor; "
        f"worst surrogate error over all bands and thicknesses {100 * worst:.1f}%; continuum 3 Å at 200 nm "
        f"{100 * cont3:.0f}% here vs {100 * ce3:.0f}% on the benchmark: water fraction {WATER_FRAC:.3f} (forward "
        f"README) × MIP fix {F2_3A:.2f} gives {100 * cont3 * WATER_FRAC * F2_3A:.0f}%",
        f"Slices drawn independently: 7 Å error up to {100 * worst_ind:.0f}% of the shot noise of one tilt; "
        "transmission within 0.2% "
        "with or without the correlation",
        ("Timing: time_water.py, " + TIMING["machine"] + f", GPU idle before the run "
         f"({TIMING['load_before']['gpu_samples'][0]['util_pct']}%, "
         f"{TIMING['load_before']['compute_processes_on_gpu']} other processes); CPU load "
         f"{TIMING['load_before']['loadavg'][0]:.0f} then {TIMING['load_after']['loadavg'][0]:.0f} on "
         f"{TIMING['load_before']['cpu_count']} cores; making water on {TIMING['cpu_threads']} CPU threads; "
         f"800 nm = {SLICES} slices × per-slice times incl. the multislice step, protein potentials not included")
        if T else "Timing: time_water.py, one L40S (mallard), queued; seconds to come; CPU load and GPU use recorded",
        "This test uses isolated-atom water (MIP 8.7% high) in surrogate and atomic water alike; the MIP fix scales "
        "both noise powers by f(q)² = 0.85 at 20 Å to 0.92 at 3 Å; the surrogate copies the water it is calibrated on",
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
