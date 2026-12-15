"""Build the hero slides from a copy of the main deck (v05 layout: text at the top or beside the figure,
one take-home line at the bottom).

    /Users/cophus/miniconda3/bin/python3 build_slides.py [v01]

Slides: Example Benchmark: Thicker Lamellae (fig_sweep.png); Noise on a Ribosome and Noise on a Proteasome
(fig_targets_<name>.png, from fig_targets.py); Thickness Sweep (still of hero_sweep.mp4, an alternative to the
first); Beam Effects: Objective Aperture (backup; the forward session's figs/aperture_effect/aperture_backup.png,
copied to hero/fig_aperture.png). Keeps slide 2 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx ("Benchmark: Atomic
Model of a Cell Lamella") only for its layout, retitles it, and adds four more slides with the same layout. Never edits the source deck.
Figures in Talks/2026_CZI_cryoET/hero/. The movie is NOT embedded (python-pptx movies have broken these decks
before): the still sits where the movie goes, and its shape is named "Movie still: replace with hero/hero_sweep.mp4".
Text beside a figure is broken into lines here with the Arial metrics of check_text.py, so no line wraps.
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_hero_vNN.pptx
"""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

from lxml import etree
from PIL import Image, ImageFont
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "hero"
# forward session's figure (read only; copied next to the hero figures at build time)
APERTURE_FIG = Path.home() / "repos/icecore/forward/figs/aperture_effect/aperture_backup.png"
VERSION = next((a for a in sys.argv[1:] if not a.startswith("--")), "v01")
OUT = TALK / f"20261215_CZI_cryoET_hero_{VERSION}.pptx"
BLACK = RGBColor(0, 0, 0)
SLIDE_W, SLIDE_H = 13.333, 7.5
LINE = 0.47                                  # one 20 pt bullet line at 150% spacing


def emu(v):
    return Emu(int(round(v * 914400)))


ARIAL = "/System/Library/Fonts/Supplemental/Arial.ttf"
CONTENT_BOTTOM = 6.12                        # every figure and text box ends above this (deck layout rule)
TAKE_HOME_Y, TAKE_HOME_H = 6.24, 0.56        # one take-home line, bottom 6.80 in; the Stanford logo starts at 6.97 in
TEXT_TOP = 1.0                               # text at the top, under the title


def _para(p, text, size, bullet=False, spacing=150000, before=0):
    p.alignment = PP_ALIGN.LEFT
    pPr = p._p.get_or_add_pPr()
    if bullet:
        pPr.set("marL", "228600")
        pPr.set("indent", "-228600")
    ln = etree.SubElement(pPr, qn("a:lnSpc"))
    etree.SubElement(ln, qn("a:spcPct")).set("val", str(spacing))
    sb = etree.SubElement(pPr, qn("a:spcBef"))
    etree.SubElement(sb, qn("a:spcPts")).set("val", str(int(before * 100)))
    if bullet:
        bf = etree.SubElement(pPr, qn("a:buFont"))
        bf.set("typeface", "Wingdings")
        bf.set("panose", "05000000000000000000")
        bf.set("pitchFamily", "2")
        bf.set("charset", "2")
        etree.SubElement(pPr, qn("a:buChar")).set("char", "\u00a7")
    else:
        etree.SubElement(pPr, qn("a:buNone"))
    r = p.add_run()
    r.text = text
    r.font.name = "Arial"
    r.font.size = Pt(size)
    r.font.color.rgb = BLACK
    r.font.bold = False


def textbox(slide, paras, x, y, w, h, name):
    """paras: (text, size, bullet, spacing, space before in pt), one line each."""
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = MSO_ANCHOR.TOP
    for i, (text, size, bullet, spacing, before) in enumerate(paras):
        _para(tf.paragraphs[0] if i == 0 else tf.add_paragraph(), text, size, bullet, spacing, before)
    tb.name = name
    return tb


