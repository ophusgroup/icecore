"""Edits made in place on deck v22 (Colin, 15 December): slides 13, 18, 19 and 33.

    /Users/cophus/miniconda3/bin/python3 patch_v22.py SRC OUT

13: says what the bonding correction is and where its 8% comes from. 18 and 19: square image panels at the
same place on both slides, square error charts, and a contrast chart on 18. 33: less text, plain sentences.
Figures from talk/physics_ladder/fig_ladder_{images,diff,error}.py.
"""
import copy
import sys
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.util import Inches, Pt

FIG = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/physics_ladder"
prs = Presentation(sys.argv[1])
S = {i: s for i, s in enumerate(prs.slides, 1)}
TITLE = {13: "Sample: Bonding and Charged Residues", 18: "Physics: Images from Each Method",
         19: "Physics: Error of Each Forward Model", 33: "Take Home Messages: Accuracy"}
for i, t in TITLE.items():
    assert S[i].shapes.title.text_frame.text == t, (i, S[i].shapes.title.text_frame.text)
    assert S[i]._element.find(qn("p:timing")) is None, i


def shape(i, name):
    m = [s for s in S[i].shapes if s.name == name]
    assert len(m) == 1, (i, name, len(m))
    return m[0]


def set_text(sh, old, new):
    """New text in a one-paragraph box, in the style of its first run."""
    p = sh.text_frame.paragraphs[0]
    assert len(sh.text_frame.paragraphs) == 1 and p.text == old, (sh.name, p.text)
    p.runs[0].text = new
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


def note(i, start, new):
    m = [p for p in S[i].notes_slide.notes_text_frame.paragraphs if p.text.startswith(start)]
    assert len(m) == 1, (i, start, len(m))
    m[0].runs[0].text = new
    for r in m[0].runs[1:]:
        r._r.getparent().remove(r._r)


def place(sh, x, y, w, h=None):
    sh.left, sh.top, sh.width = Inches(x), Inches(y), Inches(w)
    if h is not None:
        sh.height = Inches(h)


def swap_picture(i, name, png, w, h, alt):
    """Same picture object, new image at true size."""
    pic = shape(i, name)
    _, rid = S[i].part.get_or_add_image_part(str(png))
    pic._element.blipFill.find(qn("a:blip")).set(qn("r:embed"), rid)
    place(pic, 0.25 if name != "Error vs thickness" else 7.65, 1.33, w, h)
    pic._element.nvPicPr.cNvPr.set("descr", alt)
    return pic


# 13: the bonding correction -----------------------------------------------------------------------
set_text(shape(13, "TextBox 13"), "Bonding factor", "Bonding correction")
set_text(shape(13, "TextBox 14"), "mean inner potential 8% lower", "f(q) up to 8% lower at low q")
set_text(shape(13, "TextBox 20"), "correction to f(q)", "multiplies f(q)")
set_text(shape(13, "TextBox 54"), shape(13, "TextBox 54").text_frame.text,
         "Bonding: we multiply f(q) of H, C, N, O, P, and S by 1 − 0.079 exp[−(q / 0.42 Å⁻¹)²], our approximation")
set_text(shape(13, "TextBox 55"), shape(13, "TextBox 55").text_frame.text,
         "Liquid water: 4.48 V measured (Yesibolati et al., PRL 2020), 4.87 V for isolated atoms; same ratio assumed for protein")
set_text(shape(13, "TextBox 56"), shape(13, "TextBox 56").text_frame.text,
         "Charges in maps: Yonekura 2015, Bartesaghi 2014; Poisson-Boltzmann: Vulović 2013; DFT: Gavini 2023")
TAKE13 = "We should include both: the bonding correction adds no GPU time and screened charges add 4%"
set_text(shape(13, "TextBox 58"), "Include both: the bonding factor adds no GPU time, screened charges add 4%", TAKE13)
note(13, "Take home:", "Take home: " + TAKE13)
note(13, "- Bonding: f(q)",
     "- How we use the bonding correction: before the run, the tabulated scattering factor f(q) of every H, C, N, O, P and S "
     "atom is multiplied by 1 − 0.079 exp(−(q/0.42 Å⁻¹)²); ions and metals stay as isolated atoms. The potential is 7.8% lower "
     "at 20 Å, 7% at 7 Å, 4% at 3 Å and unchanged at 1 Å. It is on in every benchmark run and adds no GPU time")
tf = S[13].notes_slide.notes_text_frame
at = next(p for p in tf.paragraphs if p.text.startswith("- How we use the bonding"))
extra = copy.deepcopy(at._p)
at._p.addnext(extra)
new = next(p for p in tf.paragraphs if p._p is extra)
new.runs[0].text = (
    "- Citation: the 0.079 is from the measured mean inner potential of liquid water, 4.48 ± 0.19 V (Yesibolati et al., Phys. Rev. "
    "Lett. 124, 065502, 2020), against 4.87 V for isolated atoms at the same density. The shape in q is our own approximation, from "
    "a hydrogen 1s electron that contracts in a bond, and has no citation. Using the water value for proteins, RNA and lipids is an "
    "assumption, since no protein value has been measured; cold polystyrene holography (Lu et al., Ultramicroscopy 2026) is also "
    "about 8% below isolated atoms")

