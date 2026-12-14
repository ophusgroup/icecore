"""Flag every paragraph in a word-wrapped text box that would wrap: python3 check_lines.py deck.pptx

check_text.py (Talks/2026_ACOM_Covalent) measures titles and bulleted lines only; the v05 slides put plain
sentences at the top and a take-home line at the bottom, so this measures every paragraph of every wrapped
text box, with Arial, Georgia and Cambria (for Cambria Math runs) at their real widths.
"""
import sys

from PIL import ImageFont
from pptx import Presentation
from pptx.oxml.ns import qn

SUP = "/System/Library/Fonts/Supplemental/"
OFFICE = "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/"
FILES = {("Arial", False, False): SUP + "Arial.ttf", ("Arial", True, False): SUP + "Arial Bold.ttf",
         ("Arial", False, True): SUP + "Arial Italic.ttf", ("Arial", True, True): SUP + "Arial Bold Italic.ttf",
         ("Georgia", False, False): SUP + "Georgia.ttf", ("Georgia", True, False): SUP + "Georgia Bold.ttf",
         ("Georgia", False, True): SUP + "Georgia Italic.ttf",
         ("Cambria", False, False): OFFICE + "Cambria.ttc", ("Cambria", False, True): OFFICE + "Cambriai.ttf",
         ("Cambria", True, False): OFFICE + "Cambriab.ttf", ("Cambria", True, True): OFFICE + "Cambriaz.ttf"}
_cache = {}


def width(text, name, bold, italic, size):
    name = "Cambria" if name and name.startswith("Cambria") else ("Georgia" if name == "Georgia" else "Arial")
    key = (name, bold, italic, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(FILES[(name, bold, italic)], int(size * 20))
    return _cache[key].getlength(text) / 20 / 72


def main(path):
    prs = Presentation(path)
    bad = 0
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if not sh.has_text_frame or not sh.text_frame.word_wrap or sh == s.shapes.title:
                continue
            tf = sh.text_frame
            ins = (tf.margin_left + tf.margin_right) / 914400
            for p in tf.paragraphs:
                pPr = p._p.pPr
                marl = int(pPr.get("marL", "0")) / 914400 if pPr is not None else 0.0
                avail = sh.width / 914400 - ins - marl
                w = 0.0
                for r in p.runs:
                    f = r.font
                    size = f.size.pt if f.size else 18
                    sub = r._r.rPr is not None and r._r.rPr.get("baseline") not in (None, "0")
                    w += width(r.text, f.name, bool(f.bold), bool(f.italic), size * (0.66 if sub else 1.0))
                if w > avail:
                    bad += 1
                    print(f"slide {i} {w:5.2f} / {avail:5.2f} in: {p.text}")
    print(f"{bad} lines would wrap")


if __name__ == "__main__":
    main(sys.argv[1])
