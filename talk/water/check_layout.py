"""Layout check for the water piece: python3 check_layout.py piece.pptx

Measures every paragraph of every text box with the real Arial and Georgia font files (check_text.py only measures
bullets) and flags:
  WRAP    a paragraph wider than its box minus the insets (it would wrap in PowerPoint)
  SMALL   text under 12.5 pt (deck rule, Dec 14)
  LOW     content whose bottom is below 6.12 in, other than the take-home line (CONVENTIONS, Dec 14)
  TAKE    a take-home line (shape named "Take home") that is not at top 6.24 in, height 0.56 in, or is missing
Text height is estimated as 1.2 x the font size per line plus the insets, so LOW is a guide for text boxes.
"""
import sys

from PIL import ImageFont
from pptx import Presentation
from pptx.util import Emu

SUP = "/System/Library/Fonts/Supplemental/"
FILES = {("Georgia", False): "Georgia.ttf", ("Georgia", True): "Georgia Bold.ttf",
         ("Arial", False): "Arial.ttf", ("Arial", True): "Arial Bold.ttf"}
EMU = 914400
_cache = {}


def width_in(text, name, bold, size):
    key = (name, bold, size)
    if key not in _cache:
        _cache[key] = ImageFont.truetype(SUP + FILES[(name, bold)], int(size * 20))
    return _cache[key].getlength(text) / 20 / 72


def main(path):
    prs = Presentation(path)
    bad = 0
    for i, s in enumerate(prs.slides, 1):
        title = s.shapes.title
        n_take = 0
        for sh in s.shapes:
            name = sh.name or ""
            bottom = (sh.top + sh.height) / EMU
            if name == "Take home":
                n_take += 1
                if abs(sh.top / EMU - 6.24) > 0.005 or abs(sh.height / EMU - 0.56) > 0.005:
                    bad += 1
                    print(f"slide {i} TAKE  top {sh.top / EMU:.2f} height {sh.height / EMU:.2f}")
            if sh == title:
                continue
            if not sh.has_text_frame:
                if bottom > 6.12:
                    bad += 1
                    print(f"slide {i} LOW   {name}: bottom {bottom:.2f} in")
                continue
            tf = sh.text_frame
            avail = (sh.width - (tf.margin_left or 0) - (tf.margin_right or 0)) / EMU
            height = ((tf.margin_top or 0) + (tf.margin_bottom or 0)) / EMU
            for p in tf.paragraphs:
                runs = [(r.text, r.font.name if r.font.name in ("Arial", "Georgia") else "Arial", bool(r.font.bold),
                         r.font.size.pt if r.font.size else 18.0) for r in p.runs]
                for t, n, b, z in runs:                # empty spacer runs count too: PowerPoint shows their size
                    if z < 12.5:
                        bad += 1
                        print(f"slide {i} SMALL {z:g} pt: {t[:60]!r}")
                if not runs or not p.text.strip():
                    if runs:
                        height += 1.2 * max(r[3] for r in runs) / 72
                    continue
                w = sum(width_in(*r) for r in runs)
                marl = int(p._p.pPr.get("marL", "0")) / EMU if p._p.pPr is not None else 0.0
                if tf.word_wrap and w > avail - marl:
                    bad += 1
                    print(f"slide {i} WRAP  {w:5.2f} / {avail - marl:5.2f} in: {p.text}")
                spc = p.space_before.pt if p.space_before is not None else 0.0
                height += 1.2 * max(r[3] for r in runs) / 72 + spc / 72
            if name != "Take home" and tf.text.strip() and sh.top / EMU + height > 6.12:
                bad += 1
                print(f"slide {i} LOW   text bottom {sh.top / EMU + height:.2f} in: {tf.text[:60]!r}")
        if n_take != 1:
            bad += 1
            print(f"slide {i} TAKE  {n_take} take-home lines, want one")
    print(f"{bad} layout problems")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
