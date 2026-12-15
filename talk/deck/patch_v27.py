"""Deck v27 from v26: focus on the four questions of the organizers' brief.

    /Users/cophus/miniconda3/bin/python3 patch_v27.py SRC OUT

To the backup: noise on a ribosome, 2D and 3D potentials, bonding and charged residues, the nine-card golden tests slide.
New: Golden Tests (three reference cases) and Surrogates (which steps to replace).
"""
import copy
import io
import sys
from pathlib import Path

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

prs = Presentation(sys.argv[1])
INK, GREY, RED = RGBColor(0x19, 0x19, 0x19), RGBColor(0x55, 0x55, 0x55), RGBColor(0x8C, 0x15, 0x15)
GREEN, BLUE, LINE = RGBColor(0x0B, 0x85, 0x61), RGBColor(0x1F, 0x5F, 0xAF), RGBColor(0xC8, 0xC8, 0xC8)


def title(s):
    return s.shapes.title.text_frame.text


by = {title(s): s for s in prs.slides}
assert len(by) == len(prs.slides) == 53
WATER, OLD_GOLD, INDEX = by["Surrogates: Bulk Water as a Random Field"], by["Golden Tests for Correctness Validation"], by["Backup Slides"]


def text(s, x, y, w, h, lines, name, size=16, color=INK, bold=False, align="ctr", anchor=MSO_ANCHOR.TOP):
    tb = s.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tb.name, tf = name, tb.text_frame
    tf.word_wrap, tf.vertical_anchor = True, anchor
    tf.margin_left = tf.margin_right = Inches(0.04)
    tf.margin_top = tf.margin_bottom = 0
    for k, t in enumerate(lines):
        p = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        p._p.get_or_add_pPr().set("algn", align)
        r = p.add_run()
        r.text = t
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(size), bold, "Arial", color
    return tb


def new_slide(head, take, notes):
    s = prs.slides.add_slide(WATER.slide_layout)
    for ph in list(s.placeholders):
        if ph != s.shapes.title:
            ph._element.getparent().remove(ph._element)
    s.shapes.title.text_frame.text = head
    s.shapes._spTree.append(copy.deepcopy(next(x for x in WATER.shapes if x.name == "Take home")._element))
    sh = s.shapes[-1]
    sh._element.nvSpPr.cNvPr.set("id", "90")
    rs = sh.text_frame.paragraphs[0].runs
    rs[0].text = take
    for r in rs[1:]:
        r._r.getparent().remove(r._r)
    s.notes_slide.notes_text_frame.text = "\n".join(["Take home: " + take] + notes)
    return s


def rule(s, y, x0=0.4, x1=12.95):
    c = s.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x0), Inches(y), Inches(x1), Inches(y))
    c.line.color.rgb, c.line.width = LINE, Pt(1)


# golden tests: three reference cases -----------------------------------------------------------------------
old_notes = {p.text.split(":")[0]: p.text for p in OLD_GOLD.notes_slide.notes_text_frame.paragraphs}
G = new_slide("Golden Tests: Reference Cases to Share", "We should share these three cases, and every simulator should pass them",
              ["- Why three: one atom has an exact answer, a shared box of atoms compares codes, and only a measured protein tests the physics",
               old_notes["- Atomic potential"], old_notes["- Another simulator"], old_notes["- Known protein"], old_notes["- Pass line"],
               "- More checks (electron count, thin sample, slices, pixels, zero-loss fraction, mean inner potential) are in the backup: Golden Tests for Correctness Validation"])
CASES = [("One atom", "the exact answer is known", "Atomic potential picture", "Our scattering factor matches", "the Kirkland table within 0.02%",
          "One atom: simulated scattering factor on the tabulated curve"),
         ("Same atoms, two codes", "the images have to agree", "Another simulator picture", "Our code and abTEM agree within", "0.1% for protein in water",
          "Exit wave phase of the same atoms from two codes, and their difference"),
         ("A known protein", "the only test of missing physics", "Known protein picture", "A tilt series at known thickness", "and dose, none found so far",
          "Simulated average of a 20S proteasome, next to an empty box for the measurement")]
