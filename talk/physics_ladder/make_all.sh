#!/bin/zsh
# Rebuild every figure and the pptx piece for one forward run.
#   ./make_all.sh                      # stand-in scene (default)
#   ./make_all.sh cell1000s_rowc 300   # benchmark scene, 300 Å image crop
# Needs $ICECORE_DATA/forward/runs/TAG/{analysis.npz,cost_table.json,images/,seed1/}.
set -e
cd "${0:A:h}"
TAG=${1:-standin_F256_px0.25_dz2.5}
CROP=${2:-200}
PY=~/data/icecore/env/scene/bin/python
$PY inelastic_leak.py $TAG
$PY fig_ladder_error.py $TAG
$PY fig_ladder_images.py $TAG $CROP
$PY fig_ladder_diff.py $TAG $CROP
$PY fig_backups.py $TAG
$PY fig_convergence_slide.py
$PY aperture_loss_vs_angle.py
/Users/cophus/miniconda3/bin/python3 build_physics_ladder.py
/Users/cophus/miniconda3/bin/python3 ~/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent/check_text.py \
  ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/20261215_CZI_cryoET_physics_ladder_v01.pptx
