#!/bin/zsh
# Rebuild every hero figure, the movie and the pptx piece from one forward run.
#   ./make_all.sh                                   # benchmark run cell1000s_rowc (default)
#   ./make_all.sh /path/to/runs/cell2000_hero 50    # another run folder or tag, scale bar 50 nm
#   HOLD=0.3 ./make_all.sh cell1000_movie            # many thicknesses: 0.3 s per movie step
#   SCENE_ROOT=<local snapshot> ./make_all.sh cell2000_hero 50
#        # images rendered on mallard and copied to $ICECORE_DATA/talk/hero/cell2000_hero: no run folder
#        # here, so rendering is skipped; SCENE_ROOT points at a local copy of the scene snapshot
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
RUNDIR=$($PY -c "import common as C; print(C.run_dir('$RUN'))")
CACHE=$($PY -c "import common as C; print(C.cache_dir('$TAG'))")
ALONE=()
if [[ -d $RUNDIR/seed1 ]]; then
  $PY render_images.py $RUN --seed seed1 --device $DEVICE --tag $TAG
  if [[ -d $RUNDIR/target_seed1 ]]; then
    $PY render_images.py $RUN --seed target_seed1 --device $DEVICE --tag ${TAG}_target
  fi
else
  [[ -f $CACHE/meta.json ]] || { echo "no run folder $RUNDIR and no rendered images in $CACHE"; exit 1; }
  echo "using images rendered elsewhere: $CACHE"
fi
[[ -f ${CACHE}_target/meta.json ]] && ALONE=(--alone ${TAG}_target)
$PY target_models.py $TAG ${SCENE_ROOT:+--scene-root} ${SCENE_ROOT:+$SCENE_ROOT}
$PY fig_sweep.py $TAG --bar $BAR --out $FIGS/fig_sweep.png
$PY fig_zoom.py $TAG $ALONE --out $FIGS/fig_zoom.png
$PY make_movie.py $TAG --out $FIGS/hero_sweep.mp4 ${HOLD:+--hold} ${HOLD:+$HOLD}
$PPTX_PY build_slides.py v01 ${ALONE:+--alone}
$PPTX_PY ~/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent/check_text.py \
  ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/20261215_CZI_cryoET_hero_v01.pptx
