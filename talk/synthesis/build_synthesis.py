"""Build the synthesis piece: the Tradeoffs grid and the take-home slide, from a copy of the v02 deck.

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
X0, CW, CG = 2.93, 1.925, 0.09          # first cell x, column pitch, gap
Y0, RH, RG = 2.6, 1.0, 0.08             # first cell y, row pitch, gap
YD, HD = Y0 + 3 * RH, 0.5               # motion row
CHIP_GAP = 0.05
COLS = [1, 2, 3, 4, 5]
COL_NAME = {1: ["weak phase", "projection"], 2: ["strong phase", "projection"], 3: ["single", "scattering"],
            4: ["multislice"], 5: ["inelastic", "multislice"]}
ROWS = ["a", "b", "c"]
ROW_NAME = {"a": ["coarse-grained", "proteins"], "b": ["atomic proteins,", "continuum water"],
            "c": ["atomic proteins,", "atomic water"]}


def cell_xy(row, col):
    i, j = ROWS.index(row), COLS.index(col)
    return X0 + j * CW, Y0 + i * RH, CW - CG, RH - RG


def chip_x(x, w, b):
    cw = (w - 2 * CHIP_GAP) / 3
    return x + BANDS.index(b) * (cw + CHIP_GAP), cw


def tile(s, x, y, w, h, status_, runs, size, name, bold=True):
    fill_c, line_c, text_c = STATUS[status_]
    rect(s, x, y, w, h, fill_c, line=line_c, line_w=1.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"{name} tile")
    if isinstance(runs, str):
        runs = [(runs, "b" if bold else "")]
    label(s, x, y, w, h, runs, size, text_c, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, name=f"{name} text", inset=0.0)


def grid_slide(s):
    clear(s)
    t = G["t_nm"]
    # what the chart shows (top left) and what the colors mean (top right)
    label(s, 0.3, 0.98, 6.2, 0.4,
          [("Error / shot noise of one tilt, ", ""), (f"{t:.0f} nm lamella", "b")], 18, BLACK,
          name="Chart label")
    lx = 6.75
    for st, word in (("adequate", "under 10%: passes"), ("marginal", "10 to 30%"), ("fails", "over 30%")):
        f, l, _ = STATUS[st]
        rect(s, lx, 1.06, 0.26, 0.26, f, line=l, line_w=1.5, name=f"Legend {st}")
        label(s, lx + 0.32, 0.98, 0.112 * len(word) + 0.2, 0.4, word, 16, BLACK, name=f"Legend {st} text")
        lx += 0.32 + 0.112 * len(word) + 0.3

    # axes, as on the v02 slide (red arrows, physics across, sample down)
    ya = Y0 - 0.33
    line(s, 2.79, ya, 2.79, YD + HD + 0.12, ARROW_RED, 4.0, arrow=True, name="Sample axis")
    line(s, 2.79, ya, 12.75, ya, ARROW_RED, 4.0, arrow=True, name="Physics axis")
    cols = G["columns"]
    for c in COLS:
        x, _, w, _ = cell_xy("a", c)
        label(s, x - 0.05, 1.42, w + 0.1, 0.56, [[n] for n in COL_NAME[c]], 16, BLACK, PP_ALIGN.CENTER,
              MSO_ANCHOR.BOTTOM, name=f"Column {c}")
        label(s, x, 1.98, w, 0.3, fmt_s(cols[str(c)]["s"]), 16, INK2, PP_ALIGN.CENTER, name=f"Column {c} time")
        for b in BANDS:
            bx, bw = chip_x(x, w, b)
            label(s, bx, ya + 0.03, bw, 0.27, BAND_LABEL[b], 13, INK2, PP_ALIGN.CENTER, name=f"Column {c} {b}",
                  inset=0.0)
    label(s, 0.2, 1.98, 2.5, 0.3, f"time per {t:.0f} nm image", 14, INK2, PP_ALIGN.RIGHT, name="Image time label")

    rc = G["row_cost"]
    for r in ROWS:
        _, y, _, h = cell_xy(r, 1)
        label(s, 0.2, y + 0.02, 2.5, 0.56, [[n] for n in ROW_NAME[r]], 16, BLACK, PP_ALIGN.CENTER, MSO_ANCHOR.TOP,
              name=f"Row {r}")
        v = rc.get(r)
        txt = (f"25 to 800 nm: {v['wall_s'] / 60:.0f} min" if v and v["clean"] else "not timed alone")
        label(s, 0.2, y + 0.6, 2.5, 0.3, txt, 14, INK2, PP_ALIGN.CENTER, name=f"Row {r} time")

    cells = G["cells"]
    for r in ROWS:
        for c in COLS:
            x, y, w, h = cell_xy(r, c)
            key = f"{r}{c}"
            cl = cells.get(key)
            nm = f"Cell {key}"
            if cl and cl.get("reference"):
                rect(s, x, y, w, h, None, line=CARDINAL, line_w=3.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                     name=f"{nm} outline")
                label(s, x, y, w, h, [[("reference", "b")], [("our best model", "")]], 16, CARDINAL,
                      PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, name=f"{nm} text")
                continue
            if cl is None:
                tile(s, x, y, w, h, "not run", "not run", 18, nm, bold=False)
                continue
            vals = cl["total_t"]
            if all(v < 1e-3 for v in vals.values()):
                tile(s, x, y, w, h, "adequate", [[("under", "")], [("0.01%", "b")]], 18, nm)
                continue
            for b in BANDS:
                bx, bw = chip_x(x, w, b)
                tile(s, bx, y, bw, h, status(vals[b]), fmt_pct(vals[b]), 16, f"{nm} {b}")

    # motion row: not on the benchmark; its cost is known
    x, _, _, _ = cell_xy("a", 1)
    w = 4 * CW + (CW - CG)
    label(s, 0.2, YD + 0.02, 2.5, 0.3, "atomic motion", 16, BLACK, PP_ALIGN.CENTER, name="Row d")
    m = G.get("motion", {})
    txt = ("not run on the benchmark; 10 frames per tilt take "
           f"{m['frames_cost']:.1f} times as long as one static image" if "frames_cost" in m else "not run on the benchmark")
    tile(s, x, YD, w, HD - RG, "not run", [(txt, "")], 16, "Row d")

    # what to take from it
    tb = textbox(s, X0 - 0.05, YD + HD + 0.06, 10.0, 0.45, name="Take-away")
    bullet_para(tb.text_frame.paragraphs[0], "Only multislice with atomic water stays under 10% in all three bands", 20)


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
    elif kind == "optics":            # lens with a beam
        oval(s, x + 0.1 * sz, y + 0.38 * sz, 0.8 * sz, 0.24 * sz, WATER, line=BLUE, line_w=1.0, name="Icon lens")
        line(s, c, y, c, y + sz, BLUE, 1.5, name="Icon axis")


RGB_DARK_PROTEIN = PROTEIN


def takehome_slide(s):
    clear(s)
    s.shapes.title.text = TH["slide_title"]
    msgs = TH["slide"]
    sz, x_icon, x_text, y0, pitch = 0.75, 0.6, 1.75, 1.3, 1.1
    for k, m in enumerate(msgs):
        y = y0 + k * pitch
        icon(s, m["icon"], x_icon, y, sz)
        runs = [(m["lead"], "b")] + [tuple(r) for r in m["runs"]]
        label(s, x_text, y + 0.04, 11.4, 0.64, runs, 24, BLACK, anchor=MSO_ANCHOR.MIDDLE, name=f"Message {k + 1}",
              spacing=1.5)
    if TH["slide_footnote"]:
        label(s, 2.9, 6.98, 10.0, 0.28, [tuple(r) for r in TH["slide_footnote"]], 12, INK2, name="Take-home footnote")


def main():
    shutil.copy(V02, OUT)
    prs = Presentation(OUT)
    keep_slides(prs, {15, 16})
    s_grid, s_th = prs.slides[0], prs.slides[1]
    grid_slide(s_grid)
    takehome_slide(s_th)
    notes(s_grid, TH["notes_grid"])
    notes(s_th, TH["notes_takehome"])
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    main()