# 18 and 19: square panels, level with each other ----------------------------------------------------
swap_picture(18, "Images by method", FIG / "ladder_images.png", 8.72, 4.75,
             "Images of the same region from the five methods at 25, 200 and 800 nm")
set_text(shape(18, "Images show"), shape(18, "Images show").text_frame.text,
         "Same region, one gray scale per row; 3 µm underfocus, no shot noise")
place(shape(18, "Images show"), 0.67, 1.0, 7.5)
pic = S[18].shapes.add_picture(str(FIG / "ladder_contrast.png"), Inches(9.15), Inches(1.33), Inches(3.95), Inches(4.75))
pic.name = "Contrast vs thickness"
pic._element.nvPicPr.cNvPr.set("descr", "Image contrast of each method over absorptive multislice, against lamella thickness")
head = copy.deepcopy(shape(18, "Images show")._element)
shape(18, "Images show")._element.addnext(head)
head.nvSpPr.cNvPr.set("id", str(max(s.shape_id for s in S[18].shapes) + 1))
head.nvSpPr.cNvPr.set("name", "Chart shows")
set_text(shape(18, "Chart shows"), shape(18, "Images show").text_frame.text, "Contrast / absorptive multislice")
place(shape(18, "Chart shows"), 9.83, 1.0, 3.2)
note(18, "• Contrast images",
     "• Contrast images (intensity over its mean, minus 1) of the same 300 × 300 Å region of the benchmark cell, low-pass about 7 Å "
     "for display; 25, 200 and 800 nm lamellae about the same mid-plane")
note(18, "• 800 nm: rms contrast",
     "• 800 nm: rms contrast against absorptive multislice is 2.0× for weak phase, 2.0× for single scattering, 1.0× for strong phase "
     "and 1.0× for multislice (chart on the right, same region, all six thicknesses; 1.1× at 200 nm and 1.3× at 400 nm for the first "
     "two). Weak phase and single scattering are first order, so scattering never depletes their unscattered beam and the contrast "
     "keeps growing with thickness")
note(18, "• Strong phase looks similar",
     "• Strong phase looks similar at 800 nm, but its fine detail is wrong: correlation 0.55, difference 0.95 of the image rms; the "
     "next slide, 'Physics: Error of Each Forward Model', shows it")

swap_picture(19, "Differences by method", FIG / "ladder_diff.png", 7.21, 4.75,
             "Image of each method minus absorptive multislice at 25, 200 and 800 nm")
swap_picture(19, "Error vs thickness", FIG / "ladder_error.png", 5.45, 4.75,
             "Error over the shot noise of one tilt against lamella thickness, in three resolution bands")
note(19, "• Panels:", "• Panels: the same region and the same place on the slide as 'Physics: Images from Each Method'")

# 33: less text --------------------------------------------------------------------------------------
ROWS = [
    ("Benchmark", "Model errors should be less than 10% of the shot noise of one tilt",
     "When averaging *N* particles, model errors should be less than 10% / *N*"),
    ("Sample", "We need atomic water and proteins to simulate helices and side chains",
     "Bonding and charged residues are small effects, but they matter for averages"),
    ("Physics", "Multislice is accurate for all thicknesses we tested, from 25 to 800 nm",
     "Projection and single scattering are not accurate enough above 155 nm"),
    ("Beam effects", "We should include radiation damage and water motion in the tilt series",
     "Leaving them out gives errors up to 46% of the shot noise at 100 nm"),
]
bullet = copy.deepcopy(shape(33, "Take-away")._element)
header = copy.deepcopy(shape(33, "Card 1 head")._element)
tree = S[33].shapes._spTree
for sh in list(S[33].shapes):
    if sh != S[33].shapes.title:
        tree.remove(sh._element)
sid = 20


def add(el, name, x, y, w, h):
    global sid
    el = copy.deepcopy(el)
    tree.append(el)
    sid += 1
    el.nvSpPr.cNvPr.set("id", str(sid))
    el.nvSpPr.cNvPr.set("name", name)
    sh = S[33].shapes[-1]
    place(sh, x, y, w, h)
    el.txBody.find(qn("a:bodyPr")).set("anchor", "t")
    return sh


STEP, Y0 = 1.28, 1.28
for k, (name, *lines) in enumerate(ROWS):
    y = Y0 + k * STEP
    sh = add(header, name, 0.35, y, 2.4, 0.5)
    set_text(sh, "Physics: how the beam scatters", name)
    par = sh.text_frame.paragraphs[0]
    par.runs[0].font.size = Pt(24)
    sh = add(bullet, name + " lines", 2.95, y - 0.06, 10.1, 1.0)
    p0 = sh.text_frame.paragraphs[0]._p
    run = copy.deepcopy(p0.findall(qn("a:r"))[0])
    for r in p0.findall(qn("a:r")):
        p0.remove(r)
    p1 = copy.deepcopy(p0)
    p0.addnext(p1)
    for p, text in zip((p0, p1), lines):
        end = p.find(qn("a:endParaRPr"))
        for j, part in enumerate(text.split("*")):      # *N* in the italic math font, as in the rest of the deck
            if not part:
                continue
            r = copy.deepcopy(run)
            r.find(qn("a:t")).text = part
            if j % 2:
                r.rPr.set("i", "1")
                r.rPr.find(qn("a:latin")).set("typeface", "Cambria Math")
            (end.addprevious if end is not None else p.append)(r)

prs.save(sys.argv[2])
print("saved", sys.argv[2])
