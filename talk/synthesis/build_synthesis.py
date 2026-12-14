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

MARK = {"standin": "†", "seed1": "‡", "estimate": "*"}


# ---------------------------------------------------------------- number formats and status
def fmt_n(x):
    if x < 10:
        return f"{x:.1f}"
    d = int(math.floor(math.log10(x))) - 1
    v = int(round(x / 10 ** d) * 10 ** d)
    return f"{v:,}"


def fmt_t(cell):
    t, flag = cell["t_max20_nm"], cell["t_max20_flag"]
    if flag == ">":
        return f"≥{t:.0f} nm"
    if flag == "<":
        return f"<{t:.0f} nm"
    return f"{t:.0f} nm"


def status20(cell):
    t, flag, nmin = cell["t_max20_nm"], cell["t_max20_flag"], cell["nmax20_min"]
    if flag == ">":
        return "adequate" if nmin >= 3 else "marginal"
    return "marginal" if t >= 200 else "fails"


def status4(n):
    return "adequate" if n >= 1e4 else ("marginal" if n >= 1e2 else "fails")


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
Y0, RH, RG = 2.25, 1.185, 0.09          # first cell y, row pitch, gap
TILE_GAP = 0.05
COLS = [1, 2, 3, 4, 5]
COL_NAME = {1: ["weak phase", "projection"], 2: ["strong phase", "projection"], 3: ["single", "scattering"],
            4: ["multislice"], 5: ["inelastic", "multislice"]}
ROWS = ["a", "b", "c", "d"]
ROW_NAME = {"a": ["coarse-grained", "proteins"], "b": ["atomic proteins,", "continuum water"],
            "c": ["atomic proteins,", "atomic water"], "d": ["atomic motion:", "damage, charging"]}


def cell_xy(row, col):
    i, j = ROWS.index(row), COLS.index(col)
    return X0 + j * CW, Y0 + i * RH, CW - CG, RH - RG


def tile(s, x, y, w, h, status, runs, size, name, bold=True):
    fill_c, line_c, text_c = STATUS[status]
    rect(s, x, y, w, h, fill_c, line=line_c, line_w=1.5, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=f"{name} tile")
    if isinstance(runs, str):
        runs = [(runs, "b" if bold else "")]
    label(s, x, y, w, h, runs, size, text_c, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE, name=f"{name} text")


