"""Deck v22 from Colin's v21: one logical order, the proofing fixes, and a new golden tests slide.

    /Users/cophus/miniconda3/bin/python3 build_v22.py [SRC] [OUT]

Order: benchmark (cell, noise, 10% threshold, 10% / N, three bands), sample, physics, tradeoffs, beam effects,
tilt series, surrogates, golden tests, take home messages, recommendations. Every slide of v21 stays.
"""
import copy
import sys
import uuid
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SRC = Path(sys.argv[1]) if len(sys.argv) > 1 else TALK / "20261215_CZI_cryoET_DigitalTwin_v21.pptx"
OUT = Path(sys.argv[2]) if len(sys.argv) > 2 else TALK / "20261215_CZI_cryoET_DigitalTwin_v22.pptx"
CARDS = TALK / "golden_tests/cards"
assert not OUT.with_name("~$" + OUT.name).exists(), f"{OUT.name} is open"
RED, INK, GREY = RGBColor(0x8C, 0x15, 0x15), RGBColor(0, 0, 0), RGBColor(0x55, 0x55, 0x55)

# v21 slide numbers in the new order, by section
SECTIONS = [("Opening", [1, 2]), ("Benchmark", [3, 4, 7, 8, 9, 6, 5, 19]), ("Sample", [10, 11, 12, 13, 14, 15]),
            ("Physics", [16, 17, 18, 20, 21, 22]), ("Tradeoffs", [23, 24, 25]), ("Beam effects", [26, 27, 28]),
            ("Tilt series", [29]), ("Surrogates", [30, 31]), ("Golden tests", [34]),
            ("Take home messages", [32, 33, 35, 36]), ("Backup", list(range(37, 54)))]

prs = Presentation(str(SRC))
S = {i: s for i, s in enumerate(prs.slides, 1)}
T = {i: s.shapes.title.text_frame.text for i, s in S.items()}
assert len(S) == 53 and T[19] == T[18] == "Physics: Error of Each Forward Model" and T[34].startswith("Golden Tests")


def title(i, old, new):
    r = S[i].shapes.title.text_frame.paragraphs[0].runs
    assert S[i].shapes.title.text_frame.text == old, T[i]
    r[0].text = new
    for x in r[1:]:
        x._r.getparent().remove(x._r)


def line(shape, new, p=0):
    """New text in paragraph p, N in the italic math font as everywhere in the deck."""
    par = shape.text_frame.paragraphs[p]
    base = copy.deepcopy(par.runs[0]._r)
    for r in list(par.runs):
        r._r.getparent().remove(r._r)
    end = par._p.find(qn("a:endParaRPr"))
    for k, part in enumerate(new.split("*")):           # *N* is italic
        if part:
            r = copy.deepcopy(base)
            r.find(qn("a:t")).text = part
            if k % 2:
                r.rPr.set("i", "1")
                r.rPr.find(qn("a:latin")).set("typeface", "Cambria Math")
            (end.addprevious if end is not None else par._p.append)(r)


def find(i, text):
    m = [s for s in S[i].shapes if s.has_text_frame and s.text_frame.text.startswith(text)]
    assert len(m) == 1, (i, text, len(m))
    return m[0]


def note(i, old, new):
    tf = S[i].notes_slide.notes_text_frame
    m = [p for p in tf.paragraphs if old in p.text]
    assert len(m) == 1, (i, old, len(m))
    txt = m[0].text.replace(old, new)
    m[0].runs[0].text = txt
    for r in m[0].runs[1:]:
        r._r.getparent().remove(r._r)


def add_note(i, text):
    tf = S[i].notes_slide.notes_text_frame
    tf.add_paragraph().text = text


def take_home(i, old, new):
    s = find(i, old)
    line(s, new)
    n = S[i].notes_slide.notes_text_frame.paragraphs[0]
    assert n.text.startswith("Take home: "), n.text
    n.runs[0].text = "Take home: " + new.replace("*", "")
    for r in n.runs[1:]:
        r._r.getparent().remove(r._r)


def text(sl, x, y, w, h, runs, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.MIDDLE, name=None):
    b = sl.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = b.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = Inches(0.05)
    tf.margin_top = tf.margin_bottom = 0
    for k, par in enumerate(runs):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p.alignment = align
        for t, size, bold, color in par:
            for j, part in enumerate(t.split("*")):
                if part:
                    r = p.add_run()
                    r.text, r.font.size, r.font.bold, r.font.color.rgb = part, Pt(size), bold, color
                    r.font.name, r.font.italic = ("Cambria Math", True) if j % 2 else ("Arial", False)
    if name:
        b.name = name
    return b


# ---------------------------------------------------------------- 2: the map of the talk
line(find(2, "Example benchmark"), "1. Benchmark: example lamella")
g = find(2, "Sample models and forward models")
line(g, "4. Tradeoffs: error and cost")
g.left, g.width = Inches(6.6), Inches(4.0)
for old, new in (("more physics", "3. Physics"), ("more sample detail", "2. Sample")):
    s = find(2, old)
    line(s, new)
    s.text_frame.paragraphs[0].runs[0].font.size = Pt(16)
