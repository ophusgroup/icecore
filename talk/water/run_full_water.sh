#!/usr/bin/env bash
# Full-thickness surrogate test on pure water (RUN_PLAN.md section 1). One job, steps in order.
#
#   mallard:  ICE_CWD=$B/repo/talk/water $B/submit.sh water_surrogate_800nm bash run_full_water.sh
#   elsewhere: DEVICE=cuda SCENE_CODE=<snapshot>/code OUT=<dir> PY=python bash run_full_water.sh
#
# L (box, A) and N (pixels) set the grid; the pixel is L/N (0.25 A by default).
set -euo pipefail
B=/data/users/cophus/icecore
L="${L:-512}"
N="${N:-2048}"
DEVICE="${DEVICE:-${ICEFWD_DEVICE:-cuda:0}}"
PY="${PY:-python}"
SCENE_CODE="${SCENE_CODE:-${ICECORE_DATA:-$B/data}/forward/scene_snapshots/cell1000_0c86c335/code}"
OUT="${OUT:-${ICECORE_DATA:-$B/data}/talk/water}"
T="250 500 1000 2000 4000 8000"
cd "$(dirname "$0")"
date
for s in 3 4; do
  [ -f "$OUT/boxes/water_L${L}_s$s.npz" ] || $PY make_water_box.py --code "$SCENE_CODE" --L "$L" --thick 8000 --seed $s --out "$OUT/boxes"
done
[ -f "$OUT/boxes/water_L${L}_s2.npz" ] || $PY make_water_box.py --code "$SCENE_CODE" --L "$L" --thick 1000 --seed 2 --out "$OUT/boxes"
C="$OUT/surrogate/calib_water_L${L}_s2_n${N}_dz2.5.npz"
[ -f "$C" ] || $PY surrogate_test.py calibrate --box "$OUT/boxes/water_L${L}_s2.npz" --n "$N" --device "$DEVICE" --out "$OUT/surrogate"
for s in 3 4; do
  $PY surrogate_test.py explicit --box "$OUT/boxes/water_L${L}_s$s.npz" --n "$N" --thick $T --device "$DEVICE" --out "$OUT/surrogate"
done
for s in 11 12; do
  $PY surrogate_test.py surrogate --calib "$C" --n "$N" --thick $T --seed $s --rho --device "$DEVICE" --out "$OUT/surrogate"
  $PY surrogate_test.py surrogate --calib "$C" --n "$N" --thick $T --seed $s --device "$DEVICE" --out "$OUT/surrogate"
done
$PY surrogate_test.py continuum --calib "$C" --n "$N" --thick $T --device "$DEVICE" --out "$OUT/surrogate"
date
echo done
