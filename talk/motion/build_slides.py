"""Build the motion and charging slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 11 ("Sample: Beam Induced Motion and Charging"), 26 ("Sample: Charging") and 28
("Detection: Dose Fractionation") of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only) and adds
native-shape sketches, figures from fig_*.py, a table of magnitudes, short text and speaker notes.
Never edits the source deck. Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_motion_vNN.pptx
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN

from pptx_helpers import (BLACK, BLUE, DARK, GREY, INK2, ORANGE, PROTEIN, RED, RULE, SLAB, SLAB_LINE, add_runs,
                          arrow, blob, bullets, label, line, notes, picture, poly, rect, rotate)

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
    oy = y0 - 1.95  # the protein and arrows below are drawn for y0 = 1.95
    rect(s, bx0, 1.12, bx1, y0, BLUE, 0.22)
    label(s, bx1 + 0.1, 1.17, 1.2, 0.4, "300 kV", 16, INK2)
    rect(s, x0, y0, x1, y1, SLAB, None, SLAB_LINE, line_w=1.25)
    line(s, x0 + 0.08, cy, x1 - 0.08, cy, SLAB_LINE, 1.0, dash=True)
    if motion:
        # moved state: the plate tilted by a (much exaggerated) angle about its centre
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        poly(s, rotate(corners, cx, cy, 3.0), None, None, ORANGE, 1.75, dash=True)
        # shear: faces move in opposite directions, the mid-plane stays
        arrow(s, cx - 0.05, y0 + 0.42, cx + 0.45, y0 + 0.42, ORANGE, 2.25)
        arrow(s, cx + 0.05, y1 - 0.25, cx - 0.45, y1 - 0.25, ORANGE, 2.25)
        # a protein with damage (short random steps) and water with diffusion (short random steps)
        poly(s, blob(1.45, 2.55 + oy, 0.36), PROTEIN, None, ORANGE, 1.25)
        for (ax, ay, dx, dy) in ((1.3, 2.45, 0.16, -0.08), (1.55, 2.62, -0.05, 0.17), (1.62, 2.42, 0.17, 0.05),
                                 (1.3, 2.7, -0.15, 0.06)):
            arrow(s, ax, ay + oy, ax + dx, ay + oy + dy, DARK, 1.5)
        for (ax, ay, dx, dy) in ((3.75, 3.25, 0.17, 0.05), (4.1, 3.45, -0.07, 0.16), (4.4, 3.2, 0.14, -0.1),
                                 (3.9, 3.62, -0.16, -0.04), (4.55, 3.55, 0.06, 0.16), (1.2, 3.45, 0.15, 0.08),
                                 (1.65, 3.3, -0.12, 0.12), (2.0, 3.6, 0.16, -0.06)):
            arrow(s, ax, ay + oy, ax + dx, ay + oy + dy, BLUE, 1.5)
    if charge:
        n = 6
        for k in range(n):
            xx = bx0 + (k + 0.5) * (bx1 - bx0) / n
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
def runs_of(v):
    return v if isinstance(v, str) else [tuple(r) for r in v]


def mag_table(s, x=5.45, y=1.15, col_w=(1.05, 3.45, 3.05), head_h=0.42, row_h=0.74):
    """Magnitude table: term | measured over its source (grey) | effect over what it is (grey)."""
    W = sum(col_w)
    xs = [x, x + col_w[0], x + col_w[0] + col_w[1]]
    for j, h in enumerate(MAG["table_header"]):
        label(s, xs[j], y, col_w[j], head_h, [(h, "b")], 14, DARK, anchor=MSO_ANCHOR.MIDDLE)
    line(s, x, y + head_h, x + W, y + head_h, DARK, 1.25)
    for i, r in enumerate(MAG["table_rows"]):
        yy = y + head_h + i * row_h
        label(s, xs[0], yy, col_w[0], row_h, [(r["term"], "b")], 14, BLACK, anchor=MSO_ANCHOR.MIDDLE)
        for j, (top, sub) in ((1, (r["measured"], r["source"])), (2, (r["effect"], r["effect_note"]))):
            tb = label(s, xs[j], yy, col_w[j], row_h, runs_of(top), 14, BLACK, anchor=MSO_ANCHOR.MIDDLE)
            add_runs(tb.text_frame.add_paragraph(), sub, 12, INK2)
        if i < len(MAG["table_rows"]) - 1:
            line(s, x, yy + row_h, x + W, yy + row_h, RULE, 0.75)


def slide_motion(s):
    lamella_sketch(s, y0=1.62, y1=3.45)
    kinds = [("dash", ORANGE), ("arrow", DARK), ("arrow", BLUE), ("plus", RED)]
    legend(s, 0.55, 3.66, [(k, c, t) for (k, c), t in zip(kinds, MAG["legend"])])
    mag_table(s)
    bullets(s, MAG["main_bullets"], y=5.25)
    notes(s, MAG["main_notes"])


def slide_charging(s):
    lamella_sketch(s, motion=False)
    # parabolic phase of a charged disk, drawn under the lamella
    import math
    cx, base = 2.8, 4.25
    pts = [(cx + u, base + 0.55 * (u / 1.6) ** 2) for u in [i / 20 * 1.6 for i in range(-20, 21)]]
    poly(s, pts, None, None, RED, 2.25, close=False)
    label(s, 4.55, 4.2, 2.0, 0.4, [("φ", "i"), ("(", ""), ("r", "i"), (") = φ", ""), ("0", "s"), (" − ", ""),
                                   ("c r", "i"), ("2", "u")], 18)
    label(s, 0.55, 5.0, 5.5, 0.4, [("Lens of focal length ", ""), ("f", "i"), (" = π / (λ", ""), ("c", "i"),
                                   ("), ", ""), ("c", "i"), (" = σ", ""), ("s", "i"), (" / 4ε", ""), ("0", "s")], 16, INK2)
    picture(s, FIGS / "fig_charging.png")
    bullets(s, MAG["charging_bullets"])
    notes(s, MAG["charging_notes"])


def frame_loop(s):
    """Schematic of the frame loop: one pass through the scene, one wave per frame."""
    bw, bh = 1.95, 0.5
    xs, y = 0.5, 1.25
    boxes = [("Scene slab, streamed once", GREY), ("Move atoms for frame k", ORANGE),
             ("Slice potentials", BLUE), ("Multislice wave k", BLUE)]
    for i, (txt, col) in enumerate(boxes):
        yy = y + i * 0.78
        rect(s, xs, yy, xs + bw + 1.0, yy + bh, col, 0.18, col, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.25)
        label(s, xs, yy, bw + 1.0, bh, txt, 16, BLACK, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i:
            arrow(s, xs + 1.475, yy - 0.28, xs + 1.475, yy - 0.02, DARK, 1.5)
    # loop back from wave k to "move atoms" for the next frame
    yk = y + 3 * 0.78 + bh / 2
    ym = y + 0.78 + bh / 2
    line(s, xs + bw + 1.0, yk, xs + bw + 1.35, yk, DARK, 1.5)
    line(s, xs + bw + 1.35, yk, xs + bw + 1.35, ym, DARK, 1.5)
    arrow(s, xs + bw + 1.35, ym, xs + bw + 1.02, ym, DARK, 1.5)
    label(s, xs + bw + 1.42, 0.5 * (ym + yk) - 0.2, 1.3, 0.4, "next frame", 16, INK2)
    # after the last slab: images and sums
    y2 = y + 4 * 0.78 + 0.1
    arrow(s, xs + 1.475, y2 - 0.38, xs + 1.475, y2 - 0.02, DARK, 1.5)
    rect(s, xs, y2, xs + bw + 1.0, y2 + bh, GREY, 0.12, GREY, shape=MSO_SHAPE.ROUNDED_RECTANGLE, line_w=1.25)
    label(s, xs, y2, bw + 1.0, bh, "Sum frames, aligned or not", 16, BLACK, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    label(s, xs, y2 + 0.6, 5.6, 0.4, "Compare: static image × damage envelope", 16, INK2)


def slide_fractionation(s):
    frame_loop(s)
    picture(s, FIGS / "fig_cost.png", y=1.2, h=3.95)
    bullets(s, MAG["fraction_bullets"])
    notes(s, MAG["fraction_notes"])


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
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
