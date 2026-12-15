"""Layout audit for the talk deck rules (talk/deck/CONVENTIONS.md, e76ec2a): check_layout.py deck.pptx

Flags: content below 6.12 in, take-home not at 6.24 in / 0.56 in, runs under 12 pt (tables included), long lines with
less than 1 in of spare width (lines over 8 in; shorter ones 8%), table-cell lines with less than 8% spare width (default insets 0.1 in each side).
"""
import sys

sys.path.insert(0, "/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent")
import check_text as ct
from pptx import Presentation
from pptx.util import Pt

E = 914400
LOGO_Y, BOTTOM, TAKE_TOP, TAKE_H, MIN_PT, SPARE, CELL_SLACK = 6.97, 6.12, 6.24, 0.56, 12, 1.0, 0.08


def runs_of(p, default):
    """(text, font, bold, size); fonts without a metric file (Cambria Math) are measured as Arial."""
    out = []
    for r in p.runs:
        if r.text:
            n, b = r.font.name or "Arial", bool(r.font.bold)
            out.append((r.text, n if (n, b) in ct.FILES else "Arial", b, r.font.size.pt if r.font.size else default))
    return out


def main(path):
    prs = Presentation(path)
    bad = 0

    def flag(msg):
        nonlocal bad
        bad += 1
        print(msg)
    for si, s in enumerate(prs.slides, 1):
        for sh in s.shapes:
            if sh == s.shapes.title or sh.is_placeholder:
                continue
            y0, y1 = sh.top / E, (sh.top + sh.height) / E
            take = sh.has_text_frame and any(p._p.pPr is not None and p._p.pPr.find(
                "{http://schemas.openxmlformats.org/drawingml/2006/main}buFont") is not None
                for p in sh.text_frame.paragraphs)
            if take:
                if abs(y0 - TAKE_TOP) > 0.01 or abs(y1 - y0 - TAKE_H) > 0.01:
                    flag(f"slide {si}: take-home at {y0:.2f}, height {y1 - y0:.2f} in")
            elif y1 > BOTTOM + 0.005:
                flag(f"slide {si}: {sh.name} ends at {y1:.2f} in: {sh.text_frame.text[:50] if sh.has_text_frame else ''}")
            if sh.has_text_frame:
                tf = sh.text_frame
                li = (tf.margin_left + tf.margin_right) / E
                for p in tf.paragraphs:
                    rs = runs_of(p, 18)
                    if not rs:
                        continue
                    for t, _, _, sz in rs:
                        if sz < MIN_PT:
                            flag(f"slide {si}: {sz:.0f} pt: {t[:60]}")
                    marL = int(p._p.pPr.get("marL", 0)) / E if p._p.pPr is not None else 0
                    avail = sh.width / E - li - marL
                    w = ct.width_in(rs)
                    need = SPARE if w > 8 else CELL_SLACK * w
                    if w > avail - need:
                        flag(f"slide {si}: {w:.2f} in on {avail:.2f} in (needs {need:.2f} spare): {''.join(r[0] for r in rs)[:80]}")
            if sh.has_table:
                T = sh.table
                cw = [c.width / E for c in T.columns]
                for i, row in enumerate(T.rows):
                    for j, c in enumerate(row.cells):
                        if c.is_spanned:
                            continue
                        w_av = sum(cw[j:j + c.span_width]) - 0.2
                        for p in c.text_frame.paragraphs:
                            rs = runs_of(p, 18)
                            if not rs:
                                continue
                            if any(r[3] < MIN_PT for r in rs):
                                flag(f"slide {si} cell r{i} c{j}: under {MIN_PT} pt: {''.join(r[0] for r in rs)[:50]}")
                            if ct.width_in(rs) > w_av * (1 - CELL_SLACK):
                                flag(f"slide {si} cell r{i} c{j}: {ct.width_in(rs):.2f} on {w_av:.2f} in: {''.join(r[0] for r in rs)[:50]}")
    print(bad, "layout problems")
    return bad


if __name__ == "__main__":
    sys.exit(1 if main(sys.argv[1]) else 0)
