#!/bin/zsh
# Rebuild every hero figure, the movie and the pptx piece.
#   HOLD=0.3 ./make_all.sh                       # movie from cell1000_movie (31 thicknesses, isolated atoms, default)
#   ./make_all.sh cell1000s_rowc 20              # another run folder or tag for the movie, sweep scale bar 20 nm
#   SWEEP_TAG=<rendered tag> ./make_all.sh       # another rendered tag for the sweep (default <NOISE_RUN>_s1)
#   NOISE_RUN=<run> ./make_all.sh                # noise grids from water seeds 1 and 2 of <run> (default cell1000mip_rowc)
#   ONLY=noise ./make_all.sh                     # noise grids and the pptx only; sweep and movie files untouched
# Movie: images rendered from <RUN>/seed1 here, or (no run folder here) rendered on mallard and copied
#   to $ICECORE_DATA/talk/hero/<RUN>.
# Noise grids (one per target): seeds 1 and 2 of NOISE_RUN rendered here to <NOISE_RUN>_s1 and _s2; both seeds
#   must come from one run on one machine. SCENE_ROOT is the local copy of the scene snapshot that run used.
# On this Mac, rendering stays on the CPU (DEVICE=cpu): no GPU job here while the forward runs go.
# Writes the default figure names in Talks/2026_CZI_cryoET/hero/, so the piece always shows the last run made.
# PY needs numpy, torch, matplotlib, Pillow; ffmpeg must be on the PATH; PPTX_PY needs python-pptx.
set -e
cd "${0:A:h}"
RUN=${1:-cell1000_movie}
BAR=${2:-20}
NOISE_RUN=${NOISE_RUN:-cell1000mip_rowc}
PY=${PY:-/Users/cophus/repos/tempest/.venv/bin/python}
PPTX_PY=${PPTX_PY:-/Users/cophus/miniconda3/bin/python3}
DEVICE=${DEVICE:-cpu}
SCENE_ROOT=${SCENE_ROOT:-$HOME/data/icecore/forward/scene_snapshots/cell1000_0c86c335}
[[ $(uname) == Darwin && $DEVICE != cpu ]] && { echo "no GPU rendering on this Mac: use DEVICE=cpu"; exit 1; }
FIGS=${HERO_FIGS:-$HOME/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/hero}
TAG=${RUN:t}
RUNDIR=$($PY -c "import common as C; print(C.run_dir('$RUN'))")
CACHE=$($PY -c "import common as C; print(C.cache_dir('$TAG'))")
if [[ $ONLY == noise ]]; then
  echo "noise grids only"
elif [[ -d $RUNDIR/seed1 ]]; then
  $PY render_images.py $RUN --seed seed1 --device $DEVICE --tag $TAG
else
  [[ -f $CACHE/meta.json ]] || { echo "no run folder $RUNDIR and no rendered images in $CACHE"; exit 1; }
  echo "using images rendered elsewhere: $CACHE"
fi
NRUNDIR=$($PY -c "import common as C; print(C.run_dir('$NOISE_RUN'))")
NTAG=${NOISE_RUN:t}
for s in 1 2; do
  if [[ -d $NRUNDIR/seed$s ]]; then
    $PY render_images.py $NOISE_RUN --seed seed$s --device $DEVICE --tag ${NTAG}_s$s
  fi
done
$PY target_models.py ${NTAG}_s1 --scene-root $SCENE_ROOT
$PY fig_targets.py --a ${NTAG}_s1 --b ${NTAG}_s2
if [[ $ONLY != noise ]]; then
  $PY fig_sweep.py ${SWEEP_TAG:-${NTAG}_s1} --bar $BAR --out $FIGS/fig_sweep.png
  $PY make_movie.py $TAG --out $FIGS/hero_sweep.mp4 ${HOLD:+--hold} ${HOLD:+$HOLD}
fi
$PPTX_PY build_slides.py v01
$PPTX_PY ~/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent/check_text.py \
  ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/20261215_CZI_cryoET_hero_v01.pptx
