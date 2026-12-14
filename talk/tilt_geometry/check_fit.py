"""Check every text box of a deck against the real font widths, and look for text that overlaps other text.

    /Users/cophus/miniconda3/bin/python3 check_fit.py deck.pptx [slide ...]

Widths come from the Arial and Cambria Math font files (Cambria Math from PowerPoint's own fonts), so they match
PowerPoint rather than Quick Look. A box is flagged when its text needs more than 97% of the width inside its
margins; two text boxes are flagged when the ink extents of their text overlap.
"""
import sys

from PIL import ImageFont
from pptx import Presentation
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn

SUP = "/System/Library/Fonts/Supplemental/"
CAMBRIA = "/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts/"
_cache = {}


def font(name, bold, italic, size):
    key = (name, bold, italic, size)
    if key not in _cache:
        if name == "Cambria Math":
            f = (CAMBRIA + "Cambriai.ttf", 0) if italic else (CAMBRIA + "Cambria.ttc", 1)
        elif name == "Georgia":
            f = (SUP + ("Georgia Bold.ttf" if bold else "Georgia.ttf"), 0)
        else:
            f = (SUP + {(0, 0): "Arial.ttf", (1, 0): "Arial Bold.ttf", (0, 1): "Arial Italic.ttf",
                        (1, 1): "Arial Bold Italic.ttf"}[(int(bold), int(italic))], 0)
        _cache[key] = ImageFont.truetype(f[0], size * 20, index=f[1])
    return _cache[key]


def para_width(p, default=18):
    w = 0.0
    for r in p.runs:
        f = r.font
        size = f.size.pt if f.size else default
        name = f.name or "Arial"
        w += max(font(name, bool(f.bold), bool(f.italic), size).getlength(r.text),
                 font(name, bool(f.bold), False, size).getlength(r.text)) / 20 / 72
    return w


def line_h(p, default=18):
    ln = p._p.pPr.find(qn("a:lnSpc")) if p._p.pPr is not None else None
    size = max((r.font.size.pt for r in p.runs if r.font.size), default=default)
    if ln is not None and ln.find(qn("a:spcPts")) is not None:
        return int(ln.find(qn("a:spcPts")).get("val")) / 100 / 72
    pct = int(ln.find(qn("a:spcPct")).get("val")) / 100000 if ln is not None else 1.0
    return pct * 1.2 * size / 72


def extents(sh):
    tf = sh.text_frame
    x, y, w, h = (v / 914400 for v in (sh.left, sh.top, sh.width, sh.height))
    ml, mr = tf.margin_left / 914400, tf.margin_right / 914400
    mt, mb = tf.margin_top / 914400, tf.margin_bottom / 914400
    out, total = [], 0.0
    for p in tf.paragraphs:
        if not p.runs:
            continue
        pPr = p._p.pPr
        marl = int(pPr.get("marL", "0")) / 914400 if pPr is not None else 0
        avail = w - ml - mr - marl
        tw = para_width(p)
        lines = 1 if not tf.word_wrap else max(1, -int(-tw // avail))
        al = p.alignment
        if al == PP_ALIGN.RIGHT:
            x0 = x + w - mr - min(tw, avail)
        elif al == PP_ALIGN.CENTER:
            x0 = x + ml + (w - ml - mr - min(tw, avail)) / 2
        else:
            x0 = x + ml + marl
        out.append([x0, x0 + min(tw, avail) if tf.word_wrap else x0 + tw, lines * line_h(p), tw / avail, p.text])
        total += lines * line_h(p)
    anchor = tf.vertical_anchor
    if anchor == MSO_ANCHOR.MIDDLE:
        yy = y + mt + (h - mt - mb - total) / 2
    elif anchor == MSO_ANCHOR.BOTTOM:
        yy = y + h - mb - total
    else:
        yy = y + mt
    for e in out:
        e[2], yy = (yy, yy + e[2]), yy + e[2]
    return out


def main(path, slides=None):
    prs = Presentation(path)
    bad = 0
    for i, s in enumerate(prs.slides, 1):
        if slides and i not in slides:
            continue
        boxes = []
        for sh in s.shapes:
            if not sh.has_text_frame or not sh.text_frame.text.strip():
                continue
            for x0, x1, (y0, y1), fillr, text in extents(sh):
                if fillr > 0.97 and sh.text_frame.word_wrap:
                    bad += 1
                    print(f"slide {i}: {fillr:.2f} of the width: {text}")
                boxes.append((x0, x1, y0 + 0.04, y1 - 0.04, text))
        for a in range(len(boxes)):
            for b in range(a + 1, len(boxes)):
                A, B = boxes[a], boxes[b]
                if A[0] < B[1] and B[0] < A[1] and A[2] < B[3] and B[2] < A[3]:
                    bad += 1
                    print(f"slide {i}: overlap: {A[4]!r} / {B[4]!r}")
    print(f"{bad} problems")


if __name__ == "__main__":
    main(sys.argv[1], [int(v) for v in sys.argv[2:]])