def grid_slide(s):
    clear(s)
    # axes, as on the v02 slide (red arrows, physics across, sample down)
    line(s, 2.79, 2.11, 2.79, 7.10, ARROW_RED, 4.0, arrow=True, name="Sample axis")
    line(s, 2.79, 2.11, 12.62, 2.11, ARROW_RED, 4.0, arrow=True, name="Physics axis")
    label(s, 6.2, 0.86, 3.0, 0.36, "physics", 20, BLACK, PP_ALIGN.CENTER, name="Physics label")
    cols = G["columns"]
    cprov = MARK["standin"] if G.get("cost_note", {}).get("prov") == "standin" else ""
    for c in COLS:
        x, _, w, _ = cell_xy("a", c)
        label(s, x - 0.05, 1.22, w + 0.1, 0.56, [[n] for n in COL_NAME[c]], 15, BLACK, PP_ALIGN.CENTER,
              MSO_ANCHOR.BOTTOM, name=f"Column {c}")
        if str(c) in cols:
            rel = cols[str(c)]["cost_rel"]
            txt = "cost ×1" if c == 5 else f"cost ×{rel:.2f}" if rel < 0.1 else f"cost ×{rel:.1f}"
            label(s, x, 1.79, w, 0.26, [(txt, ""), (cprov, "u")], 13, INK2, PP_ALIGN.CENTER, name=f"Column {c} cost")
    rc = G.get("row_cost", {})
    for r in ROWS:
        _, y, _, h = cell_xy(r, 1)
        seed_mark = ""
        lines = [[(ROW_NAME[r][0], "")], [(ROW_NAME[r][1], ""), (seed_mark, "u")]]
        label(s, 0.25, y + 0.08, 2.5, 0.62, lines, 16, BLACK, PP_ALIGN.CENTER, MSO_ANCHOR.TOP, name=f"Row {r}")
        if r == "d" and "motion" in G:
            txt = [(f"cost ×{G['motion']['frames_cost']:.1f} per tilt", ""), (MARK["estimate"], "u")]
        elif r in rc and "rel_to_c" in rc[r]:
            txt = [("cost ×1" if r == "c" else f"cost ×{rc[r]['rel_to_c']:.1f}", "")]
        elif r == "a":
            txt = [("cost: running", "")]
        else:
            txt = [("", "")]
        label(s, 0.25, y + 0.72, 2.5, 0.28, txt, 13, INK2, PP_ALIGN.CENTER, name=f"Row {r} cost")

    th = (RH - RG - TILE_GAP) / 2
    cells = G["cells"]
    for r in ("a", "b", "c"):
        for c in COLS:
            x, y, w, h = cell_xy(r, c)
            key = f"{r}{c}"
            cl = cells.get(key)
            nm = f"Cell {key}"
            if cl and cl.get("reference"):
                rect(s, x, y, w, h, None, line=CARDINAL, line_w=3.0, shape=MSO_SHAPE.ROUNDED_RECTANGLE,
                     name=f"{nm} outline")
                label(s, x, y, w, h, [("reference", "b")], 20, CARDINAL, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE,
                      name=f"{nm} text")
                continue
            if cl is None:
                st = "running" if G["rows"].get(r, {}).get("status") == "pending" else "not run"
                tile(s, x, y, w, h, "not run", st, 18, nm, bold=False)
                continue
            tile(s, x, y, w, th, status20(cl), fmt_t(cl), 20, f"{nm} 20A")
            n4 = cl["nmax4"]
            mark = (MARK["seed1"] if "seed1" in cl["prov"] else "") + (MARK["estimate"] if "estimate" in cl["prov"] else "")
            runs = [(("≥" if cl.get("nmax4_bound") else "") + fmt_n(n4), "b"), (mark, "u")]
            tile(s, x, y + th + TILE_GAP, w, th, status4(n4), runs, 20, f"{nm} 4A")

    # row d: closed-form estimates only, one band across the columns
    x, y, _, h = cell_xy("d", 1)
    w = 4 * CW + (CW - CG)
    m = G.get("motion", {})
    if m:
        top = [("20 Å", "b"), ("*", "bu"), (": ", "b"),
               (f"damage and water motion change signal and noise by {100 * (1 - m['damage20']):.0f}%", "")]
        bot = [("4 Å", "b"), ("*", "bu"), (": ", "b"),
               (f"they change them by {100 * (1 - m['damage4']):.0f}% and {100 * (1 - m['water4']):.0f}%; "
                f"{m['tilt_half4_mrad']:.0f} mrad of lamella tilt halves the faces", "")]
        tile(s, x, y, w, th, "not run", top, 16, "Row d 20A")
        tile(s, x, y + th + TILE_GAP, w, th, "not run", bot, 16, "Row d 4A")

    # key: how to read a cell (top left)
    kx, ky, kw, kh = 0.3, 1.02, 0.66, 0.42
    tile(s, kx, ky, kw, kh, "adequate", "20 Å", 13, "Key 20A")
    tile(s, kx, ky + kh + 0.05, kw, kh, "fails", "4 Å", 13, "Key 4A")
    label(s, kx + kw + 0.05, ky, 1.85, kh, [["thickest lamella"], ["for one tomogram"]], 12, INK2,
          PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE, name="Key 20A text")
    label(s, kx + kw + 0.05, ky + kh + 0.05, 1.85, kh,
          [[("N", ""), ("max", "s"), (" at 200 nm", "")], ["for averaging"]], 12, INK2,
          PP_ALIGN.LEFT, MSO_ANCHOR.MIDDLE, name="Key 4A text")

    # legend strip under the grid
    lx, ly = 2.95, 7.12
    for st, word in (("adequate", "adequate"), ("marginal", "marginal"), ("fails", "fails"), ("not run", "not run")):
        f, l, _ = STATUS[st]
        rect(s, lx, ly + 0.04, 0.2, 0.2, f, line=l, line_w=1.25, name=f"Legend {st}")
        label(s, lx + 0.22, ly, 1.0, 0.28, word, 12, INK2, name=f"Legend {st} text")
        lx += 0.22 + 0.11 + 0.0833 * len(word) + 0.1
    marks = []
    if any("seed1" in c.get("prov", []) for c in G["cells"].values()):
        marks.append(("‡", "u"))
        marks.append((" one water seed   ", ""))
    if cprov:
        marks.append(("†", "u"))
        marks.append((" stand-in scene   ", ""))
    marks += [("*", "u"), (" estimate", "")]
    label(s, lx + 0.1, ly, 12.9 - lx - 0.1, 0.28, marks, 12, INK2, name="Legend marks")
    label(s, 9.25, 0.93, 3.65, 0.26, "errors relative to our best model, not experiment", 12, INK2,
          PP_ALIGN.RIGHT, name="Reference note")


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
