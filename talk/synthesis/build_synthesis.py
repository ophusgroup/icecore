"""Build the synthesis piece from a copy of the v02 deck: the Tradeoffs grid at 10% and at 100% of the shot noise
of one tilt, then the two take-home slides (Accuracy, Computational Cost).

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
from pptx.util import Pt

from pptx_helpers import (ARROW_RED, BLACK, BLUE, CARDINAL, GREY, INK2, PROTEIN, STATUS, WATER, bullet_para, label,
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
BAND_LABEL = {"20A": "20 Å", "7A": "7 Å", "3A": "3 Å"}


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
X0, CW, CG = 3.12, 1.96, 0.08           # first cell x, column pitch, gap
Y0, RH, RG, BG = 2.60, 0.32, 0.03, 0.10  # first row y, row height, gap in a block, gap between blocks
DY = 0.18                               # header rows shifted down to make room for the legend row
COLS = [1, 2, 3, 4, 5]
COL_NAME = {1: ["weak phase", "projection"], 2: ["strong phase", "projection"], 3: ["single", "scattering"],
            4: ["multislice"], 5: ["absorptive", "multislice"]}
ROWS = ["a", "b", "c"]
ROW_NAME = {"a": ["coarse-grained", "proteins,", "continuum water"], "b": ["atomic proteins,", "continuum water"],
            "c": ["atomic proteins,", "atomic water"]}
T_GOOD = 200.0                          # nm: green if the cell passes at this thickness


def block_y(row):
    i = ROWS.index(row)
    return Y0 + i * (3 * RH + 2 * RG + BG)


def cell_xy(row, col, band):
    return (X0 + COLS.index(col) * CW, block_y(row) + BANDS.index(band) * (RH + RG), CW - CG, RH)


def tmax_text(v, full=False):
    t, f = (v["t_full"], v["flag_full"]) if full else (v["t"], v["flag"])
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


def grid_slide(s, full=False, title=None):
    """full=False: pass line at 10% of the shot noise of one tilt; full=True: at 100% (grid.json t_max_1x_nm)."""
    clear(s)
    if title:
        s.shapes.title.text = title
    # what the chart shows (top left) and what the colors mean (top right)
    cut = "100%" if full else "10%"
    label(s, 0.3, 0.98, 12.6, 0.4, f"Thickness up to which the error stays under {cut} of the shot noise of one tilt", 18,
          BLACK, name="Chart label")
    items = (("adequate", f"passes at {T_GOOD:.0f} nm"), ("marginal", "passes only thinner"),
             ("fails", "fails even at 25 nm"))
    lx = 0.34
    for st, word in items:
        ww = 0.11 * len(word) + 0.3
        f, l, _ = STATUS[st]
        rect(s, lx, 1.42, 0.22, 0.22, f, line=l, line_w=1.25, name=f"Legend {st}")
        label(s, lx + 0.27, 1.33, ww, 0.4, word, 16, BLACK, name=f"Legend {st} text")
        lx += 0.27 + ww + 0.25

    # axes, as on the v02 slide (red arrows, physics across, sample down)
    ya = Y0 - 0.1
    y_end = block_y("c") + 3 * RH + 2 * RG
    line(s, X0 - 0.62, ya, X0 - 0.62, y_end + 0.12, ARROW_RED, 4.0, arrow=True, name="Sample axis")
    line(s, X0 - 0.62, ya, 12.95, ya, ARROW_RED, 4.0, arrow=True, name="Physics axis")
    cols = G["columns"]
    for c in COLS:
        x = X0 + COLS.index(c) * CW
        w = CW - CG
        label(s, x - 0.05, 1.42 + DY, w + 0.1, 0.56, [[n] for n in COL_NAME[c]], 16, BLACK, PP_ALIGN.CENTER,
              MSO_ANCHOR.BOTTOM, name=f"Column {c}")
        label(s, x, 1.97 + DY, w, 0.28, fmt_s(cols[str(c)]["s"]), 15, INK2, PP_ALIGN.CENTER,
              name=f"Column {c} time")
    label(s, 0.2, 1.97 + DY, 2.25, 0.28, f"time per {G['t_nm']:.0f} nm image", 14, INK2, PP_ALIGN.RIGHT,
          name="Image time label")

    rc = G["row_cost"]
    T10 = G["tmax10"]
    for r in ROWS:
        yb = block_y(r)
        hb = 3 * RH + 2 * RG
        v = rc.get(r)
        when = f"run: {v['wall_s']:.0f} s" if v and v["clean"] else "run: not timed alone"
        label(s, 0.15, yb, 2.2, hb, [[n] for n in ROW_NAME[r]] + [[(when, "")]], 14, BLACK, PP_ALIGN.CENTER,
              MSO_ANCHOR.MIDDLE, name=f"Row {r}")
        # recolor the time line grey
        for run in s.shapes[-1].text_frame.paragraphs[-1].runs:
            run.font.color.rgb = INK2
            run.font.size = Pt(13)
        for b in BANDS:
            _, y, _, h = cell_xy(r, 1, b)
            label(s, X0 - 0.58, y, 0.52, h, BAND_LABEL[b], 14, INK2, PP_ALIGN.RIGHT, MSO_ANCHOR.MIDDLE,
                  name=f"Row {r} {b}", inset=0.0)
        for c in COLS:
            key = f"{r}{c}"
            nm = f"Cell {key}"
            if r == "c" and c == 5:
                x, y, w, _ = cell_xy(r, c, "20A")
                rect(s, x, y, w, hb, None, line=CARDINAL, line_w=3.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                     name=f"{nm} outline")
                label(s, x, y, w, hb, [[("reference", "b")], [("best model", "")]], 16, CARDINAL,
                      PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, name=f"{nm} text")
                continue
            for b in BANDS:
                x, y, w, h = cell_xy(r, c, b)
                if key not in T10:
                    tile(s, x, y, w, h, "not run", "not run", 15, f"{nm} {b}", bold=False)
                    continue
                txt, st = tmax_text(T10[key][b], full)
                tile(s, x, y, w, h, st, txt, 16, f"{nm} {b}")

    # motion: not on the benchmark; its cost is known
    m = G.get("motion", {})
    ym = y_end + 0.08
    txt = "atomic motion (damage, charging): not run on the benchmark"
    if "frames_cost" in m:
        txt += f"; 10 frames per tilt take {m['frames_cost']:.1f} times as long"
    tile(s, X0, ym, 4 * CW + CW - CG, 0.28, "not run", [(txt, "")], 13, "Row d")

    # what to take from it
    tb = textbox(s, 0.35, 6.35, 12.6, 0.5, name="Take-away")      # bottom-line position of the other slides
    rest = [v["t"] for k_, c_ in T10.items() if k_ not in ("c4", "c5") for v in c_.values() if v["flag"] == ""]
    take = TH["take_100"] if full else \
        f"Only multislice with atomic water passes at 800 nm; the rest fail by {max(rest):.0f} nm"
    bullet_para(tb.text_frame.paragraphs[0], take, 20)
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
    elif kind == "optics":            # lens with a beam
        oval(s, x + 0.1 * sz, y + 0.38 * sz, 0.8 * sz, 0.24 * sz, WATER, line=BLUE, line_w=1.0, name="Icon lens")
        line(s, c, y, c, y + sz, BLUE, 1.5, name="Icon axis")


RGB_DARK_PROTEIN = PROTEIN


def takehome_slide(s, spec):
    """One take-home slide: a top line that says what everything is compared with, then one line per message."""
    clear(s)
    s.shapes.title.text = spec["title"]
    label(s, 0.3, 1.0, 12.6, 0.42, spec["top"], 20, BLACK, name="Top line")
    sz, x_icon, x_text, y0, pitch = 0.75, 0.6, 1.75, 1.75, 1.05
    for k, m in enumerate(spec["msgs"]):
        y = y0 + k * pitch
        icon(s, m["icon"], x_icon, y, sz)
        runs = [(m["lead"], "b"), (m["text"], "")]
        label(s, x_text, y + 0.04, 11.4, 0.64, runs, 24, BLACK, anchor=MSO_ANCHOR.MIDDLE, name=f"Message {k + 1}",
              spacing=1.5)


def main():
    shutil.copy(V02, OUT)
    prs = Presentation(OUT)
    keep_slides(prs, {15, 16})
    s_grid, s_acc = prs.slides[0], prs.slides[1]
    s_full = prs.slides.add_slide(s_grid.slide_layout)
    s_cost = prs.slides.add_slide(s_grid.slide_layout)
    ids = prs.slides._sldIdLst                         # order: grid 10%, grid 100%, accuracy, cost
    el = ids[2]
    ids.remove(el)
    ids.insert(1, el)
    grid_slide(s_grid)
    grid_slide(s_full, full=True, title=TH["title_100"])
    takehome_slide(s_acc, TH["accuracy"])
    takehome_slide(s_cost, TH["cost"])
    notes(s_grid, TH["notes_grid"])
    notes(s_full, TH["notes_grid100"])
    notes(s_acc, TH["accuracy"]["notes"])
    notes(s_cost, TH["cost"]["notes"])
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
