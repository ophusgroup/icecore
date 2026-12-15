"""Single slide: why 10%? Model error as lost dose, next to losses in the experiment (no particle numbers).

    /Users/cophus/miniconda3/bin/python3 slide6_threshold.py DECK_V27 OUT

Error power e (in units of the shot noise power) lowers the signal to noise power ratio by 1 / (1 + e), as a dose of 3 / (1 + e) e/Å² does.
Losses: 25 nm more lamella 1 - exp(-25 / 280); camera 1 - DQE at half Nyquist (Falcon 4i, 0.72); 200 nm lamella 1 - exp(-200 / 280).
"""
import math
import sys
from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt

P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
prs = Presentation(sys.argv[1])
k = next(i for i, s in enumerate(prs.slides) if "Threshold" in s.shapes.title.text_frame.text)
ids = prs.slides._sldIdLst
for i, e in reversed(list(enumerate(list(ids)))):
    if i != k:
        prs.part.drop_rel(e.rId)
        ids.remove(e)
for ext in prs.part._element.findall(f".//{{{P14}}}sectionLst"):
    x = ext.getparent()
    x.getparent().remove(x)
s = prs.slides[0]
sh = {x.name: x for x in s.shapes}


def put(name, txt=None, box=None, size=None, color=None, bold=None):
    x = sh[name]
    if box:
        x.left, x.top, x.width, x.height = [Inches(v) for v in box]
    if txt is not None:
        rs = [r for p in x.text_frame.paragraphs for r in p.runs]
        rs[0].text = txt
        for r in rs[1:]:
            r._r.getparent().remove(r._r)
        for p in x.text_frame.paragraphs[1:]:
            p._p.getparent().remove(p._p)
        if size:
            rs[0].font.size = Pt(size)
        if color:
            rs[0].font.color.rgb = RGBColor.from_string(color)
        if bold is not None:
            rs[0].font.bold = bold
    return x


def clone(name, new, txt, box, size=None, color=None, bold=None):
    import copy
    e = copy.deepcopy(sh[name]._element)
    sh[name]._element.addnext(e)
    x = next(q for q in s.shapes if q._element is e)
    x.name = new
    e.nvSpPr.cNvPr.set("id", str(60 + len(sh)))
    sh[new] = x
    return put(new, txt, box, size, color, bold)


s.shapes.title.text_frame.paragraphs[0].runs[0].text = "Threshold Model Error – 10% of Poisson Error?"
for r in s.shapes.title.text_frame.paragraphs[0].runs[1:]:
    r._r.getparent().remove(r._r)
put("TextBox 2", "Model error adds to the Poisson (shot) noise, so it acts like losing electrons")
sh["TextBox 3"]._element.getparent().remove(sh["TextBox 3"]._element)

BASE, U = 4.27, 1.25                                            # bottom of the bars, height of the Poisson noise
COLS = [(3.75, 0.0, "no error", "TextBox 6", "Rectangle 5", None, "TextBox 7", "000000", "", ""),
        (6.15, 0.1, "10% error", "TextBox 10", "Rectangle 8", "Rectangle 9", "TextBox 11", "007A5A", "25 nm more lamella", 1 - math.exp(-25 / 280)),
        (8.55, 0.3, "30% error", "TextBox 14", "Rectangle 12", "Rectangle 13", "TextBox 15", "C96A00", "the camera", 1 - 0.72),
        (10.95, 1.0, "100% error", "TextBox 18", "Rectangle 16", "Rectangle 17", "TextBox 19", "B01E1E", "a 200 nm lamella", 1 - math.exp(-200 / 280))]
for x, e, lab, tl, grey, red, num, col, like, loss in COLS:
    put(grey, box=(x, BASE - U, 1.6, U))
    top = BASE - U - e * U
    if red:
        put(red, box=(x, top, 1.6, e * U))
    put(tl, box=(x - 0.3, top - 0.46, 2.2, 0.4))
    put(num, f"{3 / (1 + e):.1f} e/Å²" if e else "3 e/Å²", (x - 0.3, 4.38, 2.2, 0.5), 22)
    if e:
        c = str(sh[num].text_frame.paragraphs[0].runs[0].font.color.rgb)
        clone(num, num + " lost", f"{100 * e / (1 + e):.0f}%", (x - 0.4, 4.9, 2.4, 0.4), 20, c, True)
        clone(num, num + " like", like, (x - 0.4, 5.36, 2.4, 0.34), 16, "191919", False)
        clone(num, num + " like loss", f"{100 * loss:.0f}%", (x - 0.4, 5.68, 2.4, 0.34), 16, "191919", False)
put("Rectangle 4", box=(5.8, 1.78, 2.3, 4.32))
put("TextBox 20", box=(5.93, 1.86, 2.04, 0.34))
sh["Connector 21"].top = Inches(BASE - U)
put("TextBox 22", box=(0.4, BASE - U - 0.5, 3.1, 0.4))
put("TextBox 23", box=(0.4, BASE - U / 2 - 0.2, 3.1, 0.4))
put("TextBox 24", "Same as a dose of", (0.4, 4.43, 3.2, 0.4))
clone("TextBox 24", "Label lost", "Electrons lost", (0.4, 4.92, 3.2, 0.4))
clone("TextBox 24", "Label like", "Loss in the experiment", (0.4, 5.36, 3.3, 0.4))
TAKE = "A 10% model error costs 9% of the electrons, the same as a lamella 25 nm thicker"
put("TextBox 25", TAKE)
s.notes_slide.notes_text_frame.text = "\n".join([
    "Take home: " + TAKE,
    "- Both are noise powers (variances), so they add. An error of 10% of the Poisson noise of one tilt (3 e/Å²) lowers the signal to noise ratio (power) by 1 / 1.1, the same as a dose of 2.7 e/Å²",
    "- 10%: the loss is as small as changes we accept between two lamellae. 25 nm more ice removes 9% of the zero-loss electrons (attenuation length 280 nm, 10 mrad aperture, 15 eV slit)",
    "- 30%: near the loss in the camera. The Falcon 4i has a DQE of 0.72 at half Nyquist, so 28% is lost there (datasheet)",
    "- 100%: half of the dose, as much as the 51% of electrons that a 200 nm lamella takes out of the zero-loss image",
    "- Why not 30%? We make several approximations at once (physics, water, proteins, pixels, slices) and unrelated errors add, so three errors of 10% already reach 30%",
    "- Why not 1%? It gains back at most 9% of the electrons",
    "- In amplitude, 10% of the noise power is 5% more noise",
    "- 10% is a choice. The recommendation does not depend on it: multislice with atomic proteins and water is far below 1% at every thickness",
    "- For an average the noise goes down and a repeated error does not, so the limit is lower (next slide)"])
prs.save(sys.argv[2])
