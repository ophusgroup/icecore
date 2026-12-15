#!/bin/zsh
# Rebuild the protein slides from the saved results. The two box_study.py runs take about 2 minutes on a
# busy M3 Max CPU; skip them (SKIP_BOX=1) when only the figures or the slides change.
#   ./make_all.sh            everything
#   SKIP_BOX=1 ./make_all.sh  analysis, figures and slides only (e.g. after benchmark row (a) finishes)
set -e
cd "$(dirname "$0")"
PY=~/repos/tempest/.venv/bin/python
export PYTHONPATH=~/repos/abTEM:~/repos/abTEM/.venv/lib/python3.12/site-packages
DEV=${DEVICE:-cpu}
export ICEFWD_BONDING=${ICEFWD_BONDING:-all}   # bonding correction, as the benchmark runs since 14 Dec (none: isolated atoms)
if [[ -z "$SKIP_BOX" ]]; then
  $PY box_study.py --target proteasome_20S --box 256 --n 1024 --device $DEV
  $PY box_study.py --target proteasome_20S --box 256 --n 1024 --device $DEV --no-reps --stamps 1 2 3 4 5 6 8 10 12 16 24 32 --tag _stamps
  $PY box_study.py --target ribosome_80S --box 512 --n 1024 --device $DEV --no-reps --stamps 1 2 3 4 5 6 8 10 12 16 24 32
  if [[ -z "$SKIP_TIMING" ]]; then
    $PY timing_split.py --repeat 3 --device $DEV    # build times for the table, about 1 minute; needs a quiet CPU
  fi
fi
$PY analyze_box.py box_proteasome_20S_n1024_L256 --t 1000
$PY analyze_box.py box_proteasome_20S_n1024_L256_stamps --t 1000
$PY analyze_box.py box_ribosome_80S_n1024_L512 --t 1000
$PY lamella_errors.py --device $DEV   # ROWA=<tag> ROWB=<tag> pick the bead and atomic runs
$PY fig_representation.py
$PY fig_stamp.py
$PY slide_numbers.py > /dev/null
$PY damage_numbers.py > /dev/null     # backup slide: radiation damage, analytic estimates
unset PYTHONPATH
/Users/cophus/miniconda3/bin/python3 build_slides.py ${VERSION:-v01}
/Users/cophus/miniconda3/bin/python3 ~/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent/check_text.py \
  ~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/20261215_CZI_cryoET_protein_${VERSION:-v01}.pptx
