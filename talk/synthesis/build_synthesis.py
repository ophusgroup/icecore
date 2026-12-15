"""Build the synthesis piece from a copy of the v02 deck: the Tradeoffs grid at 10%, 30% and 100% of the shot noise
of one tilt (identical layouts, so flipping through them shows the transition cell by cell), then the two take-home
slides (Accuracy, Computational Cost).

    /Users/cophus/miniconda3/bin/python3 build_synthesis.py [v01]

Reads grid_numbers.json (grid_numbers.py) and take_home.json (take_home.py), both next to this script.
Writes Talks/2026_CZI_cryoET/20261215_CZI_cryoET_synthesis_<version>.pptx.
"""
from __future__ import annotations

import copy
import json
import math
import shutil
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

from pptx_helpers import (ARROW_RED, BLACK, BLUE, CARDINAL, GREY, INK2, PROTEIN, STATUS, WATER, add_runs, bullet_para, label,
                          line, notes, oval, poly, rect, textbox)

HERE = Path(__file__).resolve().parent
TALK = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET")
V02 = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v01"
OUT = TALK / f"20261215_CZI_cryoET_synthesis_{VERSION}.pptx"
G = json.loads((HERE / "grid_numbers.json").read_text())
TH = json.loads((HERE / "take_home.json").read_text())

PASS = G["pass_line"]
BANDS = ["20A", "7A", "3A"]
BAND_LABEL = {"20A": "20 Å shapes", "7A": "7 Å helices", "3A": "3 Å side chains"}   # short forms of slide 3


# ---------------------------------------------------------------- number formats and status
def fmt_pct(x):
    """Error power over shot noise power, as a percent: two significant figures."""
    v = 100 * x
    if v >= 100:
        return f"{round(v, -1):.0f}%"
    if v >= 10:
        return f"{v:.0f}%"
    if v >= 1:
        return f"{v:.1f}%"
    return f"{v:.2g}%"


def status(x):
    """Under the 10% pass line, within 3 times of it, or further off."""
    return "adequate" if x < PASS else ("marginal" if x < 3 * PASS else "fails")


def fmt_s(t):
    return f"{t:.1f} s" if t < 10 else f"{t:.0f} s"


# ---------------------------------------------------------------- deck from v02
def keep_slides(prs, keep):
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i not in keep:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)


def clear(slide):
    for sh in list(slide.shapes):
        if sh != slide.shapes.title:
            sh._element.getparent().remove(sh._element)


# ---------------------------------------------------------------- grid geometry (inches)
# One number per cell: the thickest lamella whose error stays under 10% of the shot noise of one tilt.
# Sample blocks down the side (cost column: time per run), physics across (cost row: time per image),
# the 20, 7 and 3 A bands as the rows inside each sample block.
X0, CW, CG = 5.42, 1.50, 0.08           # first cell x, column pitch, gap
XR, WR = 0.05, 2.5                      # row names: x, width
XA = 2.62                               # sample axis (between row names and band names)
Y0, RH, RG, BG = 2.60, 0.31, 0.03, 0.10  # first row y, row height, gap in a block, gap between blocks
CONTENT_MAX, TAKE_TOP, TAKE_H = 6.12, 6.24, 0.56   # deck CONVENTIONS: content above 6.12 in, take-home 6.24 to 6.80 in
DY = 0.18                               # header rows shifted down to make room for the legend row
COLS = [1, 2, 3, 4, 5]
COL_NAME = {1: ["weak phase", "projection"], 2: ["strong phase", "projection"], 3: ["single", "scattering"],
            4: ["multislice"], 5: ["absorptive", "multislice"]}
ROWS = ["a", "b", "c"]
ROW_NAME = {"a": ["coarse-grained proteins,", "continuum water"], "b": ["atomic proteins,", "continuum water"],
            "c": ["atomic proteins,", "atomic water"]}
T_GOOD = 200.0                          # nm: green if the cell passes at this thickness
COL_TIMES = G["columns"]                # one L40S GPU, one 200 nm image (forward/hpc_times.json); est: estimate
COL_TIME_LABEL = [["One L40S GPU,"], [f"one {G['t_nm']:.0f} nm image"]]


def block_y(row):
    i = ROWS.index(row)
    return Y0 + i * (3 * RH + 2 * RG + BG)


