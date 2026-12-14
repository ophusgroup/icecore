"""Build the motion and charging slides from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Keeps slides 11 ("Sample: Beam Induced Motion and Charging"), 26 ("Sample: Charging") and 28
("Detection: Dose Fractionation") of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (titles only) and adds
native-shape sketches, figures from fig_*.py, lines of facts under the title, one take-home line at the
bottom with Colin's square bullet, as on the other slides (talk/deck/FEEDBACK.md rule 11) and short speaker notes.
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
