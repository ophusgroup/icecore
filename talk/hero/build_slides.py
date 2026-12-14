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
TAKE_HOME_Y = 6.12                           # one take-home line at the bottom (as the beam piece)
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
    textbox(slide, [(t, size, False, 150000, 0) for t in lines], 0.40, TEXT_TOP, 12.6, LINE * len(lines) + 0.1,
            "Top text")
    return TEXT_TOP + LINE * len(lines) + 0.05


def take_home(slide, line):
    textbox(slide, [(line, 20, True, 150000, 0)], 0.35, TAKE_HOME_Y, 12.6, 0.57, "Take-home")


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


def side_text(slide, sentences, x, y, w, size=17):
    """Sentences beside a figure, each wrapped to the box by hand, a gap between sentences."""
    paras = []
    for k, s in enumerate(sentences):
        for i, line in enumerate(wrap(s, w - 0.16, size)):
            paras.append((line, size, False, 110000, 12 if (i == 0 and k > 0) else 0))
    textbox(slide, paras, x, y, w, 5.0, "Side text")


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


def figure_between(slide, name, y_top, y_bottom=TAKE_HOME_Y - 0.06, max_w=12.6, shape_name=None):
    """Largest centred placement between the top text and the take-home line."""
    w_px, h_px = Image.open(FIGS / name).size
    w = min(max_w, (y_bottom - y_top) * w_px / h_px)
    picture(slide, name, (SLIDE_W - w) / 2, y_top, w=w, shape_name=shape_name)


def notes(slide, lines):
    """Speaker notes: short fragments, one per line, no empty lines (rules 1 and 16)."""
    slide.notes_slide.notes_text_frame.text = "\n".join(l for l in lines if l.strip())


FILTER = "20 Å Gaussian filter, for display only"
ZERO_LOSS = "Zero-loss electrons inside the 10 mrad aperture: 91% at 25 nm, 49% at 200 nm, 6% at 800 nm"
APERTURE = "10 mrad objective aperture (70 µm on a Krios); cryoET mostly uses 70 or 100 µm"
# one pass: one water arrangement, one multislice run to 800 nm keeping every thickness (cost.json of cell1000m_rowc:
# 795 and 828 s wall per seed on mallard; 188 s of it timed GPU steps, the rest making the water on the CPU)
COST = "13 min per pass on one L40S (10 min making the water on 32 CPU threads, 3 min on the GPU)"
PASS_NOTE = ("Pass: one water arrangement, one multislice run to 800 nm keeping every thickness, 790 M atoms at 800 nm; "
             "filter: without it a 3 e/Å² image shows mostly noise, scores use unfiltered images")
APERTURE_NOTE = ("CryoET papers 2021 to 2026 that state it: about 23 at 100 µm, 19 at 70 µm (Klumpe 2021, 10.7554/eLife.70506; "
                 "Hou 2023, 10.1038/s41467-023-42072-1); none without one, except with a phase plate")
OPTICS_NOTE = ("Krios C-TWIN (f ≈ 3.5 mm): 70 µm ≈ 10 mrad, 100 µm ≈ 14.3 mrad; simulator defaults: InSilicoTEM 10.6 mrad "
               "(Vulović 2013), Parakeet and abTEM none; backup slide: Objective Aperture")


def slide_sweep(s):
    y = top_text(s, [
        "One 100 nm field, lamellae 25 to 800 nm thick; multislice at 300 kV, zero-loss energy filter",
        APERTURE,
        f"Cost: {COST}",
    ])
    figure_between(s, "fig_sweep.png", y, shape_name="Sweep figure")
    take_home(s, ZERO_LOSS)
    notes(s, [
        "Example only, not compared with experiment; 100 nm benchmark cell, water seed 1; defocus from the mid-plane",
        "Absorptive multislice (removes the electrons the energy filter rejects), 0.244 Å pixels, 2.5 Å slices, C_s 2.7 mm",
        PASS_NOTE,
        APERTURE_NOTE,
        OPTICS_NOTE,
    ])


SIDE = [
    "Solvent noise: the same proteins in a new random arrangement of the water.",
    "Shot noise of one tilt: Poisson noise at 3\u00a0e/Å².",
    "Residual: each image minus the no-noise image. Dashed line: outline of the {name}.",
    FILTER + ".",
    "Cost: 13\u00a0min per pass (one water arrangement) on one L40S: 10\u00a0min making the water on 32\u00a0CPU threads, 3\u00a0min on the GPU.",
]


def slide_target(s, name, fig, home, extra):
    w, h = picture(s, fig, 0.15, TEXT_TOP + 0.02, h=TAKE_HOME_Y - TEXT_TOP - 0.1, shape_name=f"Noise grid, {name}")
    x = 0.15 + w + 0.15
    side_text(s, [t.format(name=name) for t in SIDE], x, TEXT_TOP + 0.1, SLIDE_W - x - 0.2)
    take_home(s, home)
    notes(s, extra + [
        "Water seeds 1 and 2 of one run (100 nm benchmark cell, mallard), proteins identical; pass: one water arrangement, all six thicknesses",
        "Residual 'solvent noise' holds both water arrangements: twice the solvent noise power of the noise slide",
        "Scales: grey ±0.50 contrast, residual ±0.36 (99.5th percentile, pooled); defocus from the mid-plane",
    ])