text(S[2], 0.35, 5.74, 12.65, 0.34, [[("5. Beam effects and tilt series          6. Surrogates          7. Golden tests and recommendations",
                                      16, True, INK)]], PP_ALIGN.CENTER, name="Rest of the talk")
take_home(2, "Digital twin needs", "A digital twin needs a sample model and a forward model, we test the error and cost of both")

# ---------------------------------------------------------------- benchmark
title(9, "Noise: Poisson, Solvent, and Crowding", "Benchmark: Poisson, Solvent, Crowding Noise")
line(find(6, "our limit"), "our pass line")
take_home(5, "Model error under a tenth", "Model error repeats in every copy, so an average of *N* particles needs an error under 10% / *N*")
title(19, T[19], "Benchmark: Error in Each Resolution Band")
take_home(19, "Proposed: model error", "We score each model in three bands: 20 Å shapes, 7 Å helices, 3 Å side chains")
add_note(19, "• The three models in the plots are explained in the Physics section; here they show how the score works")

# ---------------------------------------------------------------- sample, physics, beam, tilt series
take_home(15, "Coarse-grained proteins are good enough",
          "Coarse-grained proteins are good enough only for 20 Å shapes; 3 Å averages need atoms")
add_note(15, "- For one tilt, density maps at 3 and 7 Å also stay under 10% in every band they resolve (estimate); averages of 100 "
             "particles at 3 Å need atoms")
note(17, "'Physics: Error of Each Method'", "'Physics: Error of Each Forward Model'")
title(28, "Sample: Beam Induced Motion and Charging", "Beam Effects: Motion and Charging")
title(29, "Sample: Tilt Geometry and Minimum Volume", "Tilt Series: Geometry and Minimum Volume")

# ---------------------------------------------------------------- take home: boxes in the order of the talk
line(find(32, "Two uses, two error limits"), "Benchmark: two uses, two error limits")


def box(head):
    h = find(32, head)
    sh = list(S[32].shapes)
    k = sh.index(h)
    return sh[k - 1], h, sh[k + 1]


order = ["Benchmark: two uses", "Sample:", "Physics:", "Beam:"]
boxes = [box(h) for h in order]
spots = sorted([[(s.left, s.top) for s in b] for b in boxes], key=lambda b: (b[0][1], b[0][0]))
for b, spot in zip(boxes, spots):
    for s, (x, y) in zip(b, spot):
        s.left, s.top = x, y

# ---------------------------------------------------------------- golden tests: three rows of three
gs = S[34]
for s in list(gs.shapes):
    if s != gs.shapes.title and not s.text_frame.text.startswith("Compare at the same"):
        s._element.getparent().remove(s._element)
take_home(34, "Compare at the same", "Exact answers and code checks find mistakes, only experiments find missing physics")
text(gs, 0.35, 1.0, 12.65, 0.4, [[("Pass line: error under 10% / *N* of the shot noise of one tilt, for an average of *N* particles", 18, False, INK)]],
     name="Pass line")
ROWS = [("Exact answers", "math with a\nknown result",
         [("Atomic potential", "one atom matches\nthe Kirkland table", "potential"), ("Electron count", "exit + absorbed\n= incident", "flux"),
          ("Thin sample", "image matches\nweak phase theory", "thin")]),
        ("Code checks", "same atoms,\nsame image",
         [("Another simulator", "exit waves agree,\nhere with abTEM", "codes"), ("Thinner slices", "error falls with\nslice thickness", "slices"),
          ("Smaller pixels", "error falls with\npixel size", "pixels")]),
        ("Experiments", "measured on a\nknown sample",
         [("Zero-loss fraction", "same aperture and\nslit as the data", "zeroloss"), ("Mean inner potential", "holography at\nknown thickness", "mip"),
          ("Known protein", "tilt series, known\nthickness and dose", "protein")])]
