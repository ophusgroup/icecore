#!/bin/zsh
# Render each slide of the piece to PNG (Quick Look draws only the first slide, so make one-slide copies),
# then run check_text.py. Previews go to Talks/2026_CZI_cryoET/recommendations/.
#   ./render.sh [vNN]
set -e
V=${1:-v01}
PY=/Users/cophus/miniconda3/bin/python3
TALK="$HOME/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
DECK="$TALK/20261215_CZI_cryoET_recommendations_$V.pptx"
OUT="$TALK/recommendations"
TMP=$(mktemp -d)
mkdir -p "$OUT"
$PY - "$DECK" "$TMP" <<'EOF'
import sys
from pptx import Presentation
deck, tmp = sys.argv[1], sys.argv[2]
n = len(Presentation(deck).slides)
for k in range(n):
    p = Presentation(deck)
    ids = p.slides._sldIdLst
    for i, sld in reversed(list(enumerate(list(ids)))):
        if i != k:
            p.part.drop_rel(sld.rId)
            ids.remove(sld)
    p.save(f"{tmp}/slide{k + 1}.pptx")
EOF
for f in "$TMP"/slide*.pptx; do
  qlmanage -t -s 2000 -o "$TMP" "$f" >/dev/null 2>&1
  b=$(basename "$f" .pptx)
  mv "$TMP/$b.pptx.png" "$OUT/preview_${V}_$b.png"
done
rm -rf "$TMP"
ls "$OUT"/preview_${V}_*.png
$PY "$HOME/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent/check_text.py" "$DECK"
