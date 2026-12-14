"""Build the tilt geometry slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 25 and 26 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only) and fills them:
  1. "Sample: Tilt Geometry and Minimum Volume" (main line): to-scale side view at 60 deg in native shapes,
     the size equations, the minimum volume and its cost (numbers.json from tilt_numbers.py).
  2. "Sample: Path Length and Defocus Gradient" (backup, replaces the beam session's "Sample: Scan and Tilt
     Geometry"): fig_zero_loss.png and fig_defocus.png from fig_backup.py.
Never edits the source deck. Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_tilt_geometry_vNN.pptx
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
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = Path(__file__).resolve().parent
TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "tilt_geometry"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_tilt_geometry_{VERSION}.pptx"
KEEP = [25, 26]

BLACK = RGBColor(0, 0, 0)
INK2 = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0x25, 0x7D, 0xE0)
BEAM = RGBColor(0xDC, 0xEB, 0xFB)
BEAM_LINE = RGBColor(0x8F, 0xBD, 0xF2)
SLAB = RGBColor(0xEE, 0xF1, 0xF4)
SLAB_LINE = RGBColor(0x9A, 0xA5, 0xB1)
CUT = RGBColor(0xB4, 0xBE, 0xC9)
DARK = RGBColor(0x3A, 0x3A, 0x3A)
RULE = RGBColor(0xB0, 0xB0, 0xB0)
TEXT_Y = 5.42


# ---------------------------------------------------------------- helpers (as in talk/beam_detection)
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


def polygon(slide, pts, rgb, line=None, line_w=1.0):
    ff = slide.shapes.build_freeform(emu(pts[0][0]), emu(pts[0][1]), scale=1.0)
    ff.add_line_segments([(emu(x), emu(y)) for x, y in pts[1:]], close=True)
    return fill(ff.convert_to_shape(), rgb, None, line, line_w=line_w)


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
    tf.auto_size = MSO_AUTO_SIZE.NONE
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tb


def add_runs(p, runs, size, color=BLACK):
    """runs: str, or list of (text, style); style letters: i italic, b bold, s subscript, u superscript,
    m Cambria Math (equations)."""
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
        if "u" in st:
            r._r.get_or_add_rPr().set("baseline", "30000")


def exact(p, size, mult=1.2):
    """Exact line spacing in points. PowerPoint sizes a line from the font's Windows metrics, and Cambria Math's
    are 5.6 em tall, so a percentage spacing pushes any line with a Cambria Math run far down its box."""
    pPr = p._p.get_or_add_pPr()
    for old in pPr.findall(qn("a:lnSpc")):
        pPr.remove(old)
    ln = etree.Element(qn("a:lnSpc"))
    etree.SubElement(ln, qn("a:spcPts")).set("val", str(int(round(size * mult * 100))))
    pPr.insert(0, ln)


def label(slide, x, y, w, h, runs, size=16, color=BLACK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE):
    tb = textbox(slide, x, y, w, h, align, anchor)
    p = tb.text_frame.paragraphs[0]
    add_runs(p, runs, size, color)
    exact(p, size)
    return tb


def sentences(slide, items, size=20, x=0.35, y=1.12, w=12.6, h=None):
    """Plain sentences at the top of a slide, one paragraph each, no bullets."""
    tb = textbox(slide, x, y, w, h or 0.42 * len(items))
    for i, runs in enumerate(items):
        p = tb.text_frame.paragraphs[0] if i == 0 else tb.text_frame.add_paragraph()
        add_runs(p, runs, size)
        exact(p, size, 1.3)
    return tb


def mx(s):
    """Equation runs from a small markup: *x* italic (Cambria Math), the rest upright Cambria Math."""
    out, ital = [], False
    for k, part in enumerate(s.split("*")):
        if part:
            out.append((part, "mi" if ital else "m"))
        ital = not ital
    return out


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


def picture(slide, name, x, y, w=None, h=None):
    if h is not None:
        return slide.shapes.add_picture(str(FIGS / name), emu(x), emu(y), height=emu(h))
    return slide.shapes.add_picture(str(FIGS / name), emu(x), emu(y), width=emu(w))


def arc(slide, x0, y0, r, a0, a1, rgb, w=1.0, n=24):
    """Open arc about (x0, y0), angles in degrees from the +x axis, screen y down."""
    pts = [(x0 + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
            y0 - r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]
    ff = slide.shapes.build_freeform(emu(pts[0][0]), emu(pts[0][1]), scale=1.0)
    ff.add_line_segments([(emu(x), emu(y)) for x, y in pts[1:]], close=False)
    sh = ff.convert_to_shape()
    sh.fill.background()
    sh.line.color.rgb = rgb
    sh.line.width = Pt(w)
    sh.shadow.inherit = False
    return sh


def notes(slide, items):
    """One paragraph per fragment, no empty lines; L_in gets a real subscript."""
    tf = slide.notes_slide.notes_text_frame
    tf.text = ""
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        parts = ("- " + item).split("L_in")
        for k, part in enumerate(parts):
            if part:
                p.add_run().text = part
            if k < len(parts) - 1:
                p.add_run().text = "L"
                r = p.add_run()
                r.text = "in"
                r._r.get_or_add_rPr().set("baseline", "-25000")


def sci(v, digits=2):
    """(mantissa, exponent) runs: 3.5 × 10^10."""
    e = int(math.floor(math.log10(v)))
    return [(f"{v / 10 ** e:.{digits - 1}f} × 10", ""), (str(e), "u")]


def um(nm, nd=2):
    return f"{nm / 1000:.{nd}f}"


def hours(h):
    return f"{h:.1f} h" if h < 20 else f"{h:.0f} h"


# ---------------------------------------------------------------- slide 1: minimum volume and cost
def sketch(s, r, theta=60.0, scale=1.42, cx=3.25, yt=2.72):
    """To-scale side view: beam vertical, lamella of thickness t tilted by theta (right end lower), the column of
    beam paths that reach the field (W + 2R wide), and the part of the lamella inside it."""
    th = math.radians(theta)
    B, X, t = r["B_nm"] / 1000 * scale, r["X_nm"] / 1000 * scale, r["t_nm"] / 1000 * scale
    D = B * math.tan(th) + t / math.cos(th)
    cy = yt + D / 2
    u = (math.cos(th), math.sin(th))            # along the lamella, screen y down
    n = (math.sin(th), -math.cos(th))           # lamella normal, toward the upper right
    a, b = X / 2, t / 2

    def P(s_, d_):                              # point at s_ along the lamella and d_ along its normal
        return (cx + s_ * u[0] + d_ * n[0], cy + s_ * u[1] + d_ * n[1])

    xl, xr, yb = cx - B / 2, cx + B / 2, yt + D
    # beam column and arrows (kept right of the top end of the X dimension line)
    rect(s, xl, yt, xr, yb, BEAM, None, BEAM_LINE, line_w=1.0)
    for xa in (cx - 0.15, cx + 0.15, cx + 0.45):
        line(s, xa, yt - 0.5, xa, yt - 0.06, BLUE, 2.0, tail="triangle")
    label(s, cx + 0.6, yt - 0.52, 1.9, 0.36, "300 kV beam", 16, INK2)
    # lamella, and the part inside the column (the atoms simulated at this tilt)
    corners = [P(-a, b), P(a, b), P(a, -b), P(-a, -b)]
    polygon(s, corners, SLAB, SLAB_LINE, 1.25)

    def clip(poly, x0, keep_right):
        out = []
        for i in range(len(poly)):
            p, q = poly[i], poly[(i + 1) % len(poly)]
            pin = (p[0] >= x0) if keep_right else (p[0] <= x0)
            qin = (q[0] >= x0) if keep_right else (q[0] <= x0)
            if pin:
                out.append(p)
            if pin != qin:
                f = (x0 - p[0]) / (q[0] - p[0])
                out.append((x0, p[1] + f * (q[1] - p[1])))
        return out
    polygon(s, clip(clip(corners, xl, True), xr, False), CUT, SLAB_LINE, 1.25)
    # tilt axis, labelled on the left with a leader
    rect(s, cx - 0.05, cy - 0.05, cx + 0.05, cy + 0.05, DARK, shape=MSO_SHAPE.OVAL)
    label(s, xl - 1.35, cy - 0.17, 1.15, 0.34, "tilt axis", 15, INK2, PP_ALIGN.RIGHT)
    line(s, xl - 0.18, cy, cx - 0.09, cy, INK2, 0.75)
    # W + 2R under the column
    yw = yb + 0.13
    for xe in (xl, xr):
        line(s, xe, yb + 0.03, xe, yw + 0.08, SLAB_LINE, 0.75)
    line(s, xl, yw, xr, yw, DARK, 1.25, head="triangle", tail="triangle")
    label(s, cx - 1.3, yw + 0.04, 2.6, 0.36, [("W", "mi"), (" + 2", "m"), ("R", "mi"),
                                             (f" = {um(r['B_nm'])} µm", "")], 17, BLACK, PP_ALIGN.CENTER)
    # D, the depth of the column along the beam, on the left
    xd = 0.42
    for (px, py) in ((xl, yt), (xl, yb)):
        line(s, px - 0.03, py, xd - 0.08, py, SLAB_LINE, 0.75, dash=True)
    line(s, xd, yt, xd, yb, DARK, 1.25, head="triangle", tail="triangle")
    label(s, xd + 0.08, cy + 0.42, 1.6, 0.36, [("D", "mi"), (f" = {um(r['D60_nm'])} µm", "")], 17)
    # X along the lamella, on its upper right side; label right of the column
    off = b + 0.22
    p0, p1 = P(-a, off), P(a, off)
    for sgn, p in ((-1, p0), (1, p1)):
        q = P(sgn * a, b + 0.04)
        line(s, q[0], q[1], p[0] + 0.06 * n[0], p[1] + 0.06 * n[1], SLAB_LINE, 0.75)
    line(s, p0[0], p0[1], p1[0], p1[1], DARK, 1.25, head="triangle", tail="triangle")
    ym = cy + 0.55
    xm = p0[0] + (ym - p0[1]) / math.tan(th)
    label(s, xm + 0.1, ym - 0.18, 1.55, 0.36, [("X", "mi"), (f" = {um(r['X_nm'])} µm", "")], 17)
    # path through the lamella, upper left of the tilt axis; label left of the column
    xp = cx - 0.3
    ymid = cy + (xp - cx) * math.tan(th)
    h = b / math.cos(th)
    line(s, xp, ymid - h, xp, ymid + h, DARK, 1.75, head="triangle", tail="triangle")
    label(s, xd + 0.05, ymid - 0.17, xl - xd - 0.25, 0.34,
          [("t", "mi"), (" / cos ", "m"), ("θ", "mi"), (f" = {r['path60_nm']:.0f} nm", "")], 16, BLACK,
          PP_ALIGN.RIGHT)
    line(s, xl - 0.18, ymid, xp - 0.06, ymid, INK2, 0.75)
    # tilt angle at the lower right end of the lamella, inside the empty corner of the column
    E = P(a, 0)
    line(s, E[0], E[1], E[0] - 0.75, E[1], DARK, 0.75, dash=True)
    arc(s, E[0], E[1], 0.45, 180, 180 - theta, DARK, 1.0)
    label(s, E[0] - 0.47 - 1.0, E[1] - 0.47, 1.0, 0.34, [("θ", "mi"), (" = 60°", "")], 17, BLACK, PP_ALIGN.RIGHT)
    label(s, 0.3, yw + 0.44, 5.0, 0.32, f"Drawn to scale: {r['t_nm']:.0f} nm lamella, 800 nm field", 14, INK2)


def equations(s, n, x0=5.6, y0=2.2, dy=0.36):
    r = n["lamellae"]["200"]
    rows = [
        (mx("*X* = (*W* + 2*R*) / cos *θ* + *t* tan *θ*"), "lamella across the tilt axis"),
        (mx("*Y* = *W* + 2*R*"), "lamella along the tilt axis"),
        (mx("*D* = (*W* + 2*R*) tan *θ* + *t* / cos *θ*"), "box depth along the beam"),
        (mx("*R* = *λ* Δ*f q*"), f"CTF margin, {r['R_nm']:.0f} nm at 3 Å"),
    ]
    for i, (eq, desc) in enumerate(rows):
        label(s, x0, y0 + i * dy, 3.9, 0.36, eq, 19)
        label(s, x0 + 3.95, y0 + i * dy, 3.45, 0.36, desc, 16, INK2)
    label(s, x0, y0 + 4 * dy, 7.4, 0.34,
          [("W", "mi"), (" field, ", ""), ("t", "mi"), (" thickness, ", ""), ("θ", "mi"), (" tilt, ", ""),
           ("λ", "mi"), (" wavelength, Δ", ""), ("f", "mi"), (" defocus, ", ""), ("q", "mi"),
           (" spatial frequency", "")], 15, INK2)


def table(s, n, x0=5.55, y0=4.62, rh=0.28):
    L2, L4 = n["lamellae"]["200"], n["lamellae"]["400"]
    bench = n["benchmark_200nm"]
    cw = [4.2, 1.7, 1.7]
    xs = [x0, x0 + cw[0], x0 + cw[0] + cw[1]]
    bn = lambda v: f"{v / 1e9:.0f} billion"
    # every time on the slide: forward model, potential, slices, GPU (pixels are in each row)
    cap = textbox(s, x0, y0 - 0.56, 7.65, 0.52)
    for i, txt in enumerate(["Absorptive multislice, lookup-table projected potentials, 2.5 Å slices",
                             f"L40S GPU hours, atoms already made; {L2['pix']['0.244']['engine_GB']:.0f} GB needs "
                             f"{math.ceil(L2['pix']['0.244']['engine_GB'] / 46):.0f} L40S (46 GB) or tiles"]):
        para = cap.text_frame.paragraphs[0] if i == 0 else cap.text_frame.add_paragraph()
        add_runs(para, txt, 14)
        exact(para, 14)
    rows = [
        (["800 nm field, ±60°, 41 tilts", "200 nm", "400 nm"], "b"),
        ([[("Lamella, ", ""), ("X", "mi"), (" × ", ""), ("Y", "mi")],
          f"{um(L2['X_nm'])} × {um(L2['Y_nm'])} µm", f"{um(L4['X_nm'])} × {um(L4['Y_nm'])} µm"], ""),
        (["Atoms", bn(L2["atoms_sample"]), bn(L4["atoms_sample"])], ""),
        ([f"0.244 Å pixels, {L2['pix']['0.244']['engine_GB']:.0f} GB, all bands",
          hours(L2["pix"]["0.244"]["series_h"]), hours(L4["pix"]["0.244"]["series_h"])], ""),
        ([f"0.98 Å pixels, {L2['pix']['0.98']['engine_GB']:.0f} GB, 20 and 7 Å bands",
          hours(L2["pix"]["0.98"]["series_h"]), hours(L4["pix"]["0.98"]["series_h"])], ""),
    ]
    for i, (cells, st) in enumerate(rows):
        y = y0 + i * rh
        for j, c in enumerate(cells):
            runs = c if isinstance(c, list) else [(c, st)]
            label(s, xs[j], y, cw[j], rh, runs, 16, BLACK, PP_ALIGN.LEFT if j == 0 else PP_ALIGN.RIGHT)
        if i == 0:
            line(s, x0, y + rh + 0.01, x0 + sum(cw), y + rh + 0.01, RULE, 1.0)
    y = y0 + len(rows) * rh + 0.03
    line(s, x0, y, x0 + sum(cw), y, RULE, 1.0)
    label(s, xs[0], y + 0.02, cw[0], rh, "Benchmark: 0.1 × 0.1 µm, 200 nm", 16)
    label(s, xs[1], y + 0.02, cw[1] + cw[2], rh,
          f"{round(bench['atoms'], -7) / 1e6:.0f} M atoms, {bench['time_s']:.0f} s at 0.244 Å", 16, BLACK, PP_ALIGN.RIGHT)


def slide_main(s, n):
    s.shapes.title.text = "Sample: Tilt Geometry and Minimum Volume"
    L2 = n["lamellae"]["200"]
    side = (L2["X_nm"] - L2["Y_nm"]) / 2
    sentences(s, [
        [(f"For an 800 nm field and a {L2['t_nm']:.0f} nm lamella at 60° tilt, the projected sample thickness is 2", ""),
         ("t", "i"), (f" = {L2['path60_nm']:.0f} nm", "")],
        f"The lamella must be {um(side)} µm wider on each side: {um(L2['X_nm'])} µm across the tilt axis, "
        f"{um(L2['Y_nm'])} µm along it",
        f"Rotated atoms need a box {um(L2['D60_nm'])} µm deep along the beam, "
        f"{L2['slices_ratio_rotate_vs_lamella_slices']:.1f} times the slices of 41 untilted images",
    ], size=18, h=1.02)
    sketch(s, L2)
    equations(s, n)
    table(s, n)
    bullets(s, [f"800 nm field at ±60°: {hours(L2['pix']['0.98']['series_h'])} of absorptive multislice on one L40S, "
                "0.98 Å pixels, 20 and 7 Å bands"], y=6.45, w=12.85)
    cm = n["cost_model"]
    th = math.radians(60)
    proj = L2["B_nm"] * (1 / math.cos(th) - 1) / 2
    sq = {t: ((1200 - n['lamellae'][t]['walk60_nm']) * 0.5 - 2 * n['lamellae'][t]['R_nm']) for t in ("200", "400")}
    mac = n["mac_rung5_200nm_s"]
    wc = n["water_only_slice_cost"]
    notes(s, [
        f"800 nm field, ±60° in 3° steps, 3 µm underfocus at mid-plane; R = λΔf q = "
        f"{n['R_3um_nm']['20A']:.0f}, {n['R_3um_nm']['7A']:.0f}, {n['R_3um_nm']['3A']:.0f} nm at 3 µm (20, 7, 3 Å), "
        f"{L2['R_nm']:.0f} nm at the far edge ({L2['dfmax_um']:.1f} µm)",
        f"{um(side)} µm per side = {um(proj)} from (W + 2R)(1/cos θ − 1)/2 + {um(L2['walk60_nm'] / 2)} from t tan θ / 2; "
        f"a square 1.2 µm lamella holds a {sq['200']:.0f} nm field at ±60° (200 nm thick)",
        f"Times scaled from the bonding-corrected benchmark pass on the L40S: {cm['per_slice_s_4096'] * 1e3:.0f} ms per "
        f"4096² slice (potential {cm['potential_s'] * 1e3:.0f}, transmission {cm['transmission_s'] * 1e3:.0f}, "
        f"propagation {cm['propagation_s'] * 1e3:.0f}), ∝ pixels × slices, plus {cm['deposit_s_per_atom'] * 1e9:.0f} ns "
        f"per atom; atoms already made; memory scaled from the 5.7 GB peak at 4096² (one 0.244 Å wave alone is "
        f"{L2['pix']['0.244']['wave_GB']:.1f} GB)",
        f"Same model alone on the M3 Max: {mac:.0f} s per 200 nm image ({mac / n['benchmark_200nm']['time_s']:.1f}× "
        f"the L40S); the slice-convergence slide's {wc['s_200nm']:.0f} s is water alone (2 elements), no zero-loss "
        f"absorption",
        f"Making the atoms: {L2['water_cpu_h']:.0f} h CPU (200 nm); 0.98 Å pixels pass to 800 nm at 20 and 7 Å, "
        f"not 3 Å (band limit 2.9 Å; coarse-pixel slide)",
    ])


# ---------------------------------------------------------------- slide 2 (backup): path length and defocus
def slide_backup(s, n):
    s.shapes.title.text = "Sample: Path Length and Defocus Gradient"
    L2, L4 = n["lamellae"]["200"], n["lamellae"]["400"]
    g = n["gradient_200nm_800nm_field"]
    lo, hi = n["defocus_range_60_um"]
    pa = g["pass_angle_deg"]
    Li = n["L_ice_14mrad_20eV"]
    sentences(s, [[
        ("Attenuation length ", ""), ("L", "i"),
        (f" of the zero-loss image: {n['L_A'] / 10:.0f} nm in the benchmark cell (10 mrad aperture, 15 eV slit); "
         f"ice in this model at 14 mrad and 20 eV gives {Li['nm']:.0f} nm, "
         f"{100 * (round(Li['nm']) / Li['measured_nm'] - 1):.0f}% above the measured {Li['measured_nm']:.0f} nm "
         "(Rice et al. 2018)", "")]], size=17, x=0.45, y=1.1, w=12.5, h=0.66)
    sentences(s, ["At 60° the zero-loss fraction halves for 200 nm, so the shot noise power of one tilt doubles"],
              size=16, x=0.45, y=1.85, w=6.2, h=0.62)
    sentences(s, [f"Defocus spans {lo:.1f} to {hi:.1f} µm across the field at 60°; one CTF per tilt stays under 10% "
                  f"of the shot noise of one tilt only below {pa['20A']:.0f}° (20 Å shape) and {pa['7A']:.0f}° "
                  "(7 Å helices, sheets)"],
              size=16, x=7.0, y=1.85, w=6.0, h=0.88)
    picture(s, "fig_zero_loss.png", 0.75, 2.78, h=3.2)
    picture(s, "fig_defocus.png", 7.25, 2.78, h=3.2)
    bullets(s, ["Rotate the atoms: a tilted beam in the small-angle propagator has 8 times too little defocus at 60°"],
            y=6.1)
    lp = n["longer_path_60"]["200"]
    st = g["strip60_nm"]
    notes(s, [
        f"L fit to the benchmark images (10 mrad, L_in 395 nm for a 15 eV slit); {Li['nm']:.0f} nm is "
        f"{Li['range_nm'][0]:.0f} to {Li['range_nm'][1]:.0f} nm with Rice's L_in = 435 ± 30 nm (golden tests, "
        f"aperture_loss.py); shot noise power × {L2['shot_noise_power_60_over_0']:.1f} (200 nm), "
        f"× {L4['shot_noise_power_60_over_0']:.1f} (400 nm) at 60°",
        f"Longer path left out at 60°, 200 nm: {lp['20A']:.2f}, {lp['7A']:.2f}, {lp['3A']:.2f} of the shot noise "
        f"(20, 7, 3 Å)",
        f"Defocus curve: defocus errors of the exit waves, averaged over the field; one CTF per strip passes at 60° "
        f"for strips of {st['20A']:.0f}, {st['7A']:.0f}, {st['3A']:.0f} nm; rotated atoms include the gradient",
        "Small-angle propagator: defocus Δz cos²θ across the axis, Δz along it, against Δz / cos θ; 0.4% off at 3°",
        "Exact propagator with oblique slices would keep t/Δz slices: untested",
    ])


# ---------------------------------------------------------------- build
def main():
    n = json.loads((HERE / "numbers.json").read_text())
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in KEEP:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    sl = list(prs.slides)
    slide_main(sl[0], n)
    slide_backup(sl[1], n)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