def slide_ribosome(s):
    slide_target(s, "ribosome", "fig_targets_ribosome.png",
                 "20 Å shape band: solvent noise is 4% of the shot noise of one tilt at 25 nm, 20% at 200 to 400 nm",
                 ["80S ribosome (PDB 6QZP) centered on the mid-plane",
                  "20 Å shape band, solvent noise power over the shot noise power of one tilt: 0.04, 0.08, 0.14, 0.20, 0.21, 0.10 (25 to 800 nm)"])


def slide_proteasome(s):
    slide_target(s, "proteasome", "fig_targets_proteasome.png",
                 "Solvent noise is the same over the proteasome as around it, and grows with lamella thickness",
                 ["20S proteasome (PDB 5LE5) centered on the mid-plane",
                  "Solvent residual rms inside the outline over outside: 0.92 to 1.08, 25 to 800 nm"])


def slide_movie(s):
    y = top_text(s, [
        f"Left no noise, right shot noise of one tilt (3 e/Å²); {FILTER}",
        APERTURE,
        "Cost: 6 min per pass on one L40S for 31 thicknesses, with the water already made",
    ])
    figure_between(s, "hero_sweep_still.png", y, shape_name="Movie still: replace with hero/hero_sweep.mp4")
    take_home(s, ZERO_LOSS)
    notes(s, [
        "Alternative to the thicker lamellae slide; same field and settings",
        "31 thicknesses, 25 to 800 nm; side view to scale, beam from the top; field 100 nm wide",
        "Defocus from the mid-plane; pass: 382 s wall on mallard, water read from disk; 227 s of it timed GPU steps (multislice 114 s)",
        OPTICS_NOTE,
        "Movie: hero/hero_sweep.mp4, not embedded; insert over the still at the same size",
    ])


APERTURE_SIDE = [
    "Absorptive multislice of the 100\u00a0nm cell, atomic proteins in atomic water; 300\u00a0kV, 3\u00a0µm underfocus, "
    "Cs\u00a02.7\u00a0mm, coherent; zero-loss filter, 3\u00a0e/Å² per tilt.",
    "L: decay length of the zero-loss image, ⟨I⟩\u00a0=\u00a0exp(−t\u00a0/\u00a0L).",
    "No aperture: everything up to the 26.5\u00a0mrad band limit, electrons scattered past it added back as a flat background.",
    "Lower row: each image minus the 10\u00a0mrad image, over the shot noise of one tilt; not compared with experiment.",
    "Cost: one simulation for all three apertures, 350\u00a0s per seed on one L40S with the water already made; "
    "re-imaging 0.5\u00a0s per image on an M3\u00a0Max CPU.",
]


def slide_aperture(s):
    y = top_text(s, [
        "CryoET tilt series: 70 or 100 µm objective aperture (10 or 14 mrad); none only with a phase plate",
        "No aperture: high-angle electrons add a flat background; L = 280, 300, 370 nm for 10, 14 mrad, none",
    ])
    shutil.copy2(APERTURE_FIG, FIGS / "fig_aperture.png")
    w, h = picture(s, "fig_aperture.png", 0.30, y, h=TAKE_HOME_Y - 0.02 - y, shape_name="Aperture figure")
    x = 0.30 + w + 0.25
    side_text(s, APERTURE_SIDE, x, y + 0.05, SLIDE_W - x - 0.2)
    take_home(s, "No aperture: SNR per tilt 0.84× at 200 nm, image change under 10% of the shot noise of one tilt")
    notes(s, [
        "CryoET on a Krios with energy filter, 2021 to 2026 papers that state it: about 23 at 100 µm, 19 at 70 µm; most do not state it; "
        "70 µm: Klumpe 2021 (10.7554/eLife.70506); 100 µm: Hou 2023 (10.1038/s41467-023-42072-1), eBIC and NCCAT SOPs",
        "No aperture only with a Volta phase plate in its place; single particle without one only at atomic resolution (Nakane 2020, 10.1038/s41586-020-2829-0)",
        "Rice 2018 (10.1016/j.jsb.2018.06.007): every Krios image at 100 µm; L = 322 nm with a 20 eV slit; ice L_in = 395 nm with 15 eV",
        "Coherent imaging, so the differences are an upper bound; errors relative to the 10 mrad image, not to experiment",
        "Water seeds 1 and 2 of the 100 nm benchmark cell; 4096² pixels of 0.2441 Å; Krios C-TWIN: 70 µm ≈ 10 mrad, 100 µm ≈ 14.3 mrad",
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
