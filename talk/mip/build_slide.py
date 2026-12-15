"""Build the mean inner potential slide from a copy of the main deck, so theme and layout match.

    /Users/cophus/miniconda3/bin/python3 build_slide.py v03

Keeps slide 3 of 20261215_CZI_cryoET_DigitalTwin_v02.pptx (title only), retitles it, adds the figure from
fig_mip.py, text at the top, one take-home line at the bottom and speaker notes. Never edits the source deck.
Output: Talks/2026_CZI_cryoET/20261215_CZI_cryoET_mip_<version>.pptx
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = TALK / "20261215_CZI_cryoET_DigitalTwin_v02.pptx"
FIGS = TALK / "mip"
VERSION = sys.argv[1] if len(sys.argv) > 1 else "v03"
OUT = TALK / f"20261215_CZI_cryoET_mip_{VERSION}.pptx"
TITLE = "Sample: Mean Inner Potential of Ice"

BLACK = RGBColor(0, 0, 0)

# Text at the top (plain sentences, no bullets) and one take-home line at the bottom (FEEDBACK.md rules 11 and 12)
TOP = [
    "Mean inner potential: average electrostatic potential of a material; sets the phase shift per unit thickness",
    "Vitreous ice: we use 4.22 ± 0.18 V (liquid water scaled to 0.94 g/cm³); one value found, 3.5 ± 1.2 V (1998)",
]
TAKE_HOME = "One ice value (1998), none found for protein: measure both by holography at known thickness"

NOTES = [
    "Phase through 100 nm of ice at 300 kV: 2.76 rad at 4.22 V, 2.99 rad at 4.59 V (isolated atoms); interaction "
    "constant 0.653 mrad/(V Å) from the relativistic wavelength and mass (Kirkland, Advanced Computing in Electron "
    "Microscopy)",
    "Ice: liquid water 4.48 ± 0.19 V × 0.94/0.997 = 4.22 ± 0.18 V, or ±0.20 V with the density error; Yesibolati et "
    "al. (PRL 124, 065502, 2020) is the only study with known thickness (fabricated nanochannels, 25 °C); vitreous ice "
    "0.94 ± 0.02 g/cm³ (Mishima et al., Nature 314, 76, 1985); the calculation with core electrons agrees, 4.32 ± 0.20 V "
    "at 1 g/cm³ (Remsing et al., JPCL 5, 2767, 2014)",
    "1998: latex spheres in vitrified ice gave 3.5 ± 1.2 V for ice and 8.5 ± 0.7 V for polystyrene (Harscher and "
    "Lichte, Proc. ICEM-14, vol. 1, p. 553, 1998, as quoted in Dunin-Borkowski et al., Springer Handbook of Microscopy, "
    "p. 767, 2019); polystyrene measures 6.48 ± 0.24 V at 5 K (Lu et al., Ultramicroscopy 285, 114409, 2026), so the "
    "1998 scale is uncertain; density explains 0.26 V of the 0.98 V gap to liquid water, and 3.5 V from density alone "
    "would need 0.78 g/cm³",
    "No ice value found since 1998 (holography, phase plates, cryo ptychography, RHEED, calculations); not read in full: "
    "Karim et al., J. Struct. Biol. 217, 108169, 2025; Sendgikoski, PhD thesis, U. Maryland, 2022",
    "Calculations without core electrons or at low density give 3.4 to 3.9 V at 1 g/cm³ (Kathmann et al., JPCB 115, "
    "4369, 2011; Leung, JPCL 1, 496, 2010; Sellner and Kathmann, JCP 141, 18C534, 2014; Pham et al., PRB 89, 060202, "
    "2014); 3.5 V is still used in some simulations (Hettler and Arenal, Ultramicroscopy, 2021, "
    "doi:10.1016/j.ultramic.2021.113319)",
    "Protein (next slide, bonding): no measurement found; we use the water ratio, 0.92 ± 0.04 of isolated atoms, "
    "the top of the 0.70 to 0.92 range of other bonded solids (Lu et al. 2026; Wanner et al., Ultramicroscopy 106, 341, "
    "2006; Lunt et al., PRL 102, 065504, 2009; Gruza et al., Acta Cryst. A76, 92, 2020; Kruse et al., Ultramicroscopy "
    "106, 105, 2006); protein minus ice is then 3.09 V, ±10%",
    "No extra compute: each element's scattering factor is multiplied by 1 − 0.079 exp(−(q / 0.42 Å⁻¹)²), q = 1/d, "
    "which only changes low spatial frequencies; ions unchanged",
    "Measurement: cryo electron holography at 300 kV with thickness known to ±2 nm, a vacuum reference, low dose and "
    "no charging; protein crystals of known thickness in the same ice give protein minus ice",
]

def emu(v):
    return Emu(int(round(v * 914400)))


def textbox(slide, x, y, w, h, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    tb = slide.shapes.add_textbox(emu(x), emu(y), emu(w), emu(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = Inches(0.02)
    tf.vertical_anchor = anchor
    tf.paragraphs[0].alignment = align
    return tb


def add_runs(p, runs, size, color=BLACK):
    """runs: str, or list of (text, style); style has i (italic), b (bold), s (subscript)."""
    if isinstance(runs, str):
        runs = [(runs, "")]
    for text, st in runs:
        r = p.add_run()
        r.text = text
        f = r.font
        f.name = "Arial"
        f.size = Pt(size)
        f.color.rgb = color
        f.italic = "i" in st
        f.bold = "b" in st
        if "s" in st:
            r._r.get_or_add_rPr().set("baseline", "-25000")


def lines(slide, items, size, x, y, w, spacing=120):
    """Plain text lines, no bullets; one paragraph each."""
    tb = textbox(slide, x, y, w, 0.34 * len(items) * spacing / 120 + 0.1)
    tf = tb.text_frame
    for i, runs in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        pPr = p._p.get_or_add_pPr()
        ln = etree.SubElement(pPr, qn("a:lnSpc"))
        etree.SubElement(ln, qn("a:spcPct")).set("val", str(spacing * 1000))
        add_runs(p, runs, size)
    return tb


def take_home(slide, text, size=20, x=0.35, y=6.24, w=12.6, h=0.56):
    """One take-home line: square Wingdings bullet, 150% spacing, left aligned, not bold. Deck rule (v07, PowerPoint
    for Mac): the box sits at top 6.24 in, height 0.56 in (bottom 6.80 in), clear of the Stanford logo at 6.97 in."""
    tb = textbox(slide, x, y, w, h, anchor=MSO_ANCHOR.MIDDLE)
    p = tb.text_frame.paragraphs[0]
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", "228600")
    pPr.set("indent", "-228600")
    ln = etree.SubElement(pPr, qn("a:lnSpc"))
    etree.SubElement(ln, qn("a:spcPct")).set("val", "150000")
    bf = etree.SubElement(pPr, qn("a:buFont"))
    bf.set("typeface", "Wingdings")
    bf.set("panose", "05000000000000000000")
    bf.set("pitchFamily", "2")
    bf.set("charset", "2")
    etree.SubElement(pPr, qn("a:buChar")).set("char", "§")
    add_runs(p, text, size)
    return tb


def picture(slide, name, x, y, h=None, w=None):
    kw = {"height": emu(h)} if h is not None else {"width": emu(w)}
    return slide.shapes.add_picture(str(FIGS / name), emu(x), emu(y), **kw)


def notes(slide, lines):
    slide.notes_slide.notes_text_frame.text = "\n".join("- " + s for s in lines)


def slide_mip(s, num):
    lines(s, TOP, 18, x=0.35, y=0.95, w=12.6, spacing=110)
    # all content above 6.12 in (deck rule): 1.76 + 4.34 = 6.10 in
    pic = picture(s, "fig_mip.png", x=0, y=1.76, h=4.34)
    pic.left = emu((13.333 - pic.width / 914400) / 2)
    take_home(s, TAKE_HOME)
    notes(s, NOTES)


def main():
    num = json.loads((FIGS / "mip_numbers.json").read_text())
    prs = Presentation(str(SRC))
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i != 3:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.part.rename_slide_parts([sld.rId for sld in ids])
    s = prs.slides[0]
    s.shapes.title.text = TITLE
    slide_mip(s, num)
    prs.save(str(OUT))
    print("wrote", OUT)


if __name__ == "__main__":
    main()
