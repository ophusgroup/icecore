#!/bin/zsh
# Rebuild the noise slides from a finished ladder run: ./run_all.sh [TAG]
# Needs runs/<TAG>/seed1, seed2 and target_seed1 under $ICECORE_DATA/forward.
set -e
TAG=${1:-cell1000m_rowc}
PY=/Users/cophus/repos/tempest/.venv/bin/python        # numpy, torch, matplotlib (forward session's env, read-only)
PPTX=/Users/cophus/miniconda3/bin/python3              # python-pptx, Pillow
TALK=/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/noise
cd ${0:A:h}
nice -n 10 $PY noise_terms.py $TAG --seeds seed1 seed2 --target target_seed1
$PY fig_noise_scaling.py $TAG --out $TALK/noise_scaling.png
$PY fig_crossover_dose.py $TAG --out $TALK/crossover_dose.png
nice -n 10 $PY fig_poisson.py --tag $TAG --seed seed1 --thick 250 1000 4000
$PY make_notes.py $TAG > /dev/null
# OUT: the piece the deck assembler reads; the draft until the runs are final
OUT=${OUT:-${ICECORE_DATA:-$HOME/data/icecore}/talk/noise/draft.pptx}
$PPTX build_noise_slides.py --tag $TAG --out $OUT
$PPTX /Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_ACOM_Covalent/check_text.py $OUT
$PPTX render_slides.py $OUT ${ICECORE_DATA:-$HOME/data/icecore}/talk/noise/render
