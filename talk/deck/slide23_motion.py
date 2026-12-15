"""Single slide 23: motion and charging, with the local motion measured in lamellae (Kong et al. 2026) instead of guessed tilts.

    /Users/cophus/miniconda3/bin/python3 slide23_motion.py DECK_V27 FIGURE OUT      (figure: ../motion/fig_motion_error.py --local)
"""
import copy
import sys

from pptx import Presentation
from pptx.util import Inches

P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
prs = Presentation(sys.argv[1])
ids = prs.slides._sldIdLst
k = next(i for i, s in enumerate(prs.slides) if s.shapes.title.text_frame.text == "Beam Effects: Motion and Charging")
for i, e in reversed(list(enumerate(list(ids)))):
    if i != k:
        prs.part.drop_rel(e.rId)
        ids.remove(e)
for sec in prs.part._element.findall(f".//{{{P14}}}sectionLst"):
    x = sec.getparent()
    x.getparent().remove(x)
s = prs.slides[0]
sh = {x.name: x for x in s.shapes}


def put(p, txt):
    p.runs[0].text = txt
    for x in p.runs[1:]:
        x._r.getparent().remove(x._r)


def box(x, v):
    x.left, x.top, x.width, x.height = [Inches(a) for a in v]


def clone(src, name, v, uid):
    e = copy.deepcopy(sh[src]._element)
    sh[src]._element.addnext(e)
    x = next(q for q in s.shapes if q._element is e)
    x.name = name
    e.xpath(".//p:cNvPr")[0].set("id", str(uid))
    box(x, v)
    return x


sh["Freeform 1"]._element.getparent().remove(sh["Freeform 1"]._element)       # outline of the tilted lamella
box(sh["Connector 12"], (0.75, 3.45, 0.5, 0))                                  # two patches that move apart
box(sh["Connector 13"], (2.95, 2.88, 0.5, 0))
clone("Connector 33", "Patch border top", (2.8, 2.68, 0, 0.53), 80)
clone("Connector 33", "Patch border bottom", (2.8, 3.56, 0, 0.53), 81)
clone("Connector 12", "Legend local motion", (0.55, 4.42, 0.32, 0), 82)
sh["Connector 33"]._element.getparent().remove(sh["Connector 33"]._element)
put(sh["TextBox 5"].text_frame.paragraphs[0], "Bars: error if we leave out each effect in the first tilt of a 100 nm lamella")
put(sh["TextBox 34"].text_frame.paragraphs[0], "Local motion: 1 or 6 Å per tilt (lamellae, Kong 2026)")
put(sh["TextBox 41"].text_frame.paragraphs[0], "Damage, motion, charge lens: applied to the image, ≈1× (est.)")
TAKE = "Water motion needs 10 frames (≈6×), and lamella charging needs to be measured"
put(sh["TextBox 43"].text_frame.paragraphs[0], TAKE)
old = sh["Picture 42"]
pic = s.shapes.add_picture(sys.argv[2], old.left, old.top, old.width, old.height)
pic.name = old.name
pic._element.nvPicPr.cNvPr.set("descr", "Error if damage, water motion, local motion of 1 or 6 Å, or charging is left out of one tilt; the charging of a lamella is not known")
old._element.addprevious(pic._element)
old._element.getparent().remove(old._element)
nt = s.notes_slide.notes_text_frame
for p in list(nt.paragraphs):
    if p.text.startswith("Take home:"):
        put(p, "Take home: " + TAKE)
    if p.text.startswith("• Lamella tilt during one image"):
        put(p, "• Local motion: Kong, Zottig, Elferich and Grigorieff 2026 (eLife 14:RP109119) measured it in lamellae: the mean per image goes from below 1 to above 6 Å, up to 20 Å at most, "
               "over the whole exposure and after full-frame alignment. One tilt has less dose, so 6 Å per tilt is a high value. Error at 20, 7, 3 Å: under 0.001, under 0.001, 0.005 for 1 Å; 0.008, 0.13, 0.35 for 6 Å (estimate, "
               "straight drift of a patch over 10 frames). Patch alignment removes most of it. A patch of 100 to 200 nm moves as one block, so we can shift the image of each frame, about 1×")
        q = nt.add_paragraph()
        q.text = ("• Tilt of the lamella during an exposure: we found no measurement. Values from domes in ice holes (2 to 10 mrad, Naydenova 2020) are in the backup "
                  "slide One Model for All Motion, and they are probably too large for a lamella held on both sides")
nt.add_paragraph().text = "• These bars are for the first tilt. Damage adds up: at tilt 41 it is 46, 25 and 9.9% of the shot noise of one tilt at 20, 7 and 3 Å, so the damage envelope stays in the model"
prs.save(sys.argv[3])
