"""Build the motion and charging slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 11 ("Sample: Beam Induced Motion and Charging"), 26 ("Sample: Charging") and 28
("Detection: Dose Fractionation") of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only) and adds
native-shape sketches, figures from fig_*.py, lines of facts under the title, one take-home line at the
bottom with Colin's square bullet, as on the other slides (talk/deck/FEEDBACK.md rule 11) and short speaker notes.
Slides 4 and 5 are new (v07): "Beam Effects: Models Over a Tilt Series" and "Beam Effects: One Model for All
Motion", native tables from beam_ladder.json, on the layout of slide 3. check_layout.py
checks the deck layout rules (talk/deck/CONVENTIONS.md), table cells included.
Never edits the source deck. Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_motion_vNN.pptx
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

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
TOP_Y, FIG_Y, TAKE_Y = 1.0, 1.85, 6.24      # facts under the title, figures, one bulleted take-home line (FEEDBACK rule 11)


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
    label(s, 0.55, base + 0.65, 6.3, 0.4, [("φ", M), (": phase,  ", ""), ("r", M), (": distance from center,  ", ""),
                                           ("c", M), (": set by charge", "")], 16, INK2)
    label(s, 0.55, base + 1.05, 6.0, 0.4, [("Lens of focal length ", ""), ("f", M), (" = π / (", "m"), ("λc", M),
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


def tput(c, text, bold=False, italic=False, color=BLACK, fill=None, align=PP_ALIGN.CENTER, size=12):
    """Fill one table cell: text is a string or a list of (text, bold, color) lines. 12 pt is the deck minimum."""
    c.vertical_anchor = MSO_ANCHOR.MIDDLE                   # default side insets (Quick Look ignores others)
    c.margin_top = c.margin_bottom = Inches(0.03)
    tf = c.text_frame
    tf.word_wrap = True
    for k, (t, bd, col) in enumerate(text if isinstance(text, list) else [(text, bold, color)]):
        para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        para.alignment, para.line_spacing = align, 1.0
        para.space_before = para.space_after = Pt(0)
        r = para.add_run()
        r.text = t
        r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(size), bd, italic, "Arial"
        r.font.color.rgb = col
    if fill is not None:
        c.fill.solid()
        c.fill.fore_color.rgb = fill


HEAD, BAND, FAIL = RGBColor(0xDC, 0xE6, 0xF2), (RGBColor(0xFF, 0xFF, 0xFF), RGBColor(0xF3, 0xF3, 0xF3)), RGBColor(0xFB, 0xD3, 0xBE)


def error_table(s, x0, y0, widths, heads, groups, c1, row_h, head_h=0.3):
    """Table with two blocks of three error columns (tilt 1 from column c1, tilt 41 after it). Returns its bottom, in.

    heads: {column: text}. groups: one dict per effect, with `merged` {column: lines} for cells that span the group and
    `rows`, each a dict {column: text} plus "t1" and "t41": ([20 A, 7 A, 3 A], estimate) or (text, estimate), or a
    plain string for a status in grey."""
    n = 2 + sum(len(g["rows"]) for g in groups)
    heights = [head_h] * 2 + [row_h] * (n - 2)
    T = s.shapes.add_table(n, len(widths), Inches(x0), Inches(y0), Inches(sum(widths)), Inches(sum(heights))).table
    T.first_row = T.horz_banding = False
    for j, w in enumerate(widths):
        T.columns[j].width = Inches(w)
    for i, h in enumerate(heights):
        T.rows[i].height = Inches(h)
    blocks = {"t1": c1, "t41": c1 + 3}
    for i in (0, 1):
        for j in range(len(widths)):
            tput(T.cell(i, j), "", fill=HEAD)
    for j, t in heads.items():
        T.cell(0, j).merge(T.cell(1, j))
        tput(T.cell(0, j), t, True, fill=HEAD)
    for key, t in (("t1", "Tilt 1"), ("t41", "Tilt 41 of 41")):
        T.cell(0, blocks[key]).merge(T.cell(0, blocks[key] + 2))
        tput(T.cell(0, blocks[key]), t, True, fill=HEAD)
        for k, b in enumerate(("20 Å", "7 Å", "3 Å")):
            tput(T.cell(1, blocks[key] + k), b, True, fill=HEAD)
    i = 2
    for gi, g in enumerate(groups):
        fill, last = BAND[gi % 2], i + len(g["rows"]) - 1
        for a in range(i, last + 1):
            for j in range(len(widths)):
                tput(T.cell(a, j), "", fill=fill)
        for j, txt in g["merged"].items():
            if last > i:
                T.cell(i, j).merge(T.cell(last, j))
            tput(T.cell(i, j), [(t, j == 0 and k == 0, BLACK if k == 0 else INK2) for k, t in enumerate(txt)], fill=fill,
                 align=PP_ALIGN.LEFT if j == 0 or j in g.get("left", ()) else PP_ALIGN.CENTER)
        for r in g["rows"]:
            for j, t in r.items():
                if isinstance(j, int):
                    tput(T.cell(i, j), t, fill=fill, align=PP_ALIGN.LEFT if j in g.get("left", ()) else PP_ALIGN.CENTER)
            for key, j0 in blocks.items():
                v = r[key]
                if isinstance(v, str) or isinstance(v[0], str):
                    T.cell(i, j0).merge(T.cell(i, j0 + 2))
                    grey = isinstance(v, str)
                    tput(T.cell(i, j0), v if grey else v[0], italic=not grey and v[1], color=INK2 if grey else BLACK, fill=fill)
                else:
                    for k, e in enumerate(v[0]):
                        tput(T.cell(i, j0 + k), "<0.01" if e < 0.01 else fmt(e), italic=v[1], fill=FAIL if e >= 0.1 else fill)
            i += 1
    return y0 + sum(heights)


def ladder_values():
    L = json.loads((HERE / "beam_ladder.json").read_text())
    return L, L["measured_tilt1"], lambda d: [d[b] for b in ("20A", "7A", "3A")]


def slide_beam_ladder(s):
    """Backup: model ladder per beam effect, error and cost at the first and last tilt."""
    L, m1, v = ladder_values()
    s.shapes.title.text = MAG["ladder_title"]
    lines(s, MAG["ladder_top"], TOP_Y, size=18)
    ref = {"t1": "reference", "t41": "reference"}
    water1 = (v(L["water_within_tilt_stationary_estimate"]), True)       # estimate that keeps the liquid structure
    SYS, RND = ["systematic", "pass: 10% / N"], ["random", "pass: 10%"]
    groups = [
        dict(left=(2,), merged={0: ["Damage", "critical dose at 3 Å:", "4.3 e/Å²"], 1: SYS}, rows=[
            {2: "None", "t1": (v(m1["damage_none"]), False), "t41": (v(L["damage_none_vs_envelope"]["tilt_41"]), True), 9: "1×", 10: "1"},
            {2: "Envelope, one multiply", "t1": (v(m1["damage_envelope"]), False), "t41": "not run", 9: "≈1×", 10: "1"},
            {2: "Atom jumps, 10 frames", **ref, 9: "≈6×", 10: "10"}]),
        dict(left=(2,), merged={0: ["Water motion", "1.1 Å² per e/Å²", "(mean square, 3D)"], 1: RND}, rows=[
            {2: "Same every tilt", "t1": water1, "t41": (v(L["same_water_every_tilt"]["tilt_41"]), True), 9: "1×", 10: "1"},
            {2: "New per tilt, atomic or surrogate", "t1": water1, "t41": water1, 9: "≈3× or ≈1×", 10: "1"},
            {2: "Water diffusion, 10 frames", **ref, 9: "≈6×", 10: "10"}]),
        dict(left=(2,), merged={0: ["Lamella motion", "sizes guessed"], 1: SYS}, rows=[
            {2: "None, 2 mrad tilt per image", "t1": (v(m1["tilt2"]), False), "t41": "not measured", 9: "1×", 10: "1"},
            {2: "None, 10 mrad tilt per image", "t1": (v(m1["tilt10"]), False), "t41": "not measured", 9: "1×", 10: "1"},
            {2: "Tilt + drift, 10 frames", **ref, 9: "≈6×", 10: "10"}]),
        dict(left=(2,), merged={0: ["Charging lens"], 1: SYS[:1]}, rows=[
            {2: "None, against lens f = 60 mm", "t1": ("below 0.001", False), "t41": ("below 0.001", True), 9: "1×", 10: "1"}]),
    ]
    assert max(v(m1["charge"])) < 1e-3
    y = error_table(s, 0.4, FIG_Y, [1.8, 1.4, 2.8] + [0.72] * 6 + [1.15, 0.9],
                    {0: "Effect", 1: "Error", 2: "Model", 9: "Cost", 10: "Frames"}, groups, 3, 0.32, 0.32)      # 0.32 in: smallest row Quick Look draws at 12 pt
    label(s, 0.4, y + 0.1, 12.2, 0.29, MAG["ladder_foot"], 12, INK2)
    bullets(s, [MAG["ladder_take"]], y=TAKE_Y)
    notes(s, MAG["ladder_notes"])


def slide_beam_motion(s):
    """Backup: one per-frame model for every beam-induced motion term, with size, error if left out, and cost."""
    L, m1, v = ladder_values()
    loc = L["local_motion_linear_drift_estimate"]
    assert max(v(loc["1A_per_tilt"])) < 0.01 and max(v(m1["charge"])) < 1e-3
    s.shapes.title.text = MAG["bim_title"]
    lines(s, MAG["bim_top"], TOP_Y, size=18)
    nm, shared = "not measured", ["shared ≈6×"]
    groups = [
        dict(left=(1,), merged={0: ["Doming, tilt"], 1: ["Tilt + drift of the lamella"], 9: shared}, rows=[
            {2: "2 mrad (guess, holes)", "t1": (v(m1["tilt2"]), False), "t41": nm},
            {2: "10 mrad (guess, holes)", "t1": (v(m1["tilt10"]), False), "t41": nm}]),
        dict(left=(1,), merged={0: ["Local motion"], 1: ["Shifts in 100 to 200 nm patches"], 9: shared}, rows=[
            {2: "1 Å per tilt (lamellae)", "t1": ("below 0.01", True), "t41": nm},
            {2: "6 Å per tilt (lamellae)", "t1": (v(loc["6A_per_tilt"]), True), "t41": nm}]),
        dict(left=(1,), merged={0: ["Water diffusion"], 1: ["Steps that keep the liquid"], 9: shared}, rows=[
            {2: "1.1 Å² per e/Å² (holes)", "t1": (v(L["water_within_tilt_stationary_estimate"]), True),
             "t41": (v(L["same_water_every_tilt"]["tilt_41"]), True)}]),
        dict(left=(1,), merged={0: ["Damage"], 1: ["Atom jumps, or envelope"], 9: ["≈6× or ≈1×"]}, rows=[
            {2: "critical dose 4.3 e/Å²", "t1": (v(m1["damage_none"]), False),
             "t41": (v(L["damage_none_vs_envelope"]["tilt_41"]), True)}]),
        dict(left=(1,), merged={0: ["Charging lens"], 1: ["Thin lens, one phase"], 9: ["≈1×"]}, rows=[
            {2: "f = 60 mm (holes)", "t1": ("below 0.001", False), "t41": ("below 0.001", True)}]),
    ]
    y = error_table(s, 0.7, FIG_Y, [1.6, 2.75, 2.15] + [0.72] * 6 + [1.2],
                    {0: "Term", 1: "Model, each frame", 2: "Size (measured on)", 9: "Cost"}, groups, 3, 0.32, 0.32)
    for k, t in enumerate(MAG["bim_foot"]):
        label(s, 0.7, y + 0.12 + 0.36 * k, 12.2, 0.32, t, 14, INK2)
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