for k, (head, sub, pic, a, b, alt) in enumerate(CASES):
    x = 0.45 + 4.23 * k
    text(G, x, 1.15, 3.95, 0.45, [head], f"Case {k + 1}", 24, RED, True)
    text(G, x, 1.62, 3.95, 0.35, [sub], f"Case {k + 1} why", 17, GREY)
    blob = next(q for q in OLD_GOLD.shapes if q.name == pic).image.blob
    p = G.shapes.add_picture(io.BytesIO(blob), Inches(x + 0.12), Inches(2.15), Inches(3.7), Inches(2.68))
    p.name = pic
    p._element.nvPicPr.cNvPr.set("descr", alt)
    text(G, x, 5.05, 3.95, 0.7, [a, b], f"Case {k + 1} result", 18)

# surrogates: which steps to replace -------------------------------------------------------------------------
U = new_slide("Surrogates: Which Steps to Replace", "Use surrogates for the sample, where we can check each one, and keep the physics of the beam",
              ["- Water and proteins: surrogates are compared with all atoms, one at a time, so each error is known and nothing is hidden; details on the next two slides",
               "- Multislice: only FFTs and multiplications, so automatic differentiation gives its gradients. Gradients through multislice are already used for atomic "
               "electron tomography (Ren, Ophus, Chen and Waller, Ultramicroscopy 208, 112860, 2020). The gradient needs the wave at every slice, stored or "
               "computed again; we did not time it here",
               "- Learned models: a network that replaces multislice would have to pass the same golden tests, for samples it has not seen; we did not train or test one",
               "- Times: 200 nm image, 100 nm field, 4096² pixels. Water 120 s per 200 nm on 32 CPU threads. Absorptive multislice 34 s on one L40S, "
               "potential included. CTF or detector response 4 ms per multiply on one L40S",
               "- Errors: of the shot noise of one tilt. Surrogate water at most 2.7%, 25 to 800 nm. Stamps: one molecule, 3 Å, worst of 200 directions, 2 stamps"])
text(U, 0.4, 1.0, 12.6, 0.4, ["One 200 nm image, step by step; errors are in % of the shot noise of one tilt"], "Definitions", 18, INK, align="l")
COL = [(2.35, "Water", "replace", GREEN), (5.05, "Proteins", "replace", GREEN), (7.75, "Multislice", "keep", BLUE), (10.45, "CTF, camera", "keep", BLUE)]
ROWS = [(2.75, "Time now", [["2 min", "32 CPU threads"], ["13 ms per 20S", "one L40S"], ["34 s", "one L40S"], ["4 ms per step", "one L40S"]]),
        (3.6, "Surrogate", [["random field with", "the same spectrum"], ["1 or 2 stamps", "per molecule"], ["none, differentiable", "(Ren et al. 2020)"], ["none, one", "multiply each"]]),
        (4.45, "Error", [["under 3%", "one tilt"], ["under 0.1%", "2 stamps"], ["reference", ""], ["reference", ""]]),
        (5.3, "Check against", [["atomic water", ""], ["all atoms", ""], ["a second code", ""], ["measured CTF", "and DQE"]])]
for k, (x, head, what, c) in enumerate(COL):
    b = U.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(1.6), Inches(2.4), Inches(0.95))
    b.name, b.adjustments[0] = head, 0.12
    b.fill.solid()
    b.fill.fore_color.rgb = c
    b.line.fill.background()
    b.shadow.inherit = False
    tf = b.text_frame
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    for j, (t, z, bold) in enumerate(((head, 20, True), (what, 16, False))):
        p = tf.paragraphs[0] if j == 0 else tf.add_paragraph()
        p._p.get_or_add_pPr().set("algn", "ctr")
        r = p.add_run()
        r.text = t
        r.font.size, r.font.bold, r.font.name, r.font.color.rgb = Pt(z), bold, "Arial", RGBColor(255, 255, 255)
    if k:
        a = U.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x - 0.27), Inches(1.95), Inches(0.24), Inches(0.26))
        a.name = f"Arrow {k}"
        a.fill.solid()
        a.fill.fore_color.rgb = RGBColor(0x9A, 0x9A, 0x9A)
        a.line.fill.background()
        a.shadow.inherit = False
