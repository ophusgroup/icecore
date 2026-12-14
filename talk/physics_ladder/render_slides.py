"""Render each slide of a pptx to PNG with Quick Look (first-slide only), via one-slide copies.

    /Users/cophus/miniconda3/bin/python3 render_slides.py DECK.pptx OUTDIR
"""
import subprocess
import sys
from pathlib import Path

from pptx import Presentation

deck, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
n = len(Presentation(str(deck)).slides)
for k in range(n):
    prs = Presentation(str(deck))
    ids = prs.slides._sldIdLst
    for i, sid in reversed(list(enumerate(list(ids)))):
        if i != k:
            prs.part.drop_rel(sid.rId)
            ids.remove(sid)
    one = out / f"slide{k + 1:02d}.pptx"
    prs.save(str(one))
    subprocess.run(["qlmanage", "-t", "-s", "1600", "-o", str(out), str(one)], capture_output=True)
    print(out / f"slide{k + 1:02d}.pptx.png")
