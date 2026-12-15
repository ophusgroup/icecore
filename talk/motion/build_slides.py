"""Build the motion and charging slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 11 ("Sample: Beam Induced Motion and Charging"), 26 ("Sample: Charging") and 28
("Detection: Dose Fractionation") of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only) and adds
native-shape sketches, figures from fig_*.py, lines of facts under the title, one take-home line at the
bottom with Colin's square bullet, as on the other slides (talk/deck/FEEDBACK.md rule 11) and short speaker notes.
Slides 4 and 5 are new (v07): "Beam Effects: Models Over a Tilt Series" and "Beam Effects: One Model for All
Motion", native tables from beam_ladder.json, on the layout of slide 3. Tables use the default cell insets, since
Quick Look ignores per-cell insets; check_cells.py flags cell lines that would wrap.
Never edits the source deck. Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_motion_vNN.pptx
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches

from pptx_helpers import (BLACK, BLUE, DARK, GREY, INK2, ORANGE, PROTEIN, RED, RULE, SLAB, SLAB_LINE, add_runs,
                          arrow, blob, bullets, label, line, lines, notes, picture, poly, rect, rotate)

HERE = Path(__file__).resolve().parent
TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "motion"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_motion_{VERSION}.pptx"
KEEP = (11, 26, 28)
MAG = json.loads((HERE / "magnitudes.json").read_text())


# ---------------------------------------------------------------- sketch: lamella side view, beam vertical
def lamella_sketch(s, x0=0.55, x1=5.05, y0=1.95, y1=3.85, beam=(2.05, 3.55), charge=True, motion=True):
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    bx0, bx1 = beam
    k = (y1 - y0) / 1.9                      # the protein and arrows below are drawn for y0 = 1.95, y1 = 3.85

    def Y(v):
        return y0 + (v - 1.95) * k
    rect(s, bx0, y0 - 0.5, bx1, y0, BLUE, 0.22)
    label(s, bx1 + 0.1, y0 - 0.45, 1.2, 0.4, "300 kV", 16, INK2)
    rect(s, x0, y0, x1, y1, SLAB, None, SLAB_LINE, line_w=1.25)
    label(s, x1 - 1.2, y0 + 0.1, 1.15, 0.32, "Lamella", 14, INK2, PP_ALIGN.RIGHT)
    line(s, x0 + 0.08, cy, x1 - 0.08, cy, SLAB_LINE, 1.0, dash=True)
    label(s, x1 - 3.62, cy + 0.01, 2.95, 0.3, "Mid-plane, 3 µm underfocus", 13, INK2, PP_ALIGN.RIGHT)
    if motion:
        # moved state: the plate tilted by a (much exaggerated) angle about its centre
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        poly(s, rotate(corners, cx, cy, 3.0), None, None, ORANGE, 1.75, dash=True)
        # shear: faces move in opposite directions, the mid-plane stays
        arrow(s, cx - 0.05, Y(2.37), cx + 0.45, Y(2.37), ORANGE, 2.25)
        arrow(s, cx + 0.05, Y(3.6), cx - 0.45, Y(3.6), ORANGE, 2.25)
        # a protein with damage (short random steps) and water with diffusion (short random steps)
        poly(s, blob(1.45, Y(2.55), 0.34), PROTEIN, None, ORANGE, 1.25)
        label(s, 1.86, Y(2.4), 1.0, 0.32, "Protein", 14, INK2)
        for (ax, ay, dx, dy) in ((1.3, 2.45, 0.16, -0.08), (1.55, 2.62, -0.05, 0.17), (1.62, 2.42, 0.17, 0.05),
                                 (1.3, 2.7, -0.15, 0.06)):
            arrow(s, ax, Y(ay), ax + dx, Y(ay) + dy, DARK, 1.5)
        for (ax, ay, dx, dy) in ((3.75, 3.25, 0.17, 0.05), (4.1, 3.45, -0.07, 0.16), (4.4, 3.2, 0.14, -0.1),
                                 (3.9, 3.62, -0.16, -0.04), (4.55, 3.55, 0.06, 0.16), (1.2, 3.45, 0.15, 0.08),
                                 (1.65, 3.3, -0.12, 0.12), (2.0, 3.6, 0.16, -0.06)):
            arrow(s, ax, Y(ay), ax + dx, Y(ay) + dy, BLUE, 1.5)
    if charge:
        n = 6
        for i in range(n):
            xx = bx0 + (i + 0.5) * (bx1 - bx0) / n
            label(s, xx - 0.15, y0 - 0.02, 0.3, 0.3, [("+", "b")], 18, RED, PP_ALIGN.CENTER)


def legend(s, x, y, rows, size=16, dy=0.36):
    for i, (kind, rgb, runs) in enumerate(rows):
        yy = y + i * dy
        if kind == "dash":
            line(s, x, yy + 0.17, x + 0.32, yy + 0.17, rgb, 1.75, dash=True)
        elif kind == "arrow":
            arrow(s, x + 0.02, yy + 0.27, x + 0.3, yy + 0.07, rgb, 1.5)
        elif kind == "plus":
            label(s, x, yy - 0.04, 0.32, 0.36, [("+", "b")], 18, rgb, PP_ALIGN.CENTER)
        label(s, x + 0.4, yy, 6.0, 0.34, runs, size)


# ---------------------------------------------------------------- slides
TOP_Y, FIG_Y, TAKE_Y = 1.0, 1.85, 6.12      # facts under the title, figures, one bulleted take-home line (FEEDBACK rule 11)


def slide_motion(s):
    lines(s, MAG["main_top"], TOP_Y, size=18)
    lamella_sketch(s, x1=4.92, y0=2.35, y1=4.1)
    kinds = [("dash", ORANGE), ("arrow", DARK), ("arrow", BLUE), ("plus", RED)]
    legend(s, 0.55, 4.25, [(k, c, t) for (k, c), t in zip(kinds, MAG["legend"])])
    label(s, 0.55, 5.74, 6.3, 0.34, MAG["drift_line"], 16)
    if (FIGS / "fig_motion_error.png").exists():          # made from the mallard runs
        picture(s, FIGS / "fig_motion_error.png", y=FIG_Y, h=4.25)
    bullets(s, [MAG["main_take"]], y=TAKE_Y)
    notes(s, MAG["main_notes"])


def slide_charging(s):
    lines(s, MAG["charging_top"], TOP_Y, size=18)
    lamella_sketch(s, x1=4.92, y0=2.35, y1=3.55, motion=False)
    # parabolic phase of a charged patch, drawn under the lamella
    cx, base = 2.735, 3.85
    pts = [(cx + u, base + 0.5 * (u / 1.6) ** 2) for u in [i / 20 * 1.6 for i in range(-20, 21)]]
    poly(s, pts, None, None, RED, 2.25, close=False)
    M = "im"
    label(s, 4.45, base - 0.05, 2.3, 0.45, [("φ", M), ("(", "m"), ("r", M), (") = ", "m"), ("φ", M), ("0", "ms"),
                                           (" − ", "m"), ("c", M), (" ", "m"), ("r", M), ("2", "mu")], 20)
    label(s, 0.55, base + 0.65, 6.3, 0.4, [("φ", M), (": phase,  ", ""), ("r", M), (": distance from the center,  ", ""),
                                           ("c", M), (": set by the charge", "")], 16, INK2)
    label(s, 0.55, base + 1.05, 6.0, 0.4, [("A lens of focal length ", ""), ("f", M), (" = π / (", "m"), ("λc", M),
                                           (")", "m"), (",  ", ""), ("λ", M), (": electron wavelength", "")], 16, INK2)
    label(s, 0.55, base + 1.6, 6.3, 0.4, MAG["charging_cost"], 16)
    picture(s, FIGS / "fig_charging.png", y=FIG_Y, h=4.25)
    bullets(s, [MAG["charging_take"]], y=TAKE_Y)
    notes(s, MAG["charging_notes"])


def frame_loop(s, xs=0.5, y=1.95, step=0.68, bw=2.65, bh=0.46):
    """Schematic of the frame loop with the time of each step (one L40S, fig_cost.py): atoms read once per tilt
    (made once per tilt series), then moved, turned into a potential and passed by multislice once per frame."""
    T = json.loads((HERE / "cost_model.json").read_text())
    fr, atoms = T["per_frame_s"], T["atoms_s"]["read_once_per_tilt_timed"]
    boxes = [(f"Read atoms, once per tilt: {atoms:.0f} s", GREY),
             (f"Move atoms for frame k: {fr['move_atoms_cpu']:.0f} s", BLUE),
             (f"Potential for frame k: {fr['potential']:.0f} s", BLUE),
             (f"Multislice wave k: {fr['transmission'] + fr['multislice']:.0f} s", BLUE)]
    w = bw + 1.0
    xc = xs + w / 2
    gap = step - bh
    for i, (txt, col) in enumerate(boxes):
        yy = y + i * step
        rect(s, xs, yy, xs + w, yy + bh, col, 0.18, col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.25)
        label(s, xs, yy, w, bh, txt, 16, BLACK, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i:
            arrow(s, xc, yy - gap + 0.02, xc, yy - 0.02, DARK, 1.5)
    # loop back from wave k to "move atoms" for the next frame
    yk = y + 3 * step + bh / 2
    ym = y + step + bh / 2
    line(s, xs + w, yk, xs + w + 0.35, yk, DARK, 1.5)
    line(s, xs + w + 0.35, yk, xs + w + 0.35, ym, DARK, 1.5)
    arrow(s, xs + w + 0.35, ym, xs + w + 0.02, ym, DARK, 1.5)
    label(s, xs + w + 0.42, 0.5 * (ym + yk) - 0.2, 1.3, 0.4, "next frame", 16, INK2)
    # after the last frame: the sum
    y2 = y + 4 * step + 0.1
    arrow(s, xc, y2 - gap - 0.08, xc, y2 - 0.02, DARK, 1.5)
    rect(s, xs, y2, xs + w, y2 + bh, GREY, 0.12, GREY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.25)
    label(s, xs, y2, w, bh, "Sum the 10 frames", 16, BLACK, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)


def slide_fractionation(s):
    lines(s, MAG["fraction_top"], TOP_Y, size=18)
    frame_loop(s)
    picture(s, FIGS / "fig_cost.png", y=FIG_Y, h=4.2)
    bullets(s, [MAG["fraction_take"]], y=TAKE_Y)
    notes(s, MAG["fraction_notes"])



# ---------------------------------------------------------------- backup: beam effects over a tilt series (beam_ladder.py)
def fmt(v):
    """Two significant digits: 0.46, 0.099, 0.011; below 0.001 as text."""
    if v < 0.001:
        return "<0.001"
    d = max(2 - 1 - math.floor(math.log10(v)), 0)
    return f"{v:.{d}f}"


def tput(c, text, size=11, bold=False, italic=False, color=BLACK, fill=None, align=PP_ALIGN.CENTER):
    """Fill one table cell: text is a string or a list of (text, size, bold, color) lines."""
    from pptx.util import Pt
    c.vertical_anchor = MSO_ANCHOR.MIDDLE                   # default insets: 0.1 in at the sides, 0.05 in top and bottom
    tf = c.text_frame
    tf.word_wrap = True
    parts = text if isinstance(text, list) else [(text, size, bold, color)]
    for k, (t, sz, bd, col) in enumerate(parts):
        para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        para.alignment = align
        para.line_spacing = 1.0
        para.space_before = para.space_after = Pt(0)
        r = para.add_run()
        r.text = t
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(sz), bd, italic, "Arial"
        r.font.color.rgb = col
    if fill is not None:
        c.fill.solid()
        c.fill.fore_color.rgb = fill


def slide_ladder(s):
    from pptx.dml.color import RGBColor
    from pptx.util import Pt
    L = json.loads((HERE / "beam_ladder.json").read_text())
    m1 = L["measured_tilt1"]
    B = ("20A", "7A", "3A")
    vals = lambda d: [d[b] for b in B]                                     # noqa: E731
    last = f"tilt_{41}"
    water1 = vals(L["water_within_tilt_stationary_estimate"])           # liquid-preserving estimate, all water rows
    # (effect, model, tilt-1 cells, last-tilt cells, cost, frames); a cell is (3 numbers, estimate flag) or merged text
    rows = [
        ("damage", "None", (vals(m1["damage_none"]), False), (vals(L["damage_none_vs_envelope"][last]), True), "1×", "1"),
        ("damage", "Envelope exp(−D / 2Ne), one multiply", (vals(m1["damage_envelope"]), False), "not run", "≈1×", "1"),
        ("damage", "Atom jumps, 10 frames", "reference", "reference", "≈6×", "10"),
        ("water", "Same water every tilt", (water1, True), (vals(L["same_water_every_tilt"][last]), True), "1×", "1"),
        ("water", "New atomic water per tilt", (water1, True), (water1, True), "≈3×", "1"),
        ("water", "New surrogate water per tilt", (water1, True), (water1, True), "≈1×", "1"),
        ("water", "Water diffusion, 10 frames", "reference", "reference", "≈6×", "10"),
        ("lamella", "None, 2 mrad tilt per image", (vals(m1["tilt2"]), False), "not measured", "1×", "1"),
        ("lamella", "None, 10 mrad tilt per image", (vals(m1["tilt10"]), False), "not measured", "1×", "1"),
        ("lamella", "Tilt + drift, 10 frames", "reference", "reference", "≈6×", "10"),
        ("charge", "None", (vals(m1["charge"]), False), (vals(m1["charge"]), True), "1×", "1"),
        ("charge", "Lens, one phase", "reference", "reference", "≈1×", "1"),
    ]
    SYS, RND = ("systematic", "pass: 10% / N"), ("random", "pass: 10%")
    groups = {"damage": (("Damage", "D: dose; Ne: critical dose", "Ne = 4.3 e/Å² at 3 Å", "Specific damage: not modelled"), SYS),
              "water": (("Water motion", "1.1 Å² per e/Å² (3D)", "Surrogate: protein border untested"), RND),
              "lamella": (("Lamella motion", "Rigid shift: removed by alignment"), SYS),
              "charge": (("Charging", "Lens of focal length 60 mm", "Bee swarm: small at 2 to 4 µm"), SYS)}
    widths = [2.4, 1.1, 2.8] + [0.72] * 6 + [0.7, 0.85]
    nr, nc = len(rows) + 2, len(widths)
    x0, y0, row_h = 0.35, 1.8, 0.29
    gf = s.shapes.add_table(nr, nc, Inches(x0), Inches(y0), Inches(sum(widths)), Inches(row_h * nr))
    T = gf.table
    T.first_row = False
    T.horz_banding = False
    for j, w in enumerate(widths):
        T.columns[j].width = Inches(w)
    for i in range(nr):
        T.rows[i].height = Inches(row_h)
    HEAD, BAND_A, BAND_B, FAIL = (RGBColor(0xDC, 0xE6, 0xF2), RGBColor(0xFF, 0xFF, 0xFF),
                                  RGBColor(0xF3, 0xF3, 0xF3), RGBColor(0xFB, 0xD3, 0xBE))

    put = tput

    C1, C2, CC, CF = 3, 6, 9, 10                     # first column of tilt 1, of tilt 41, cost, frames
    for j in range(nc):
        for i in (0, 1):
            put(T.cell(i, j), "", fill=HEAD)
    for j, lab in ((0, "Effect"), (1, "Error"), (2, "Model"), (CC, "Cost"), (CF, "Frames")):
        T.cell(0, j).merge(T.cell(1, j)); put(T.cell(0, j), lab, 12, True, fill=HEAD)
    T.cell(0, C1).merge(T.cell(0, C1 + 2)); put(T.cell(0, C1), "Tilt 1 (3 e/Å²)", 12, True, fill=HEAD)
    T.cell(0, C2).merge(T.cell(0, C2 + 2)); put(T.cell(0, C2), "Tilt 41 (120 e/Å²)", 12, True, fill=HEAD)
    for j, lab in zip(list(range(C1, C1 + 3)) + list(range(C2, C2 + 3)), ("20 Å", "7 Å", "3 Å") * 2):
        put(T.cell(1, j), lab, 12, True, fill=HEAD)
    order = list(dict.fromkeys(r[0] for r in rows))
    for i, (g, model, c1, c2, cost, fr) in enumerate(rows, start=2):
        fill = BAND_A if order.index(g) % 2 == 0 else BAND_B
        put(T.cell(i, 2), model, fill=fill, align=PP_ALIGN.LEFT)
        put(T.cell(i, CC), cost, fill=fill)
        put(T.cell(i, CF), fr, fill=fill)
        for j0, cell in ((C1, c1), (C2, c2)):
            if isinstance(cell, str):
                for j in range(j0, j0 + 3):
                    put(T.cell(i, j), "", fill=fill)
                T.cell(i, j0).merge(T.cell(i, j0 + 2))
                put(T.cell(i, j0), cell, color=INK2, fill=fill)
            else:
                nums, est = cell
                for k, v in enumerate(nums):
                    put(T.cell(i, j0 + k), fmt(v), italic=est, fill=FAIL if v >= 0.1 else fill)
    for g in order:
        idx = [i for i, r in enumerate(rows, start=2) if r[0] == g]
        fill = BAND_A if order.index(g) % 2 == 0 else BAND_B
        for i in idx:
            put(T.cell(i, 0), "", fill=fill)
            put(T.cell(i, 1), "", fill=fill)
        T.cell(idx[0], 0).merge(T.cell(idx[-1], 0))
        T.cell(idx[0], 1).merge(T.cell(idx[-1], 1))
        (name, *sub), kind = groups[g]
        put(T.cell(idx[0], 0), [(name, 12, True, BLACK)] + [(t, 10, False, INK2) for t in sub], fill=fill,
            align=PP_ALIGN.LEFT)
        put(T.cell(idx[0], 1), [(kind[0], 11, False, BLACK), (kind[1], 10, False, INK2)], fill=fill)
    return gf


def slide_beam_ladder(s):
    s.shapes.title.text = MAG["ladder_title"]
    lines(s, MAG["ladder_top"], TOP_Y, size=18)
    slide_ladder(s)
    bullets(s, [MAG["ladder_take"]], y=TAKE_Y)
    notes(s, MAG["ladder_notes"])



def slide_bim(s):
    """One per-frame model for every beam-induced motion term: size, its source, error if left out, cost."""
    from pptx.dml.color import RGBColor
    L = json.loads((HERE / "beam_ladder.json").read_text())
    m1 = L["measured_tilt1"]
    B = ("20A", "7A", "3A")
    vals = lambda d: [d[b] for b in B]                                     # noqa: E731
    loc = L["local_motion_linear_drift_estimate"]
    g = lambda t, sz=11, col=BLACK: (t, sz, False, col)                    # noqa: E731
    # term rows: (term lines, model lines, [(size, tilt 1, tilt 41, row height)], source lines, cost lines)
    T41 = lambda: "not measured"                                           # noqa: E731
    rows = [
        (["Doming, lamella tilt"], ["Tilt + drift of the whole lamella"],
         [("2 mrad", (vals(m1["tilt2"]), False), T41(), 0.29), ("10 mrad", (vals(m1["tilt10"]), False), T41(), 0.29)],
         ["Guess from holes:", "Naydenova 2020"], ["shared ≈6×"]),
        (["Local motion"], ["Shifts in 100 to 200 nm patches"],
         [("1 Å per tilt", ("below 0.01", True), T41(), 0.29), ("6 Å per tilt", (vals(loc["6A_per_tilt"]), True), T41(), 0.29)],
         ["Lamellae: Kong 2026", "means 1 to 6 Å, up to 20 Å"], ["shared ≈6×"]),
        (["Initial burst"], ["Larger step in the first frames"],
         [("first ~4 e/Å²", "in the doming rows", T41(), 0.29)], ["Holes: Russo and Passmore 2014"], ["shared ≈6×"]),
        (["Water diffusion"], ["Steps that keep the liquid"],
         [("1.1 Å² per e/Å²", (vals(L["water_within_tilt_stationary_estimate"]), True),
           (vals(L["same_water_every_tilt"]["tilt_41"]), True), 0.29)], ["Holes: McMullan 2015"], ["shared ≈6×"]),
        (["Damage"], ["Atom jumps, or envelope multiply"],
         [("Ne = 4.3 e/Å²", (vals(m1["damage_none"]), False), (vals(L["damage_none_vs_envelope"]["tilt_41"]), True), 0.29)],
         ["Holes: Grant and Grigorieff 2015"], ["≈6× or ≈1×"]),
        (["Charging lens"], ["Thin lens φ0 − c r², one phase", "1 Å shift needs 40× this charge"],
         [("f = 60 mm", ("below 0.001", False), ("below 0.001", True), 0.48)],
         ["Holes: Russo and Henderson 2018", "Lamellae: may be far more"], ["≈1×"]),
        (["Charge fluctuations"], ["Bee swarm, not modelled"],
         [("–", "small at 2 to 4 µm", "not run", 0.29)], ["Holes: Russo and Henderson 2018"], ["–"]),
    ]
    widths = [1.65, 2.5, 1.2, 2.6] + [0.58] * 6 + [1.0]
    x0, y0, head_h = 0.38, 1.85, 0.3
    nr = 2 + sum(len(r[2]) for r in rows)
    nc = len(widths)
    heights = [head_h, head_h] + [h for r in rows for (*_, h) in r[2]]
    gf = s.shapes.add_table(nr, nc, Inches(x0), Inches(y0), Inches(sum(widths)), Inches(sum(heights)))
    T = gf.table
    T.first_row = False
    T.horz_banding = False
    for j, w in enumerate(widths):
        T.columns[j].width = Inches(w)
    for i, h in enumerate(heights):
        T.rows[i].height = Inches(h)
    HEAD, BAND_A, BAND_B, FAIL = (RGBColor(0xDC, 0xE6, 0xF2), RGBColor(0xFF, 0xFF, 0xFF),
                                  RGBColor(0xF3, 0xF3, 0xF3), RGBColor(0xFB, 0xD3, 0xBE))
    C1, C2, CC = 4, 7, 10
    for j in range(nc):
        for i in (0, 1):
            tput(T.cell(i, j), "", fill=HEAD)
    for j, lab in ((0, "Term"), (1, "Model, each frame"), (2, "Size used"), (3, "Source of the size"), (CC, "Cost")):
        T.cell(0, j).merge(T.cell(1, j)); tput(T.cell(0, j), lab, 12, True, fill=HEAD)
    T.cell(0, C1).merge(T.cell(0, C1 + 2)); tput(T.cell(0, C1), "Tilt 1 (3 e/Å²)", 12, True, fill=HEAD)
    T.cell(0, C2).merge(T.cell(0, C2 + 2)); tput(T.cell(0, C2), "Tilt 41 (120 e/Å²)", 12, True, fill=HEAD)
    for j, lab in zip(list(range(C1, C1 + 3)) + list(range(C2, C2 + 3)), ("20 Å", "7 Å", "3 Å") * 2):
        tput(T.cell(1, j), lab, 11, True, fill=HEAD)
    i = 2
    for k, (term, model, subs, src, cost) in enumerate(rows):
        fill = BAND_A if k % 2 == 0 else BAND_B
        i0, i1 = i, i + len(subs) - 1
        for r_ in range(i0, i1 + 1):
            for j in range(nc):
                tput(T.cell(r_, j), "", fill=fill)
        for j, lines_, al in ((0, None, PP_ALIGN.LEFT), (1, model, PP_ALIGN.LEFT), (3, src, PP_ALIGN.LEFT),
                              (CC, cost, PP_ALIGN.CENTER)):
            if i1 > i0:
                T.cell(i0, j).merge(T.cell(i1, j))
            if j == 0:
                txt = [(term[0], 11, True, BLACK)] + [g(t, 10, INK2) for t in term[1:]]
            else:
                txt = [g(t) for t in lines_]
            tput(T.cell(i0, j), txt, fill=fill, align=al)
        for size, c1, c2, _h in subs:
            tput(T.cell(i, 2), [g(t) for t in size] if isinstance(size, list) else size, fill=fill)
            for j0, cell in ((C1, c1), (C2, c2)):
                if isinstance(cell, str) or isinstance(cell[0], str):
                    T.cell(i, j0).merge(T.cell(i, j0 + 2))
                    if isinstance(cell, str):
                        tput(T.cell(i, j0), cell, 10, color=INK2, fill=fill)
                    else:
                        tput(T.cell(i, j0), cell[0], 10, italic=cell[1], fill=fill)
                else:
                    nums, est = cell
                    for kk, v in enumerate(nums):
                        tput(T.cell(i, j0 + kk), "<0.01" if v < 0.01 else fmt(v), 10, italic=est,
                             fill=FAIL if v >= 0.1 else fill)
            i += 1
    return y0 + sum(heights)


def slide_beam_motion(s):
    s.shapes.title.text = MAG["bim_title"]
    lines(s, MAG["bim_top"], TOP_Y, size=18)
    y_end = slide_bim(s)
    label(s, 0.38, y_end + 0.14, 12.45, 0.3, MAG["bim_key"], 12, color=INK2)
    bullets(s, [MAG["bim_take"]], y=TAKE_Y)
    notes(s, MAG["bim_notes"])


# ---------------------------------------------------------------- build
def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in KEEP:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s1, s2, s3 = prs.slides
    slide_motion(s1)
    slide_charging(s2)
    slide_fractionation(s3)
    slide_beam_ladder(prs.slides.add_slide(s3.slide_layout))     # backup 4, new in v07
    slide_beam_motion(prs.slides.add_slide(s3.slide_layout))     # backup 5, new in v07
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
