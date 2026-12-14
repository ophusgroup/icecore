"""Write a copy of a deck that keeps one slide, for Quick Look rendering: python3 one_slide.py deck.pptx k out.pptx"""
import sys

from pptx import Presentation


def keep_one(src, k, dst):
    prs = Presentation(src)
    ids = prs.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids), 1))):
        if i != k:
            prs.part.drop_rel(sld.rId)
            ids.remove(sld)
    prs.save(dst)


if __name__ == "__main__":
    keep_one(sys.argv[1], int(sys.argv[2]), sys.argv[3])
