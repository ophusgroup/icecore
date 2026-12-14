#!/bin/zsh
# Render every slide of a deck to PNG with Quick Look: ./render.sh deck.pptx outdir
deck=$1; out=$2; mkdir -p $out
PY=/Users/cophus/miniconda3/bin/python3
n=$($PY -c "from pptx import Presentation; print(len(Presentation('$deck').slides))")
for k in $(seq 1 $n); do
  $PY -c "
import sys
from pptx import Presentation
prs = Presentation(sys.argv[1]); ids = prs.slides._sldIdLst
for i, s in reversed(list(enumerate(list(ids), 1))):
    if i != int(sys.argv[2]):
        prs.part.drop_rel(s.rId); ids.remove(s)
prs.save(sys.argv[3])" "$deck" $k $out/s$k.pptx
  qlmanage -t -s 1600 -o $out $out/s$k.pptx >/dev/null 2>&1
done
ls $out/*.png
