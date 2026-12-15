"""Read the bottom take-home line of every main-line slide of the assembled deck, for take_home.md.

    /Users/cophus/miniconda3/bin/python3 deck_lines.py [--deck path/to/20261215_CZI_cryoET_DigitalTwin_vNN.pptx]

The bottom line is the lowest bulleted text box in the bottom part of the slide (top below 5.5 in); a box
with two bulleted lines gives both, joined by "; ". Slides without one (title, take-home and
acknowledgement slides) are skipped, and a title that repeats keeps its first slide, as assemble.py does.
Main-line slides are the ones before the Backup Slides divider.
Writes deck_lines.json next to this script; take_home.py turns it into take_home.md.
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
TALK = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET")

def newest_deck():
    decks = [p for p in TALK.glob("20261215_CZI_cryoET_DigitalTwin_v*.pptx") if not p.name.startswith("~$")]
    return max(decks, key=lambda p: int(re.search(r"_v(\d+)\.pptx$", p.name).group(1)))


def bottom_line(slide):
    best = None
    for sh in slide.shapes:
        if not sh.has_text_frame or sh == slide.shapes.title or sh.top is None or sh.top < 5.5 * 914400:
            continue
        paras = [p for p in sh.text_frame.paragraphs if p.text.strip()]
        if not paras or paras[0]._p.pPr is None or paras[0]._p.pPr.find(qn("a:buChar")) is None:
            continue
        if best is None or sh.top > best[0]:
            best = (sh.top, "; ".join(p.text.strip() for p in paras))
    return best[1] if best else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--deck", default=None)
    a = ap.parse_args()
    deck = Path(a.deck) if a.deck else newest_deck()
    prs = Presentation(deck)
    slides = list(prs.slides)
    out, seen = [], set()
    for i, s in enumerate(slides):
        title = " ".join(s.shapes.title.text_frame.text.split()) if s.shapes.title is not None else ""
        if title.startswith("Backup Slides"):
            break
        line = bottom_line(s)
        if not line or title in seen or title.startswith("Take Home Messages"):
            continue
        seen.add(title)
        out.append(dict(slide=i + 1, title=title, line=line))
    version = re.search(r"_(v\d+)\.pptx$", deck.name).group(1)
    (HERE / "deck_lines.json").write_text(json.dumps(dict(deck=deck.name, version=version, lines=out),
                                                     indent=1, ensure_ascii=False))
    for o in out:
        print(o["slide"], o["title"], "|", o["line"])


if __name__ == "__main__":
    main()