def top_text(slide, lines, size=20):
    """Plain lines under the title (no bullets), as in the v05 pieces."""
    textbox(slide, [(t, size, False, 150000, 0) for t in lines], 0.40, TEXT_TOP, 12.6, LINE * len(lines) + 0.04,
            "Top text")
    return TEXT_TOP + LINE * len(lines) + 0.05


def take_home(slide, line):
    textbox(slide, [(line, 20, True, 150000, 0)], 0.35, TAKE_HOME_Y, 12.6, TAKE_HOME_H, "Take-home")


def wrap(text, width_in, size):
    """Greedy line breaks measured with the Arial file (as check_text.py), so no line wraps in PowerPoint."""
    f = ImageFont.truetype(ARIAL, size * 20)
    words, lines, cur = text.split(" "), [], ""   # no-break spaces keep a number with its unit
    for wd in words:
        trial = (cur + " " + wd).strip()
        if f.getlength(trial) / 20 / 72 <= width_in or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = wd
    lines.append(cur)
    return lines


def side_text(slide, sentences, x, y, w, h=None, size=17):
    """Sentences beside a figure, each wrapped to the box by hand, a gap between sentences. The box ends at
    CONTENT_BOTTOM unless h is given; refuses text taller than the box (1.2 em lines at 110%, 12 pt gaps)."""
    h = CONTENT_BOTTOM - y if h is None else h
    assert y + h <= CONTENT_BOTTOM + 1e-6, f"side text ends at {y + h:.2f} in, below {CONTENT_BOTTOM} in"
    paras = []
    for k, s in enumerate(sentences):
        for i, line in enumerate(wrap(s, w - 0.16, size)):
            paras.append((line, size, False, 110000, 12 if (i == 0 and k > 0) else 0))
    need = len(paras) * size * 1.2 * 1.10 / 72 + (len(sentences) - 1) * 12 / 72 + 0.04
    assert need <= h, f"side text needs {need:.2f} in, box is {h:.2f} in"
    textbox(slide, paras, x, y, w, h, "Side text")


def picture(slide, name, x, y, w=None, h=None, shape_name=None):
    w_px, h_px = Image.open(FIGS / name).size
    if w is None:
        w = h * w_px / h_px
    else:
        h = w * h_px / w_px
    pic = slide.shapes.add_picture(str(FIGS / name), emu(x), emu(y), emu(w), emu(h))
    if shape_name:
        pic.name = shape_name
    return w, h


def figure_between(slide, name, y_top, y_bottom=CONTENT_BOTTOM, max_w=12.6, shape_name=None):
    """Largest centred placement between the top text and the take-home line."""
    w_px, h_px = Image.open(FIGS / name).size
    w = min(max_w, (y_bottom - y_top) * w_px / h_px)
    picture(slide, name, (SLIDE_W - w) / 2, y_top, w=w, shape_name=shape_name)


def notes(slide, lines):
    """Speaker notes: short fragments, one per line, no empty lines (rules 1 and 16)."""
    slide.notes_slide.notes_text_frame.text = "\n".join(l for l in lines if l.strip())


FILTER = "20 Å Gaussian filter, for display only"
ZERO_LOSS = "Incident electrons left in the zero-loss image: 91% at 25 nm, 49% at 200 nm, 6% at 800 nm"
# costs from forward/README.md, "HPC times" (one L40S, 32 CPU threads): a full 25 to 800 nm run (all five models,
# one water arrangement) takes 6 min with the water cached and about 14 min with the water made in the run (480 s)
APERTURE_NOTE = ("Aperture in cryoET papers 2021 to 2026 that state it: about 19 at 70 µm, 23 at 100 µm (Klumpe 2021, "
                 "10.7554/eLife.70506; Hou 2023, 10.1038/s41467-023-42072-1); none without one, except with a phase plate")