def cell_xy(row, col, band):
    return (X0 + COLS.index(col) * CW, block_y(row) + BANDS.index(band) * (RH + RG), CW - CG, RH)


def tmax_text(v):
    t, f = v["t"], v["flag"]
    if f == ">":
        return "≥800 nm", "adequate"
    if f == "<":
        return "<25 nm", "fails"
    return f"{t:.0f} nm", ("adequate" if t >= T_GOOD else "marginal")


def tile(s, x, y, w, h, status_, runs, size, name, bold=True):
    fill_c, line_c, text_c = STATUS[status_]
    rect(s, x, y, w, h, fill_c, line=line_c, line_w=1.25, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"{name} tile")
    if isinstance(runs, str):
        runs = [(runs, "b" if bold else "")]
    label(s, x, y, w, h, runs, size, text_c, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, name=f"{name} text", inset=0.0)


def grid_slide(s, g):
    """One grid, pass line at g["pct"]% of the shot noise of one tilt (grid_numbers.json tmax_at, forward rule).
    Everything but the title, the threshold in the chart label, the cells and the take-away is the same on all three."""
    clear(s)
    s.shapes.title.text = g["title"]
    # what the chart shows (top left) and what the colors mean (top right)
    cut = f"{g['pct']}%"
    label(s, 0.3, 0.98, 12.6, 0.4, f"Thickness up to which the error stays under {cut} of the shot noise of one tilt", 18,
          BLACK, name="Chart label")
    items = (("adequate", f"passes at {T_GOOD:.0f} nm"), ("marginal", "passes only thinner"),
             ("fails", "fails even at 25 nm"))
    lx = 0.34
    for st, word in items:
        ww = 0.11 * len(word) + 0.3
        f, l, _ = STATUS[st]
        rect(s, lx, 1.38, 0.22, 0.22, f, line=l, line_w=1.25, name=f"Legend {st}")          # centre 1.49 in
        label(s, lx + 0.27, 1.33, ww, 0.32, word, 16, BLACK, anchor=MSO_ANCHOR.MIDDLE, name=f"Legend {st} text")
        lx += 0.27 + ww + 0.25

    # axes, as on the v02 slide (red arrows, physics across, sample down)
    ya = Y0 - 0.1
    y_end = block_y("c") + 3 * RH + 2 * RG
    line(s, XA, ya, XA, y_end + 0.12, ARROW_RED, 4.0, arrow=True, name="Sample axis")
    line(s, XA, ya, 12.95, ya, ARROW_RED, 4.0, arrow=True, name="Physics axis")
    cols = G["columns"]
    for c in COLS:
        x = X0 + COLS.index(c) * CW
        w = CW - CG
        label(s, x - 0.05, 1.42 + DY, w + 0.1, 0.56, [[n] for n in COL_NAME[c]], 16, BLACK, PP_ALIGN.CENTER,
              MSO_ANCHOR.BOTTOM, name=f"Column {c}")
        if COL_TIMES is None:        # slot kept empty until the L40S per-image times arrive
            continue
        v = COL_TIMES[str(c)]
        txt = (f"{v['s']:.1f} s" if v["s"] < 5 else f"{v['s']:.0f} s") + (" (est.)" if v["est"] else "")
        label(s, x, 1.97 + DY, w, 0.28, txt, 15, INK2, PP_ALIGN.CENTER,
              name=f"Column {c} time")
    if COL_TIMES is not None:
        label(s, XA + 0.1, 1.80, X0 - XA - 0.2, 0.62, COL_TIME_LABEL, 13, INK2, PP_ALIGN.RIGHT, MSO_ANCHOR.BOTTOM,
              name="Image time label")
    label(s, XR, 1.80, WR, 0.62, [["run, 25 to 800 nm:"], ["one L40S, water already made"]], 13, INK2,
          PP_ALIGN.CENTER, MSO_ANCHOR.BOTTOM, name="Pass time label")

    rc = G["row_cost"]
    T10 = G["tmax_at"][g["pct"]]
    for r in ROWS:
        yb = block_y(r)
        hb = 3 * RH + 2 * RG
        v = rc.get(r)
        when = f"run: {v['wall_s']:.0f} s" if v and v["clean"] else "run: not timed alone"
        label(s, XR, yb, WR, hb, [[n] for n in ROW_NAME[r]] + [[(when, "")]], 14, BLACK, PP_ALIGN.CENTER,
              MSO_ANCHOR.MIDDLE, name=f"Row {r}")
        # recolor the time line grey
        for run in s.shapes[-1].text_frame.paragraphs[-1].runs:
            run.font.color.rgb = INK2
            run.font.size = Pt(13)
        for b in BANDS:
            _, y, _, h = cell_xy(r, 1, b)
            label(s, XA + 0.1, y, X0 - XA - 0.16, h, BAND_LABEL[b], 14, INK2, PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE,
                  name=f"Row {r} {b}", inset=0.0)
        for c in COLS:
            key = f"{r}{c}"
            nm = f"Cell {key}"
            if r == "c" and c == 5:
                x, y, w, _ = cell_xy(r, c, "20A")
                rect(s, x, y, w, hb, None, line=CARDINAL, line_w=3.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                     name=f"{nm} outline")
                label(s, x, y, w, hb, [[("reference", "b")]], 16, CARDINAL,
                      PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, name=f"{nm} text")
                continue
            for b in BANDS:
                x, y, w, h = cell_xy(r, c, b)
                if key not in T10:
                    tile(s, x, y, w, h, "not run", "not run", 15, f"{nm} {b}", bold=False)
                    continue
                txt, st = tmax_text(T10[key][b])
                tile(s, x, y, w, h, st, txt, 16, f"{nm} {b}")

    # motion: not on the benchmark; its cost is known
    m = G.get("motion", {})
    ym = y_end + 0.06
    assert ym + 0.28 <= CONTENT_MAX + 1e-9, ym + 0.28
    txt = "beam-induced motion: not run on the benchmark"
    if "frames_cost" in m:
        txt += f"; 10 frames per tilt cost about {m['frames_cost']:.0f}× a static tilt (L40S, 32 CPU threads)"
    tile(s, XA + 0.1, ym, X0 + 5 * CW - CG - XA - 0.1, 0.28, "not run", [(txt, "")], 13, "Row d")

    # what to take from it
    tb = textbox(s, 0.35, TAKE_TOP, 12.6, TAKE_H, anchor=MSO_ANCHOR.MIDDLE, name="Take-away")
    bullet_para(tb.text_frame.paragraphs[0], g["take"], 20)
    pPr = tb.text_frame.paragraphs[0]._p.get_or_add_pPr()     # same indent as the water slide's bottom line
    pPr.set("marL", "228600")
    pPr.set("indent", "-228600")


