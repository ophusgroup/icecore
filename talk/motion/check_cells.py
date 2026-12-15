"""Flag table-cell paragraphs wider than the cell less default insets (0.1 in each side): check_cells.py deck.pptx"""
import sys
sys.path.insert(0, "/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent")
import check_text as ct
from pptx import Presentation
prs = Presentation(sys.argv[1]); bad = 0
for si, sl in enumerate(prs.slides, 1):
    for sh in sl.shapes:
        if not sh.has_table: continue
        T = sh.table; cw = [c.width / 914400 for c in T.columns]
        for i, row in enumerate(T.rows):
            for j, c in enumerate(row.cells):
                if c.is_spanned: continue
                w = sum(cw[j:j + c.span_width]) - 0.2
                for p in c.text_frame.paragraphs:
                    runs = [(r.text, r.font.name or "Arial", bool(r.font.bold), r.font.size.pt) for r in p.runs if r.text]
                    if runs and ct.width_in(runs) > w:
                        bad += 1; print(f"slide {si} r{i} c{j}: {ct.width_in(runs):.2f} > {w:.2f}: {''.join(r[0] for r in runs)}")
print(bad, "cell lines would wrap")