X0, LW, GAP, Y0, RH = 0.35, 1.72, 0.12, 1.50, 1.50
CW = (13.0 - X0 - LW - 3 * GAP) / 3
PW = 1.72
PH = PW * 1.34 / 1.85
for r, (head, sub, cards) in enumerate(ROWS):
    y = Y0 + r * (RH + 0.06)
    b = gs.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(X0), Inches(y), Inches(LW), Inches(RH))
    b.fill.solid(); b.fill.fore_color.rgb = RGBColor(0xF2, 0xF2, 0xF2); b.line.fill.background(); b.shadow.inherit = False
    b.name = f"Row {head}"
    text(gs, X0, y, LW, RH, [[(head, 16, True, RED)]] + [[(t, 13, False, GREY)] for t in sub.split("\n")], PP_ALIGN.CENTER, name=f"{head} label")
    for c, (h, t, pic) in enumerate(cards):
        x = X0 + LW + GAP + c * (CW + GAP)
        b = gs.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(CW), Inches(RH))
        b.fill.background(); b.line.color.rgb = RGBColor(0xC6, 0xCA, 0xD2); b.line.width = Pt(1); b.shadow.inherit = False
        b.name = f"Card {h}"
        head_lines = {"Another simulator": ["Another", "simulator"], "Mean inner potential": ["Mean inner", "potential"],
                      "Atomic potential": ["Atomic", "potential"], "Zero-loss fraction": ["Zero-loss", "fraction"]}.get(h, [h])
        text(gs, x + 0.06, y, CW - PW + 0.08, RH, [[(q, 15, True, INK)] for q in head_lines] + [[(q, 13, False, GREY)] for q in t.split("\n")], name=f"{h} text")
        p = gs.shapes.add_picture(str(CARDS / f"{pic}.png"), Inches(x + CW - PW - 0.04), Inches(y + (RH - PH) / 2), Inches(PW), Inches(PH))
        p.name = f"{h} picture"
        p._element.nvPicPr.cNvPr.set("descr", f"{h}: {t}".replace("\n", " "))
tf = gs.notes_slide.notes_text_frame
for p in list(tf.paragraphs)[1:]:
    p._p.getparent().remove(p._p)
for t in (
    "- Any digital twin can run these nine tests, they are small and quick. The pictures are our own results, as examples",
    "- Pass line: a numerical error is the same in every copy of a particle, so it stays in an average: under 10% / N of the shot noise of one tilt",
    "- Atomic potential: one O atom on the grid against the tabulated scattering factor (Kirkland, Advanced Computing in Electron Microscopy, 2010), within 0.02% below half the band limit",
    "- Electron count: exit plus absorbed electrons equal the incident electrons within 0.007%. The plot is the benchmark cell, 25 to 800 nm, 9% leave the lamella at 800 nm",
    "- Thin sample: the image of a weak cosine grating must follow the contrast transfer function, sin χ. Here 3 µm underfocus, C_s 2.7 mm",
    "- Another simulator: phase of the exit wave of a 24 × 24 × 20 Å box of water and protein, 0.05 Å pixels, ours and abTEM, all three on one gray scale. They agree within 0.1%. Only this small box was compared",
    "- Thinner slices, smaller pixels: largest error over the three bands and over 32 to 800 nm (slices) or 25 to 800 nm (pixels), % of the shot noise of one tilt, line at 10% for one tomogram. 2.5 Å slices 0.005%, 0.25 Å pixels 0.15%",
    "- Zero-loss fraction, exp(-t / L): measured L = 322 ± 6 nm for ice (Rice et al., J Struct Biol 204:38, 2018; Krios, 20 eV slit, 100 µm aperture, about 14 mrad). Calculated for the same aperture and slit: 344 nm, 7% above. The inelastic mean free path is an input, so it is not a test. The benchmark cell gives 280 nm because it uses 10 mrad and a 15 eV slit",
    "- Mean inner potential: liquid water 4.48 ± 0.19 V (Yesibolati et al., PRL 2020); vitreous ice 3.5 ± 1.2 V (Harscher and Lichte 1998), the only ice value; none found for protein",
    "- Known protein: tests the whole model at once. We found no tilt series of a known particle at a measured thickness, so this is one of the measurements we ask for. The tile is a simulated average of 10,000 copies of the 20S proteasome in 100 nm of ice"):
    tf.add_paragraph().text = t

# ---------------------------------------------------------------- order and sections
ids = prs.slides._sldIdLst
el = {i: e for i, e in enumerate(list(ids), 1)}
new = [i for _, k in SECTIONS for i in k]
assert sorted(new) == list(range(1, 54))
for i in new:
    ids.remove(el[i])
    ids.append(el[i])
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
pr = prs.part._element
ext = pr.find(qn("p:extLst"))
if ext is None:
    ext = etree.SubElement(pr, qn("p:extLst"))
for e in list(ext):
    if e.get("uri") == "{521415D9-36F7-43E2-AB2F-B90AF26B5E84}":
        ext.remove(e)
e = etree.Element(qn("p:ext"), uri="{521415D9-36F7-43E2-AB2F-B90AF26B5E84}")
ext.insert(0, e)
lst = etree.SubElement(e, f"{{{P14}}}sectionLst", nsmap={"p14": P14})
for name, k in SECTIONS:
    sec = etree.SubElement(lst, f"{{{P14}}}section", name=name, id="{" + str(uuid.uuid4()).upper() + "}")
    sl = etree.SubElement(sec, f"{{{P14}}}sldIdLst")
    for i in k:
        etree.SubElement(sl, f"{{{P14}}}sldId", id=el[i].get("id"))
prs.save(str(OUT))
print("wrote", OUT)
for i, s in enumerate(Presentation(str(OUT)).slides, 1):
    print(i, s.shapes.title.text_frame.text.replace("\x0b", " "))
