"""Single slide: why 10%? What a model error looks like in the Poisson noise of one tilt (fig_threshold.py).

    /Users/cophus/miniconda3/bin/python3 slide6_threshold.py DECK_V27 FIGURE OUT
"""
import sys

from pptx import Presentation
from pptx.util import Inches

P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
prs = Presentation(sys.argv[1])
k = next(i for i, s in enumerate(prs.slides) if "Threshold" in s.shapes.title.text_frame.text)
ids = prs.slides._sldIdLst
for i, e in reversed(list(enumerate(list(ids)))):
    if i != k:
        prs.part.drop_rel(e.rId)
        ids.remove(e)
for sec in prs.part._element.findall(f".//{{{P14}}}sectionLst"):
    x = sec.getparent()
    x.getparent().remove(x)
s = prs.slides[0]
take = next(x for x in s.shapes if x.name == "TextBox 25")
for x in list(s.shapes):
    if x != s.shapes.title and x.name != "TextBox 25":
        x._element.getparent().remove(x._element)


def put(sh, txt):
    r = sh.text_frame.paragraphs[0].runs
    r[0].text = txt
    for x in r[1:]:
        x._r.getparent().remove(x._r)


put(s.shapes.title, "Threshold Model Error – 10% of Poisson Error?")
TAKE = "At 10%, the model error only starts to show through the Poisson noise of one tilt"
put(take, TAKE)
p = s.shapes.add_picture(sys.argv[2], Inches(0.35), Inches(1.05), Inches(12.7), Inches(5.1))
p.name = "Threshold figure"
p._element.nvPicPr.cNvPr.set("descr", "Image minus model for one tilt with a model error of 1, 10, 100 and 1,000% of the Poisson noise power, above the total noise, "
                             "which rises by 0.5, 5, 41 and 232%")
s.notes_slide.notes_text_frame.text = "\n".join([
    "Take home: " + TAKE,
    "- Each tile is the same image of one tilt minus the model. With a perfect model only Poisson noise is left. The lines are membranes the model gets wrong",
    "- Below 10% the Poisson noise of the data sets the error, so a better model changes almost nothing. Above it the model sets the error, and more dose does not help",
    "- Total noise is the rms of both, √(1 + error): +0.5% at 1%, +5% at 10%, +41% at 100%, +232% at 1,000%",
    "- How it was made: 200 nm benchmark lamella, 60 nm field, 3 µm underfocus, 3 e/Å² with 49% of the electrons left in the zero-loss image. The error is the weak phase projection minus "
    "absorptive multislice, scaled to 1, 10, 100 and 1,000% of the Poisson noise power at 20 Å (16 to 25 Å). As simulated it is 30%. 20 Å low pass and one gray scale for display",
    "- Why not 30%? We make several approximations at once, and unrelated errors add, so three errors of 10% already reach 30%",
    "- 10% is a choice. The recommendation does not depend on it: multislice with atomic proteins and water is far below 1% at every thickness",
    "- Averaging many copies lowers the Poisson noise but not a repeated error, so averages need a lower limit (next slide)"])
prs.save(sys.argv[3])