# ---------------------------------------------------------------- take-home icons (native shapes)
def icon(s, kind, x, y, sz):
    """Small pictogram in a sz x sz box at (x, y)."""
    c = x + sz / 2
    if kind == "tomogram":            # lamella slab with a vertical beam and a 20 A tile
        line(s, c, y + 0.02, c, y + 0.36 * sz, BLUE, 2.0, arrow=True, name="Icon beam")
        rect(s, x + 0.12 * sz, y + 0.4 * sz, 0.76 * sz, 0.28 * sz, WATER, line=BLUE, line_w=1.0, name="Icon slab")
        for k, fx in enumerate((0.25, 0.48, 0.7)):
            oval(s, x + fx * sz, y + 0.46 * sz, 0.11 * sz, 0.13 * sz, PROTEIN, line=INK2, line_w=0.5,
                 name=f"Icon protein {k}")
        f, l, t = STATUS["adequate"]
        rect(s, x + 0.12 * sz, y + 0.74 * sz, 0.76 * sz, 0.24 * sz, f, line=l, line_w=1.0,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, name="Icon tile")
    elif kind == "average":           # stack of particle copies into one
        for k in range(4):
            oval(s, x + (0.05 + 0.1 * k) * sz, y + (0.08 + 0.1 * k) * sz, 0.42 * sz, 0.42 * sz, PROTEIN,
                 line=INK2, line_w=0.75, name=f"Icon copy {k}")
        line(s, x + 0.6 * sz, y + 0.55 * sz, x + 0.74 * sz, y + 0.55 * sz, BLACK, 1.5, arrow=True, name="Icon sum")
        oval(s, x + 0.66 * sz, y + 0.35 * sz, 0.34 * sz, 0.34 * sz, RGB_DARK_PROTEIN, line=BLACK, line_w=1.0,
             name="Icon average")
    elif kind == "water":             # atomic water dots vs a uniform continuum
        rect(s, x, y + 0.15 * sz, 0.46 * sz, 0.7 * sz, WATER, line=BLUE, line_w=0.75, name="Icon continuum")
        rect(s, x + 0.54 * sz, y + 0.15 * sz, 0.46 * sz, 0.7 * sz, None, line=BLUE, line_w=0.75, name="Icon atomic box")
        for i in range(3):
            for j in range(4):
                oval(s, x + (0.58 + 0.13 * i + 0.03 * (j % 2)) * sz, y + (0.2 + 0.16 * j) * sz, 0.08 * sz,
                     0.08 * sz, BLUE, name=f"Icon water {i}{j}")
    elif kind == "cost":              # bar pair: making the water vs the physics
        base = y + 0.92 * sz
        rect(s, x + 0.1 * sz, base - 0.8 * sz, 0.3 * sz, 0.8 * sz, WATER, line=BLUE, line_w=1.0, name="Icon bar water")
        rect(s, x + 0.55 * sz, base - 0.26 * sz, 0.3 * sz, 0.26 * sz, PROTEIN, line=INK2, line_w=1.0,
             name="Icon bar physics")
        line(s, x, base, x + sz, base, BLACK, 1.25, name="Icon base")
    elif kind == "motion":            # random walk of one atom
        pts = [(0.15, 0.7), (0.3, 0.45), (0.42, 0.62), (0.55, 0.3), (0.7, 0.5), (0.82, 0.25)]
        poly(s, [(x + a * sz, y + b * sz) for a, b in pts], None, line=INK2, line_w=1.25, close=False,
             name="Icon walk")
        for k, (a, b) in enumerate(pts):
            oval(s, x + a * sz - 0.05 * sz, y + b * sz - 0.05 * sz, 0.1 * sz, 0.1 * sz,
                 BLUE if k == len(pts) - 1 else WATER, line=BLUE, line_w=0.5, name=f"Icon step {k}")
    elif kind == "charge":            # a + and a - charge, each in its screening cloud
        for k_, (fx, fy, plus, col) in enumerate(((0.32, 0.36, True, ARROW_RED), (0.68, 0.64, False, BLUE))):
            cx, cy = x + fx * sz, y + fy * sz
            oval(s, cx - 0.3 * sz, cy - 0.3 * sz, 0.6 * sz, 0.6 * sz, None, line=col, line_w=0.75,
                 name=f"Icon cloud {k_}")
            oval(s, cx - 0.13 * sz, cy - 0.13 * sz, 0.26 * sz, 0.26 * sz, PROTEIN, line=INK2, line_w=0.75,
                 name=f"Icon charge {k_}")
            line(s, cx - 0.07 * sz, cy, cx + 0.07 * sz, cy, BLACK, 1.25, name=f"Icon sign {k_}")
            if plus:
                line(s, cx, cy - 0.07 * sz, cx, cy + 0.07 * sz, BLACK, 1.25, name=f"Icon plus {k_}")
    elif kind == "beads":             # a protein as a chain of residue beads
        pts = [(0.12, 0.62), (0.27, 0.42), (0.45, 0.52), (0.58, 0.32), (0.75, 0.45), (0.86, 0.66), (0.66, 0.74)]
        for k_, (a, b) in enumerate(pts):
            oval(s, x + (a - 0.1) * sz, y + (b - 0.1) * sz, 0.2 * sz, 0.2 * sz, PROTEIN, line=INK2, line_w=0.75,
                 name=f"Icon bead {k_}")
    elif kind == "passline":          # three error bars against a dashed pass line
        base = y + 0.92 * sz
        for k_, (fx, hh, st) in enumerate(((0.08, 0.3, "adequate"), (0.38, 0.5, "adequate"), (0.68, 0.85, "fails"))):
            f, l, _ = STATUS[st]
            rect(s, x + fx * sz, base - hh * sz, 0.24 * sz, hh * sz, f, line=l, line_w=1.0, name=f"Icon bar {k_}")
        line(s, x, base - 0.6 * sz, x + sz, base - 0.6 * sz, BLACK, 1.5, dash=True, name="Icon pass line")
        line(s, x, base, x + sz, base, BLACK, 1.25, name="Icon base")
    elif kind == "bars":              # time per image rising from projection to multislice
        base = y + 0.92 * sz
        for k_, hh in enumerate((0.12, 0.32, 0.85)):
            rect(s, x + (0.08 + 0.3 * k_) * sz, base - hh * sz, 0.24 * sz, hh * sz, PROTEIN, line=INK2, line_w=1.0,
                 name=f"Icon time {k_}")
        line(s, x, base, x + sz, base, BLACK, 1.25, name="Icon base")
    elif kind == "absorb":            # beam into a slab, fewer electrons out
        line(s, c, y, c, y + 0.3 * sz, BLUE, 4.0, arrow=True, name="Icon beam in")
        rect(s, x + 0.1 * sz, y + 0.34 * sz, 0.8 * sz, 0.3 * sz, WATER, line=BLUE, line_w=1.0, name="Icon slab")
        line(s, c, y + 0.66 * sz, c, y + sz, BLUE, 1.25, arrow=True, name="Icon beam out")
    elif kind == "runs":              # run time: continuum water against atomic water, nearly equal
        base = y + 0.92 * sz
        rect(s, x + 0.1 * sz, base - 0.74 * sz, 0.32 * sz, 0.74 * sz, WATER, line=BLUE, line_w=1.0,
             name="Icon bar continuum")
        rect(s, x + 0.55 * sz, base - 0.8 * sz, 0.32 * sz, 0.8 * sz, None, line=BLUE, line_w=1.0, name="Icon bar atomic")
        for j in range(4):
            for i in range(2):
                oval(s, x + (0.6 + 0.12 * i) * sz, y + (0.2 + 0.17 * j) * sz, 0.08 * sz, 0.08 * sz, BLUE,
                     name=f"Icon water {i}{j}")
        line(s, x, base, x + sz, base, BLACK, 1.25, name="Icon base")
    elif kind == "pixels":            # coarse pixel grid next to a fine one
        for i in range(2):
            for j in range(2):
                rect(s, x + i * 0.22 * sz, y + 0.28 * sz + j * 0.22 * sz, 0.22 * sz, 0.22 * sz, WATER, line=BLUE,
                     line_w=0.75, name=f"Icon coarse {i}{j}")
        for i in range(4):
            for j in range(4):
                rect(s, x + 0.54 * sz + i * 0.11 * sz, y + 0.28 * sz + j * 0.11 * sz, 0.11 * sz, 0.11 * sz, None,
                     line=BLUE, line_w=0.5, name=f"Icon fine {i}{j}")
    elif kind == "noise":             # random field: grey levels on a grid, no atoms
        lv = [0.55, 0.2, 0.8, 0.35, 0.1, 0.65, 0.3, 0.9, 0.45, 0.75, 0.15, 0.6, 0.85, 0.25, 0.5, 0.05]
        for i in range(4):
            for j in range(4):
                g = int(235 - 150 * lv[4 * i + j])
                rect(s, x + (0.04 + 0.23 * i) * sz, y + (0.04 + 0.23 * j) * sz, 0.23 * sz, 0.23 * sz,
                     RGBColor(g, g, min(255, g + 20)), name=f"Icon field {i}{j}")
        rect(s, x + 0.04 * sz, y + 0.04 * sz, 0.92 * sz, 0.92 * sz, None, line=BLUE, line_w=0.75, name="Icon field box")
    elif kind == "slices":            # thick slices: few slabs instead of many
        for k_ in range(3):
            rect(s, x + 0.05 * sz, y + (0.08 + 0.3 * k_) * sz, 0.9 * sz, 0.24 * sz, WATER, line=BLUE, line_w=0.75,
                 name=f"Icon slice {k_}")
    elif kind == "nyquist":           # square grid limit with the round band limit inside
        rect(s, x + 0.05 * sz, y + 0.05 * sz, 0.9 * sz, 0.9 * sz, None, line=BLUE, line_w=1.0, name="Icon Nyquist")
        oval(s, x + 0.1 * sz, y + 0.1 * sz, 0.8 * sz, 0.8 * sz, WATER, line=BLUE, line_w=1.0, name="Icon band limit")
    elif kind == "optics":            # lens with a beam
        oval(s, x + 0.1 * sz, y + 0.38 * sz, 0.8 * sz, 0.24 * sz, WATER, line=BLUE, line_w=1.0, name="Icon lens")
        line(s, c, y, c, y + sz, BLUE, 1.5, name="Icon axis")