for j, (y, head, cells) in enumerate(ROWS):
    if j:
        rule(U, y - 0.06)
    text(U, 0.4, y, 1.9, 0.7, [head], head, 17, INK, True, "l", MSO_ANCHOR.MIDDLE)
    for (x, h, _, _), c in zip(COL, cells):
        text(U, x - 0.1, y, 2.6, 0.7, [t for t in c if t], f"{h}, {head}", 16, INK, anchor=MSO_ANCHOR.MIDDLE)

# order, sections, index -------------------------------------------------------------------------------------
lst = prs.slides._sldIdLst
el = {s.slide_id: e for s, e in zip(prs.slides, list(lst))}
T = {title(s): s for s in prs.slides}
order = [title(s) for s in prs.slides][:53]
i0 = order.index("Backup Slides")
main, back = order[:i0], order[i0 + 1:]
OUT = ["Example Benchmark: Noise on a Ribosome", "Sample: 2D and 3D Atomic Potentials", "Sample: Bonding and Charged Residues",
       "Golden Tests for Correctness Validation"]
gold_at = main.index(OUT[3])
main[gold_at] = title(G)
main.insert(main.index(title(WATER)), title(U))
main = [t for t in main if t not in OUT]
back.insert(0, OUT[0])
at = back.index("Sample: Path Length and Defocus Gradient")
back[at:at] = [OUT[1], OUT[2]]
back.append(OUT[3])
for t in main + ["Backup Slides"] + back:
    e = el[T[t].slide_id]
    lst.remove(e)
    lst.append(e)
assert len(lst) == 55 and len(main) == 32 and len(back) == 22

P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
sl = prs.part._element.find(f".//{{{P14}}}sectionLst")
sec = {t: None for t in main + back}
where = {x.get("id"): s for s in sl for x in s.iter(f"{{{P14}}}sldId")}
bsec = where[str(INDEX.slide_id)]
for t in main:
    sec[t] = where.get(str(T[t].slide_id))
sec[title(G)], sec[title(U)] = where[str(OLD_GOLD.slide_id)], where[str(WATER.slide_id)]
for s in sl:
    g = s.find(f"{{{P14}}}sldIdLst")
    for x in list(g):
        g.remove(x)
    for t in [t for t in main if sec[t] is s] + (["Backup Slides"] + back if s is bsec else []):
        etree.SubElement(g, f"{{{P14}}}sldId", id=str(T[t].slide_id))
assert sum(1 for _ in sl.iter(f"{{{P14}}}sldId")) == 55

tmpl = copy.deepcopy(next(x for x in INDEX.shapes if x.name == "Backup link 1")._element)
for sh in list(INDEX.shapes):
    if sh.name.startswith("Backup link"):
        sh._element.getparent().remove(sh._element)
for r in [r for r in INDEX.part.rels.values() if r.reltype == RT.SLIDE]:
    INDEX.part.drop_rel(r.rId) if r.rId in INDEX.part.rels else None
for k, t in enumerate(back):
    e = copy.deepcopy(tmpl)
    INDEX.shapes._spTree.append(e)
    e.nvSpPr.cNvPr.set("id", str(100 + k))
    e.nvSpPr.cNvPr.set("name", f"Backup link {k + 1}")
    e.nvSpPr.cNvPr.find(qn("a:hlinkClick")).set(qn("r:id"), INDEX.part.relate_to(T[t].part, RT.SLIDE))
    sh = INDEX.shapes[-1]
    sh.left, sh.top = Inches(0.45 if k < 11 else 6.8), Inches(1.1 + 0.42 * (k % 11))
    r = sh.text_frame.paragraphs[0].runs
    r[0].text, r[1].text = f"B{k + 1:02d}   ", t
    c = T[t].shapes.title._element.nvSpPr.cNvPr
    h = c.find(qn("a:hlinkClick"))
    if h is None:
        h = etree.SubElement(c, qn("a:hlinkClick"))
        c.remove(h)
        c.insert(0, h)
        h.set("action", "ppaction://hlinksldjump")
        h.set(qn("r:id"), T[t].part.relate_to(INDEX.part, RT.SLIDE))
prs.save(sys.argv[2])
print("saved", len(prs.slides), "slides,", len(main), "main")
