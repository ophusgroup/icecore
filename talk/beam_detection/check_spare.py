"""Spare width of every wrapping text line: python3 check_spare.py piece.pptx [min_spare_in]

PowerPoint for Mac wraps earlier than our measurement, so top lines and take-home lines need 1 in of spare width
(CONVENTIONS, PowerPoint for Mac check of v07). Each run is measured in its own font: Arial and Georgia from macOS,
Cambria Math from the PowerPoint app (italic runs with Cambria Italic), sub- and superscripts at 66%. Lines in boxes
with word wrap off cannot wrap and are skipped. Prints lines under min_spare_in (default 1.0) and the smallest text
size of each slide.
"""
import sys

from PIL import ImageFont
from pptx import Presentation

SUP = "/System/Library/Fonts/Supplemental/"
DF = "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/"
FILES = {("Arial", False, False): (SUP + "Arial.ttf", 0), ("Arial", True, False): (SUP + "Arial Bold.ttf", 0),
         ("Arial", False, True): (SUP + "Arial Italic.ttf", 0), ("Georgia", False, False): (SUP + "Georgia.ttf", 0),
         ("Cambria Math", False, False): (DF + "Cambria.ttc", 1), ("Cambria Math", False, True): (DF + "Cambriai.ttf", 0)}
EMU = 914400
_f = {}


def width(r):
    name = r.font.name or "Arial"
    key = (name, bool(r.font.bold), bool(r.font.italic))
    if key not in FILES:
        key = (name, False, False) if (name, False, False) in FILES else ("Arial", key[1], False)
    if key not in _f:
        path, idx = FILES[key]
        _f[key] = ImageFont.truetype(path, 400, index=idx)
    size = r.font.size.pt if r.font.size else 18.0
    rpr = r._r.rPr
    if rpr is not None and rpr.get("baseline") not in (None, "0"):
        size *= 0.66
    return _f[key].getlength(r.text) / 400 * size / 72


def main(path, need=1.0):
    bad = 0
    for i, s in enumerate(Presentation(path).slides, 1):
        sizes = []
        for sh in s.shapes:
            if not sh.has_text_frame or sh == s.shapes.title or not sh.text_frame.text.strip():
                continue
            tf = sh.text_frame
            avail = (sh.width - (tf.margin_left or 0) - (tf.margin_right or 0)) / EMU
            for p in tf.paragraphs:
                if not p.text.strip():
                    continue
                sizes += [r.font.size.pt for r in p.runs if r.font.size]
                pPr = p._p.pPr
                room = avail - (int(pPr.get("marL", "0")) / EMU if pPr is not None else 0.0)
                spare = room - sum(width(r) for r in p.runs)
                if tf.word_wrap is not False and spare < need:
                    bad += 1
                    print(f"slide {i} spare {spare:5.2f} in of {room:5.2f}: {p.text[:80]}")
        print(f"slide {i} smallest text {min(sizes):g} pt")
    print(f"{bad} lines under {need:g} in of spare width")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.0) else 0)