RGB_DARK_PROTEIN = PROTEIN


def takehome_slide(s, spec):
    """One take-home slide: a top line that says what everything is compared with, then one line per message
    (icon, bold lead, text); a {"header": ...} entry starts a group with a bold line and no icon."""
    clear(s)
    s.shapes.title.text = spec["title"]
    label(s, 0.3, 1.0, 12.6, 0.42, spec["top"], 20, BLACK, name="Top line")
    size, y, pitch, sz = spec["size"], spec["y0"], spec["pitch"], spec["sz"]
    x_icon, x_text = 0.5, 0.5 + sz + 0.35
    for k, m in enumerate(spec["msgs"]):
        if "header" in m:
            label(s, 0.3, y + 0.04, 12.6, pitch - 0.08, [(m["header"], "b")], size, BLACK, anchor=MSO_ANCHOR.MIDDLE,
                  name=f"Header {k + 1}")
            y += pitch
            continue
        icon(s, m["icon"], x_icon, y + (pitch - sz) / 2, sz)
        runs = [(m["lead"], "b"), (m["text"], "")]
        label(s, x_text, y + 0.02, 13.2 - x_text, pitch - 0.04, runs, size, BLACK, anchor=MSO_ANCHOR.MIDDLE,
              name=f"Message {k + 1}", spacing=1.5)
        y += pitch


