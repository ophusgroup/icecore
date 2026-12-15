"""Flag shapes that break the bottom rule (CONVENTIONS.md): content above 6.12 in, one take-home box at top
6.24 in, height 0.56 in. python3 check_layout.py deck.pptx"""
import sys

from pptx import Presentation

E = 914400
CONTENT_BOTTOM, TH_TOP, TH_H = 6.12, 6.24, 0.56


def check(path):
    bad = 0
    for i, s in enumerate(Presentation(path).slides, 1):
        th = 0
        for sh in s.shapes:
            if sh == s.shapes.title:
                continue
            top, bot = sh.top / E, (sh.top + sh.height) / E
            if abs(top - TH_TOP) < 0.005 and abs(sh.height / E - TH_H) < 0.005:
                th += 1
                continue
            if bot > CONTENT_BOTTOM + 1e-3:
                bad += 1
                txt = sh.text_frame.text[:60] if sh.has_text_frame else sh.shape_type
                print(f"slide {i}: bottom {bot:.2f} in > {CONTENT_BOTTOM}: {txt!r}")
        if th != 1:
            bad += 1
            print(f"slide {i}: {th} take-home boxes at top {TH_TOP}, height {TH_H}")
    print(bad, "layout problems")


if __name__ == "__main__":
    check(sys.argv[1])
