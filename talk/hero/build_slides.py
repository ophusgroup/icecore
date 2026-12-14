"""Build the hero slides (thickness sweep, target zoom, movie still) from a copy of the main deck.

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01] [--alone]   (--alone: zoom has the target-only row)

Keeps slide 2 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx ("Benchmark: Atomic Model of a Cell Lamella") only for
its layout, retitles it, and adds two more slides with the same layout. Never edits the source deck.
Figures from fig_sweep.py, fig_zoom.py and make_movie.py in Talks/2026_CZI_cryoET/hero/.
The movie is NOT embedded (python-pptx movies have broken these decks before): the still sits where the movie
goes, and its shape is named "Movie still: replace with hero/hero_sweep.mp4".
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_hero_vNN.pptx
"""
from __future__ import annotations

import sys
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "hero"
VERSION = next((a for a in sys.argv[1:] if not a.startswith("--")), "v01")
OUT = TALK / f"20261215_CZI_cryoET_hero_{VERSION}.pptx"
BLACK = RGBColor(0, 0, 0)
SLIDE_W, SLIDE_H = 13.333, 7.5
TOP = 1.1                                    # below the title box (0 to 1.0 in)
LINE = 0.47                                  # one 20 pt bullet line at 150% spacing
BOTTOM = 6.92                                # the Stanford logo of the layout starts at 6.97 in


def emu(v):
    return Emu(int(round(v * 914400)))


def bullets(slide, items, y, size=20, x=0.35, w=12.6):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(LINE * len(items) + 0.1))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, text in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = PP_ALIGN.LEFT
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
        r = p.add_run()
        r.text = text
        r.font.name = "Arial"
        r.font.size = Pt(size)
        r.font.color.rgb = BLACK
    tb.name = "Bullets"
    return tb


def figure(slide, name, n_bullets, max_w=12.6, gap=0.12, shape_name=None):
    """Largest placement of a figure between the title and the bullets, centred; returns its bottom."""
    w_px, h_px = Image.open(FIGS / name).size
    avail_h = BOTTOM - TOP - n_bullets * LINE - (gap if n_bullets else 0)
    w = min(max_w, avail_h * w_px / h_px)
    h = w * h_px / w_px
    pic = slide.shapes.add_picture(str(FIGS / name), emu((SLIDE_W - w) / 2), emu(TOP), emu(w), emu(h))
    if shape_name:
        pic.name = shape_name
    return TOP + h


def notes(slide, lines):
    """Speaker notes: short fragments, one per line (Colin's rule for v04: no full sentences, at most five)."""
    slide.notes_slide.notes_text_frame.text = "\n".join(lines)


FILTER = "Gaussian filter, 50% transfer at 20 Å"


def slide_sweep(s):
    b = [
        "One 100 nm field, lamellae 25 to 800 nm thick, inelastic multislice at 300 kV",
        f"Shot noise: Poisson noise of one 3 e/Å² tilt; {FILTER}",
        "Zero-loss electrons inside the 10 mrad aperture: 91% at 25 nm, 49% at 200 nm, 6% at 800 nm",
    ]
    y = figure(s, "fig_sweep.png", len(b), shape_name="Sweep figure")
    bullets(s, b, y + 0.12)
    notes(s, [
        "Example only; simulated, not compared with experiment",
        "cell1000 scene, atomic water seed 1; all lamellae share one mid-plane",
        "0.244 Å pixels, 2.5 Å slices, C_s 2.7 mm, L_in 395 nm; defocus measured from the lamella mid-plane",
        "Poisson draw on 2 Å pixels; one grey scale per row (±99.5th percentile of the contrast)",
        "Whole tilt series typically 100 to 150 e/Å², often about 120; not shown",
    ])


def slide_zoom(s, alone=False):
    b = [
        f"All images without noise (infinite dose); {FILTER}",
        "Model: projected atoms of the target alone; dashed line: its outline in each image",
        "Even without noise, neither target stands out from its neighbors at 25 nm",
    ]
    y = figure(s, "fig_zoom.png", len(b), shape_name="Zoom figure")
    bullets(s, b, y + 0.12)
    notes(s, [
        "80S ribosome (PDB 6QZP) and 20S proteasome (PDB 5LE5), both centered on the mid-plane",
        "Ribosome spans 30 nm along the beam; the 25 nm lamella cuts about 2.5 nm off each side",
        "Cytoplasm 250 mg/mL of macromolecules; neighbors overlap each target in projection",
        "3 µm underfocus: contrast transfer below 0.2 for features above about 100 Å; 5 µm looked the same",
        "Models scored by error power over shot noise of one tilt, not by eye",
    ] + (["Alone in ice: target-only run, same optics and filter"] if alone else []))


def slide_movie(s):
    b = [f"Left no noise, right shot noise of one 3 e/Å² tilt; {FILTER}"]
    y = figure(s, "hero_sweep_still.png", len(b), max_w=12.6,
               shape_name="Movie still: replace with hero/hero_sweep.mp4")
    bullets(s, b, y + 0.12)
    notes(s, [
        "Alternative to the thicker lamellae slide; same field and settings",
        "Side view to scale, beam from the top; field 100 nm wide",
        "Defocus measured from the lamella mid-plane",
        "Movie: hero/hero_sweep.mp4, not embedded; insert over the still at the same size",
    ])


def main():
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i != 2:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s1 = prs.slides[0]
    s1.shapes.title.text = "Example Benchmark: Thicker Lamellae"
    new = []
    for title in ("Example Benchmark: Mid-Plane Targets", "Example Benchmark: Thickness Sweep"):
        s = prs.slides.add_slide(s1.slide_layout)
        for ph in list(s.placeholders):
            if ph.placeholder_format.type != 1:     # keep the title only
                ph._element.getparent().remove(ph._element)
        s.shapes.title.text = title
        new.append(s)
    slide_sweep(s1)
    slide_zoom(new[0], alone="--alone" in sys.argv)
    slide_movie(new[1])
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
