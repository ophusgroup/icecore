"""Deck v26, charging: the charge of a lamella is not known, so charging is no longer listed as small. Also small wording fixes.

    /Users/cophus/miniconda3/bin/python3 patch_v26_charging.py SRC OUT

Figures: ../motion/charging_range.py then ../motion/fig_charging_range.py (backup), ../motion/fig_motion_error.py, fig_v26.py.
"""
import copy
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
prs = Presentation(sys.argv[1])
by = {s.shapes.title.text_frame.text: s for s in prs.slides}
assert len(by) == len(prs.slides)


def settext(p, txt):
    p.runs[0].text = txt
    for r in p.runs[1:]:
        r._r.getparent().remove(r._r)


def para(s, old, new):
    """Replace one paragraph of a slide, found by its full text; the same take-home line in the notes follows."""
    hit = [p for x in s.shapes if x.has_text_frame for p in x.text_frame.paragraphs if p.text == old]
    assert len(hit) == 1, (old, len(hit))
    settext(hit[0], new)
    if s.has_notes_slide:
        for p in s.notes_slide.notes_text_frame.paragraphs:
            if p.text == "Take home: " + old:
                settext(p, "Take home: " + new)
    return hit[0]


def note(s, old, new):
    hit = [p for p in s.notes_slide.notes_text_frame.paragraphs if old in p.text]
    assert len(hit) == 1 and hit[0].text.count(old) == 1, (old, len(hit))
    settext(hit[0], hit[0].text.replace(old, new))


def addnote(s, txt):
    s.notes_slide.notes_text_frame.add_paragraph().text = txt


def swap(s, old, png, box, alt):
    new = s.shapes.add_picture(str(png), *[Inches(v) for v in box])
    new.name = old.name
    new._element.nvPicPr.cNvPr.set("descr", alt)
    old._element.addprevious(new._element)
    old._element.getparent().remove(old._element)


def shape(s, name):
    return next(x for x in s.shapes if x.name == name)


# ---- charging
s = by["Beam Effects: Motion and Charging"]
para(s, "Charging: lens of focal length 60 mm", "Charging: 60 mm lens (thin ice), lamella not known")
para(s, "Damage, drift, charging: one multiply each, ≈1× (estimate)", "Damage, drift, charge lens: one multiply each, ≈1× (estimate)")
para(s, "Water motion and lamella tilt need 10 frames (≈6× a static tilt); damage and charging do not",
     "Water motion and lamella tilt need 10 frames (≈6×), and lamella charging needs to be measured")
note(s, "charging below 0.001;", "charging 0.0003 for the lens measured in thin ice in holes, not known for a lamella;")
addnote(s, "• Charging: the bar holds only one smooth lens with the charge measured in thin ice (Russo and Henderson 2018). Trapped charges, ejected "
           "secondary electrons and fields that change during the exposure are not in it. 20× that charge, or 0.14 trapped charges per nm³, would "
           "reach 10% of the shot noise of one tilt; see Sample: Charging in the backup slides")
p = shape(s, "Picture 42")
swap(s, p, TALK / "motion/fig_motion_error_v26.png", [v / 914400 for v in (p.left, p.top, p.width, p.height)],
     "Error of a static tilt against 10 frames for damage, water motion, lamella tilt and charging; the charging of a lamella is not known")

s = by["Take Home Messages: Accuracy"]
swap(s, shape(s, "Accuracy chart"), TALK / "synthesis/v26_accuracy.png", (0.3, 1.3, 12.7, 4.85),
     "Largest error of each simpler choice over the shot noise of one tilt; charging is 0.03% in thin ice and unknown for a lamella")
para(s, "We need multislice, atomic water and proteins, the CTF and tilt geometry, damage, and motion",
     "We need multislice, atomic water and proteins, CTF, tilts, damage, motion, and likely charging")
note(s, "- Charging, 100 nm: at most 0.03%.", "- Charging, 100 nm: 0.03% is one smooth lens with the charge measured in thin ice over holes; a lamella has not been measured, "
        "and embedded charges or ejected electrons would make local fields that deflect the beam; about 1 separated charge per 200 energy losses over 41 tilts would reach 10%.")

s = by["Recommendations for the Roadmap"]
b = shape(s, "TextBox 102").text_frame.paragraphs
settext(b[0], "Lamella tilt and charge")
settext(b[1], "during the exposure: not measured")

s = by["Sample: Charging"]
para(s, "A feature 50 nm from the lens center appears shifted by 0.025 Å at 3 µm underfocus",
     "We found no measurement of the charge of a lamella, so we computed the error for a range of charges")
para(s, "A 1 Å shift needs 40× the measured charge, so charging can be left out",
     "One trapped charge per ≈200 energy losses in a series reaches 10% of the shot noise of one tilt")
assert not any(q.text.startswith("Take home: A 1 Å") for q in s.notes_slide.notes_text_frame.paragraphs)
swap(s, shape(s, "Picture 22"), TALK / "synthesis/v26_charging.png", (6.55, 1.9, 6.6, 4.107),
     "Image error against charge for a smooth charge lens and for trapped charges at random positions, with the 10% line")
