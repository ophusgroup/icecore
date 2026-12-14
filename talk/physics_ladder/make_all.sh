#!/bin/zsh
# Rebuild every figure and the pptx piece for one forward run.
#   ./make_all.sh TAG [CROP] [SLICE_TAG]   # e.g. ./make_all.sh cell1000mip_rowc 300 mip
# Needs $ICECORE_DATA/forward/runs/TAG/{analysis.npz,images/,seed*/exit_waves.npz} (times: TAG/cost_table.json,
# else runs/cost_mac) and $ICECORE_DATA/talk/physics_ladder/slice_<SLICE_TAG>_dz*.npz (slice_waves.py)
# with slice_cost_dz_F1024.json (slice_cost_dz.py), both from the mallard job slice_thick_mip.
set -e
cd "${0:A:h}"
TAG=${1:-cell1000m_rowc}
CROP=${2:-300}
SLICE_TAG=${3:-mip}
PY=~/data/icecore/env/scene/bin/python
$PY inelastic_leak.py $TAG
$PY fig_ladder_error.py $TAG
$PY fig_ladder_images.py $TAG $CROP 0.3
$PY fig_ladder_diff.py $TAG $CROP 0.3
$PY fig_backups.py $TAG
$PY fig_convergence_slide.py $SLICE_TAG
$PY aperture_loss_vs_angle.py
$PY fig_methods.py
/Users/cophus/miniconda3/bin/python3 build_physics_ladder.py
/Users/cophus/miniconda3/bin/python3 ~/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent/check_text.py \
  ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/20261215_CZI_cryoET_physics_ladder_v01.pptx
/usr/bin/python3 check_omml.py ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/20261215_CZI_cryoET_physics_ladder_v01.pptx
