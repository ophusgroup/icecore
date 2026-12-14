"""Render each slide of a pptx to PNG with Quick Look (it only renders the first slide).

    /Users/cophus/miniconda3/bin/python3 render_slides.py deck.pptx outdir
"""
import subprocess
import sys
from pathlib import Path

from pptx import Presentation


def main(path, outdir):
    out = Path(outdir)
    out.mkdir(parents=True, exist_ok=True)
    n = len(Presentation(path).slides)
    for k in range(n):
        prs = Presentation(path)
        ids = prs.slides._sldIdLst
        for i, sid in enumerate(list(ids)):
            if i != k:
                prs.part.drop_rel(sid.rId)
                ids.remove(sid)
        one = out / f"slide{k + 1}.pptx"
        prs.save(one)
        subprocess.run(["qlmanage", "-t", "-s", "1600", "-o", str(out), str(one)], capture_output=True)
        print(out / f"slide{k + 1}.pptx.png")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
