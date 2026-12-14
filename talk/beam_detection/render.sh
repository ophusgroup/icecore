#!/bin/zsh
# Render every slide of a deck to PNG with Quick Look: ./render.sh deck.pptx outdir
deck=$1; out=$2; mkdir -p $out
n=$(/Users/cophus/miniconda3/bin/python3 -c "from pptx import Presentation; print(len(Presentation('$deck').slides))")
for k in $(seq 1 $n); do
  /Users/cophus/miniconda3/bin/python3 "$(dirname $0)/one_slide.py" "$deck" $k $out/s$k.pptx
  qlmanage -t -s 1600 -o $out $out/s$k.pptx >/dev/null 2>&1
done
ls $out/*.png
