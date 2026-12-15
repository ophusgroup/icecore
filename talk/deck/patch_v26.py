"""Deck v26 from v25: optics, charging and 2D potentials on the accuracy slide; one corrected note on bonding.

    /Users/cophus/miniconda3/bin/python3 patch_v26.py SRC OUT
"""
import sys
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches

FIG = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/synthesis/v26_accuracy.png"
prs = Presentation(sys.argv[1])
by = {s.shapes.title.text_frame.text: s for s in prs.slides}


def note(s, start, old, new):
    m = [p for p in s.notes_slide.notes_text_frame.paragraphs if p.text.startswith(start)]
    assert len(m) == 1 and m[0].text.count(old) == 1, (start, len(m))
    txt = m[0].text.replace(old, new)
    m[0].runs[0].text = txt
    for r in m[0].runs[1:]:
        r._r.getparent().remove(r._r)


s = by["Take Home Messages: Accuracy"]
old = next(x for x in s.shapes if x.name == "Accuracy chart")
new = s.shapes.add_picture(str(FIG), Inches(0.3), Inches(1.3), Inches(12.7), Inches(4.85))
new.name = old.name
new._element.nvPicPr.cNvPr.set("descr", "Largest error of each simpler choice over the shot noise of one tilt: physics, sample, optics and beam effects")
old._element.addprevious(new._element)
old._element.getparent().remove(old._element)
TAKE = "We need multislice, atomic water and proteins, the CTF and tilt geometry, damage, and motion"
t = next(x for x in s.shapes if x.name == "Take home").text_frame.paragraphs[0]
before = "".join(r.text for r in t.runs)
t.runs[0].text = TAKE
for r in t.runs[1:]:
    r._r.getparent().remove(r._r)
note(s, "Take home:", before, TAKE)
nt = s.notes_slide.notes_text_frame
nt.add_paragraph().text = ("- Optics, 200 nm, at 20 / 7 / 3 Å (Beam and Detection: Effects by Priority): 0.5% magnification distortion 310% / 110% / 110%, pixel "
                           "by pixel at the corners of a 1 µm field, and 0.70% / 2.2% / 11% after each particle is aligned; no CTF 160% / 98% / 110%; "
                           "thickness of 0° used at 60° tilt 65% / 34% / 30%; detector blur 0.08% / 0.26% / 1.5%; computed before the bonding correction")
nt.add_paragraph().text = ("- Charging, 100 nm: at most 0.03%. 2D potentials: lookup table with 0.25 Å pixels, at most 0.05%; the 2D FFT we use is at most 0.0005%")
b = by["Sample: Bonding and Charged Residues"]
note(b, "- Full DFT", "aspherical bonding density changes 1 to 4 Å maps by 5 to 15% at atoms (IUCrJ 2025)",
     "aspherical bonding density changes maps by 5 to 15% at the atoms at 1 Å resolution, and by more at lower resolution and at charged groups (Kulik et al., IUCrJ 2025)")
prs.save(sys.argv[2])
print("saved", len(prs.slides))