cost = shape(s, "TextBox 21")
new = copy.deepcopy(cost._element)
cost._element.addprevious(new)
cost.top = Inches(5.64)
line = next(x for x in s.shapes if x._element is new)
line.name, line.top = "Trapped charges", Inches(5.27)
settext(line.text_frame.paragraphs[0], "Trapped charges: random positions, ice permittivity 3.1")
shape(s, "TextBox 18").left = Inches(4.3)
plus = shape(s, "TextBox 12")
for k, (x, y) in enumerate([(0.85, 2.60), (1.55, 3.12), (2.55, 2.62), (4.45, 3.1), (3.35, 2.60)]):
    e = copy.deepcopy(plus._element)
    plus._element.addnext(e)
    q = next(z for z in s.shapes if z._element is e)
    q.name, q.left, q.top = f"Trapped charge {k + 1}", Inches(x), Inches(y)
addnote(s, "• Left chart: the lens of the 60 mm focal length, times a factor, in a 100 nm field of the 100 nm benchmark lamella, after one shift per image is removed. "
           "20× the thin ice charge reaches 10% at 3 Å. The error power of a lens grows with the square of the field, so in an 800 nm field about 2.5× would be enough (estimate)")
addnote(s, "• Right chart: point charges at independent random positions, phase per charge σe / (4π²ε0 εr q²) at spatial frequency q, εr = 3.1, 3 µm underfocus. 10% at 0.15 / 0.27 / 0.14 per nm³ for "
           "20 / 7 / 3 Å. One tilt of 3 e/Å² makes 0.76 energy losses per nm³, 41 tilts make 31, so 0.14 per nm³ is 18% of one tilt or about 1 in 200 of the series")
addnote(s, "• Assumptions: every charge stays, positions are independent, and there is no nearby opposite charge. Pairs that stay close together cancel and give less; "
           "clusters, surface patches and charge at the lamella edges give more. How many charges stay trapped in a lamella is not known")

# ---- proofreading
TXT = [
    ("Example Benchmark: Thicker Lamellae", "Cost: 14 min per run: 8 min making water (32 CPU threads), 6 min for all five models (one L40S)",
     "Cost: 14 min per run, 8 min for the water (32 CPU threads) and 6 min for all models (one L40S)"),
    ("Sample: Protein Representation", "For 3 Å averages of N = 10,000, united atoms exceed 10% / N of the shot noise of one tilt; protein H costs the same",
     "For 3 Å averages above N = 500, united atoms exceed 10% / N of the shot noise of one tilt; protein H costs the same"),
    ("Tilt Series: Geometry and Minimum Volume", "41 tilts of an 800 nm field: 13.9 h on one L40S with 1 Å pixels, good enough for 20 and 7 Å structures",
     "41 tilts of an 800 nm field take 13.9 h on one L40S with 1 Å pixels, enough for 20 and 7 Å structures"),
    ("Surrogates: Bulk Water as a Random Field", "Surrogate water: error under 3% of the shot noise of one tilt, and no bulk water to make",
     "Surrogate water has an error under 3% of the shot noise of one tilt, and needs no bulk water atoms"),
    ("Surrogates: Precomputed Protein Stamps", "1 or 2 stamps per molecule pay off: good enough for 3 Å averages of 100 particles, not 10,000",
     "1 or 2 stamps per molecule are good enough for 3 Å averages of 100 particles, not 10,000"),
    ("Golden Tests for Correctness Validation", "Exact answers and code checks find mistakes, only experiments find missing physics",
     "Exact answers and code checks find mistakes, but only experiments find missing physics"),
    ("Physics: the Multislice Method", "At 800 nm, 33% of electrons scatter more than once: only multislice follows them",
     "At 800 nm, 33% of electrons scatter more than once, and only multislice follows them"),
    ("Beam Effects: Models Over a Tilt Series", "Damage envelope (≈1×); new water per tilt (≈3×, surrogate ≈1×); 10 frames for 3 Å (≈6×)",
     "Use the damage envelope (≈1×), new water per tilt (≈1× to 3×), and 10 frames for 3 Å (≈6×)"),
]
for title, old, new in TXT:
    para(by[title], old, new)
s = prs.slides[1]
para(s, "A digital twin needs a sample model and a forward model, we test the error and cost of both",
     "A digital twin needs a sample model and a forward model, and we test the error and cost of both")
s = by["Beam Effects: Models Over a Tilt Series"]
hit = [r for x in s.shapes if x.has_text_frame for q in x.text_frame.paragraphs for r in q.runs if "specific damage, charge fluctuations" in r.text]
assert len(hit) == 1
hit[0].text = hit[0].text.replace("specific damage, charge fluctuations", "specific damage, trapped charges")
note(by["Beam and Detection: Effects by Priority"], "Sample: Beam Induced Motion and Charging", "Beam Effects: Motion and Charging")
prs.save(sys.argv[2])
print("saved", len(prs.slides))
