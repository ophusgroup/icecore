"""Flag any text box line (labels, table cells, bullets) wider than its box: python3 check_labels.py deck.pptx

Uses the font measurement of Talks/2026_ACOM_Covalent/check_text.py (real Arial and Georgia files).
Run check_text.py as well for titles.
"""
import sys

from pptx import Presentation

sys.path.insert(0, "/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent")
from check_text import para_runs, width_in  # noqa: E402


def main(path):
    prs = Presentation(path)
    bad = 0
    for i, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if not sh.has_text_frame or sh == s.shapes.title or not sh.text_frame.word_wrap:
                continue
            tf = sh.text_frame
            ins = (tf.margin_left + tf.margin_right) / 914400
            for p in tf.paragraphs:
                runs = para_runs(p, 18, "Arial")
                if not runs or not p.text.strip():
                    continue
                pPr = p._p.pPr
                marl = int(pPr.get("marL", "0")) / 914400 if pPr is not None else 0.0
                avail = sh.width / 914400 - ins - marl
                w = width_in(runs)
                if w > 0.95 * avail:          # margin: PowerPoint and Quick Look wrap a little early
                    bad += 1
                    print(f"slide {i} {w:5.2f} / {avail:5.2f} in: {p.text}")
    print(f"{bad} text lines would wrap")


if __name__ == "__main__":
    main(sys.argv[1])