TINT, EDGE = RGBColor(0xF4, 0xF4, 0xF4), RGBColor(0xD0, 0xD0, 0xD0)   # subtle grey boxes, no colour bars


def take_line(s, text):
    """The one square-bullet take-home line, 6.24 to 6.80 in, as on the grid slides."""
    tb = textbox(s, 0.35, TAKE_TOP, 12.6, TAKE_H, anchor=MSO_ANCHOR.MIDDLE, name="Take-away")
    bullet_para(tb.text_frame.paragraphs[0], text, 20)
    pPr = tb.text_frame.paragraphs[0]._p.get_or_add_pPr()
    pPr.set("marL", "228600")
    pPr.set("indent", "-228600")


def accuracy_slide(s, spec):
    """Four theme cards in a 2 x 2 grid, square-bullet short phrases, then the take-home line."""
    clear(s)
    s.shapes.title.text = spec["title"]
    label(s, 0.3, 1.0, 12.6, 0.42, spec["top"], 20, BLACK, name="Top line")
    xs, ys, w, h = (0.35, 6.75), (1.55, 3.86), 6.25, 2.2
    for k, c in enumerate(spec["cards"]):
        x, y = xs[k % 2], ys[k // 2]
        rect(s, x, y, w, h, TINT, line=EDGE, line_w=0.75, name=f"Card {k + 1}")
        label(s, x + 0.15, y + 0.1, w - 0.3, 0.4, [(c["head"], "b")], 18, BLACK, name=f"Card {k + 1} head")
        tb = textbox(s, x + 0.2, y + 0.55, w - 0.25, h - 0.6, name=f"Card {k + 1} lines")   # bullets inside the card
        for i, runs in enumerate(c["lines"]):
            par = tb.text_frame.paragraphs[0] if i == 0 else tb.text_frame.add_paragraph()
            bullet_para(par, [tuple(r) for r in runs], 15)
            pPr = par._p.get_or_add_pPr()
            pPr.set("marL", "182880")
            pPr.set("indent", "-182880")
    assert ys[-1] + h <= CONTENT_MAX
    take_line(s, spec["take"])
    notes(s, spec["notes"])


HEAD = RGBColor(0xE2, 0xE2, 0xE2)
REC = {"Yes": "adequate", "Not side chains": "marginal", "No": "fails", "Not tested": "not run"}


def cell(c, lines, bold=False, align=PP_ALIGN.CENTER, color=BLACK, fill=None, size=14):
    """One table cell, 14 pt, one paragraph per line."""
    c.vertical_anchor = MSO_ANCHOR.MIDDLE
    c.margin_top = c.margin_bottom = Inches(0.02)
    c.margin_left = c.margin_right = Inches(0.07)
    tf = c.text_frame
    tf.word_wrap = True
    for k, txt in enumerate([lines] if isinstance(lines, str) else lines):
        par = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        par.alignment, par.line_spacing = align, 1.0
        par.space_before = par.space_after = Pt(0)
        add_runs(par, [(txt, "b" if bold else "")], size, color)
    c.fill.solid()
    c.fill.fore_color.rgb = fill or RGBColor(0xFF, 0xFF, 0xFF)


def cost_slide(s, spec):
    """One table: each shortcut, what it saves, the error it makes in three bands, and whether to take it."""
    clear(s)
    s.shapes.title.text = spec["title"]
    label(s, 0.3, 1.0, 12.6, 0.42, spec["top"], 20, BLACK, name="Top line")
    W, y0, hh, rh = [2.65, 2.5, 1.1, 1.15, 1.5, 1.95, 1.75], 1.56, (0.34, 0.54), 0.362
    n, H = len(spec["rows"]) + 2, spec["heads"]
    assert y0 + sum(hh) + rh * len(spec["rows"]) <= CONTENT_MAX, y0 + sum(hh) + rh * len(spec["rows"])
    fr = s.shapes.add_table(n, len(W), Inches(0.35), Inches(y0), Inches(sum(W)), Inches(sum(hh) + rh * (n - 2)))
    fr.name = "Shortcut table"
    T_ = fr.table
    T_.first_row = T_.horz_banding = False
    for j, w in enumerate(W):
        T_.columns[j].width = Inches(w)
    for i in range(n):
        T_.rows[i].height = Inches(hh[i] if i < 2 else rh)
    for i in (0, 1):
        for j in range(len(W)):
            T_.cell(i, j).fill.solid()
            T_.cell(i, j).fill.fore_color.rgb = HEAD
    for j, key in ((0, "name"), (1, "compute")):
        T_.cell(0, j).merge(T_.cell(1, j))
        cell(T_.cell(0, j), H[key], True, PP_ALIGN.LEFT, fill=HEAD)
    T_.cell(0, 2).merge(T_.cell(0, 4))
    cell(T_.cell(0, 2), H["err"], True, fill=HEAD)
    T_.cell(0, 5).merge(T_.cell(0, 6))
    cell(T_.cell(0, 5), H["rec"], True, fill=HEAD)
    for j, txt in enumerate(H["bands"] + H["uses"]):
        cell(T_.cell(1, 2 + j), txt, True, fill=HEAD)
    for i, r in enumerate(spec["rows"], 2):
        band = None if i % 2 else TINT
        cell(T_.cell(i, 0), r["name"], align=PP_ALIGN.LEFT, fill=band)
        cell(T_.cell(i, 1), r["compute"], align=PP_ALIGN.LEFT, fill=band)
        for j, (txt, over) in enumerate(zip(r["err"], r["over"])):
            cell(T_.cell(i, 2 + j), txt, bold=over, fill=band)
        for j, key in ((5, "one"), (6, "avg")):
            f, _, tc = STATUS[REC[r[key].split(",")[0]]]
            cell(T_.cell(i, j), r[key], True, color=tc, fill=f)
    take_line(s, spec["take"])
    notes(s, spec["notes"])


def main():
    shutil.copy(V02, OUT)
    prs = Presentation(OUT)
    keep_slides(prs, {15, 16})
    s_grid, s_acc = prs.slides[0], prs.slides[1]
    grids = [s_grid] + [prs.slides.add_slide(s_grid.slide_layout) for _ in TH["grids"][1:]]
    s_cost = prs.slides.add_slide(s_grid.slide_layout)
    ids = prs.slides._sldIdLst                         # order: grids 10%, 30%, 100%, accuracy, cost
    el = ids[1]
    ids.remove(el)
    ids.insert(len(grids), el)
    for sl, g in zip(grids, TH["grids"]):
        grid_slide(sl, g)
        notes(sl, g["notes"])
    accuracy_slide(s_acc, TH["accuracy"])
    cost_slide(s_cost, TH["cost"])
    notes(s_acc, TH["accuracy"]["notes"])
    notes(s_cost, TH["cost"]["notes"])
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
