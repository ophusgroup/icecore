#!/bin/zsh
# Rebuild every hero figure, the movie and the pptx piece from one forward run.
#   ./make_all.sh                                   # benchmark run cell1000s_rowc (default)
#   ./make_all.sh /path/to/runs/cell2000_hero 50    # another run folder or tag, scale bar 50 nm
# Writes the default figure names in Talks/2026_CZI_cryoET/hero/, so the piece always shows the last run made.
# PY needs numpy, torch, matplotlib, Pillow; ffmpeg must be on the PATH; PPTX_PY needs python-pptx.
set -e
cd "${0:A:h}"
RUN=${1:-cell1000s_rowc}
BAR=${2:-20}
PY=${PY:-/Users/cophus/repos/tempest/.venv/bin/python}
PPTX_PY=${PPTX_PY:-/Users/cophus/miniconda3/bin/python3}
DEVICE=${DEVICE:-cpu}
FIGS=${HERO_FIGS:-$HOME/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/hero}
TAG=${RUN:t}
$PY render_images.py $RUN --seed seed1 --device $DEVICE --tag $TAG
$PY target_models.py $TAG
ALONE=()
if [[ -d $($PY -c "import common as C; print(C.run_dir('$RUN'))")/target_seed1 ]]; then
  $PY render_images.py $RUN --seed target_seed1 --device $DEVICE --tag ${TAG}_target
  ALONE=(--alone ${TAG}_target)
fi
$PY fig_sweep.py $TAG --bar $BAR --out $FIGS/fig_sweep.png
$PY fig_zoom.py $TAG $ALONE --out $FIGS/fig_zoom.png
$PY make_movie.py $TAG --out $FIGS/hero_sweep.mp4
$PPTX_PY build_slides.py v01 ${ALONE:+--alone}
$PPTX_PY ~/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent/check_text.py \
  ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/20261215_CZI_cryoET_hero_v01.pptx