OPTICS_NOTE = ("Krios C-TWIN (f ≈ 3.5 mm): 70 µm ≈ 10 mrad, 100 µm ≈ 14.3 mrad; simulator defaults: InSilicoTEM 10.6 mrad "
               "(Vulović 2013), Parakeet and abTEM none; see the Objective Aperture slide")


def slide_sweep(s):
    y = top_text(s, [
        "One 100 nm field, lamellae 25 to 800 nm thick; zero-loss filter, 10 mrad aperture",
        "Cost: 14 min per run: 8 min making water (32 CPU threads), 6 min for all five models (one L40S)",
    ])
    figure_between(s, "fig_sweep.png", y, shape_name="Sweep figure")
    take_home(s, ZERO_LOSS)
    notes(s, [
        "Example only, not compared with experiment; 100 nm benchmark cell, bonding-corrected run, water seed 1; 300 kV, 3 µm underfocus at the mid-plane, C_s 2.7 mm",
        "Absorptive multislice: removes the electrons the energy filter rejects; 0.244 Å pixels, 2.5 Å slices; one run gives every thickness, 790 M atoms at 800 nm",
        "Run: one water arrangement, all five models, every thickness to 800 nm (forward's HPC table); filter: without it a 3 e/Å² image shows mostly noise, scores use unfiltered images",
        APERTURE_NOTE,
        OPTICS_NOTE,
    ])


SIDE = [
    "Solvent noise: same proteins, new water arrangement.",
    "Shot noise of one tilt: Poisson noise at 3\u00a0e/Å².",
    "Residual: image minus no-noise image.",
    "Dashed line: outline of the {name}.",
    "Cost: 14\u00a0min per water arrangement, 8\u00a0min of it making water (32\u00a0CPU threads), 6\u00a0min on one L40S.",
]


def slide_target(s, name, fig, home, extra, grey, resid):
    w, h = picture(s, fig, 0.15, TEXT_TOP + 0.02, h=CONTENT_BOTTOM - TEXT_TOP - 0.1, shape_name=f"Noise grid, {name}")
    x = 0.15 + w + 0.15
    side_text(s, [t.format(name=name) for t in SIDE], x, TEXT_TOP + 0.6, SLIDE_W - x - 0.2)
    take_home(s, home)
    notes(s, extra + [
        "Water seeds 1 and 2 of the bonding-corrected run (100 nm benchmark cell), proteins identical; one run gives all six thicknesses",
        "Residual 'solvent noise' holds both water arrangements: twice the solvent noise power of the noise slide",
        f"Absorptive multislice, 300 kV, zero-loss filter, 10 mrad aperture; scales: grey ±{grey} contrast, residual ±{resid} (99.5th percentile, pooled)",
    ])


def slide_ribosome(s):
    slide_target(s, "ribosome", "fig_targets_ribosome.png",
                 "For 20 Å shapes, solvent noise is 4% of the shot noise of one tilt at 25 nm, 17% at 200 nm",
                 ["80S ribosome (PDB 6QZP) centered on the mid-plane",
                  "For 20 Å shapes (16 to 25 Å), solvent noise power over the shot noise power of one tilt: 0.036, 0.067, 0.12, 0.17, 0.19, 0.092 at 25, 50, 100, 200, 400, 800 nm"],
                 "0.48", "0.37")


def slide_proteasome(s):
    slide_target(s, "proteasome", "fig_targets_proteasome.png",
                 "Solvent noise is the same over the proteasome as around it, and grows with lamella thickness",
                 ["20S proteasome (PDB 5LE5) centered on the mid-plane",
                  "Solvent residual rms inside the outline over outside: 0.92 to 1.08, 25 to 800 nm"],
                 "0.49", "0.36")


def slide_movie(s):
    y = top_text(s, [
        f"Same 100 nm field, 25 to 800 nm thick; 10 mrad aperture; {FILTER}",
        "Cost for all 31 thicknesses: 6 min on one L40S, with the water already made",
    ])
    figure_between(s, "hero_sweep_still.png", y, shape_name="Movie still: replace with hero/hero_sweep.mp4")
    take_home(s, ZERO_LOSS)
    notes(s, [
        "Alternative to the thicker lamellae slide; side view to scale, beam from the top; absorptive multislice, 300 kV, zero-loss filter, 3 µm underfocus at the mid-plane",
        "Isolated atoms, before the bonding correction; contrast 5 to 8% lower in the corrected run up to 400 nm",
        "Cost from the mallard log: 382 s wall, water read from disk; 227 s of it on the GPU (multislice 114 s)",
        OPTICS_NOTE,
        "Movie: hero/hero_sweep.mp4, not embedded; insert over the still at the same size",
    ])


APERTURE_SIDE = [
    "L: decay length of the zero-loss image, ⟨I⟩\u00a0=\u00a0exp(−t\u00a0/\u00a0L).",
    "Lower row: image change against 10\u00a0mrad, over the shot noise of one tilt.",
    "Cost: one simulation gives all three apertures (6\u00a0min on one L40S, water already made).",
]


def slide_aperture(s):
    y = top_text(s, [
        "CryoET tilt series: 70 or 100 µm aperture (10 or 14 mrad); none only with a phase plate",
        "No aperture: extra electrons form a flat background that adds to the shot noise of one tilt",
    ])
    shutil.copy2(APERTURE_FIG, FIGS / "fig_aperture.png")
    w, h = picture(s, "fig_aperture.png", 0.30, y, h=CONTENT_BOTTOM - y, shape_name="Aperture figure")
    x = 0.30 + w + 0.25
    side_text(s, APERTURE_SIDE, x, 2.15, SLIDE_W - x - 0.2, h=3.80)
    take_home(s, "Keep the aperture: without it, SNR (power) per tilt drops to 0.84× at 200 nm and 0.50× at 800 nm")
    notes(s, [
        "Why: electrons past 10 mrad carry no 3 to 20 Å signal; they add counts, so the shot noise of one tilt grows; SNR power per tilt scales as ⟨I_10 mrad⟩ / ⟨I⟩: 0.92, 0.84, 0.71, 0.50 at 100, 200, 400, 800 nm",
        "Image change against 10 mrad under 10% of the shot noise of one tilt (largest 0.089, 20 Å, 400 nm), nearly all flat background; L = 280, 300, 370 nm for 10, 14.3 mrad, none",
        "Papers 2021 to 2026 (Krios, energy filter) that state it: about 23 at 100 µm, 19 at 70 µm (Klumpe 2021, 10.7554/eLife.70506; Hou 2023, 10.1038/s41467-023-42072-1); Rice 2018 (10.1016/j.jsb.2018.06.007) used 100 µm",
        "Absorptive multislice of the 100 nm cell, atomic proteins in atomic water, seeds 1 and 2; 300 kV, 3 µm underfocus, C_s 2.7 mm, coherent, so an upper bound; zero-loss filter, 3 e/Å² per tilt; 4096² pixels of 0.244 Å",
        "No aperture: everything up to the 26.5 mrad band limit, electrons past it added back flat; Krios C-TWIN: 70 µm ≈ 10 mrad, 100 µm ≈ 14.3 mrad",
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
    for title in ("Example Benchmark: Noise on a Ribosome", "Example Benchmark: Noise on a Proteasome",
                  "Example Benchmark: Thickness Sweep", "Beam Effects: Objective Aperture"):
        s = prs.slides.add_slide(s1.slide_layout)
        for ph in list(s.placeholders):
            if ph.placeholder_format.type != 1:     # keep the title only
                ph._element.getparent().remove(ph._element)
        s.shapes.title.text = title
        new.append(s)
    slide_sweep(s1)
    slide_ribosome(new[0])
    slide_proteasome(new[1])
    slide_movie(new[2])
    slide_aperture(new[3])
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
