#!/usr/bin/env bash
# mallard job: coarse-pixel timing, one pixel size per process, nvidia-smi logged every 2 s.
# Submitted through submit.sh (run.sh gives one GPU that holds no other user's job):
#   ICE_TICKET=7 ICE_CWD=$B/repo_mip/forward $B/submit.sh coarse_pixel_mip_timing \
#       bash $B/repo/talk/sample_potential/coarse_timing_job.sh
set -u
B=/data/users/cophus/icecore
SNAP=$B/data/forward/scene_snapshots/cell1000_0c86c335
OUT=$B/data/forward/runs/coarse_pixel_mip_timing
HERE=$B/repo/talk/sample_potential
export ICEFWD_BONDING=all PYTHONPATH=$B/repo_mip/forward:${PYTHONPATH:-}
mkdir -p "$OUT"
G=$CUDA_VISIBLE_DEVICES
{ date '+%F %T'; nvidia-smi -i "$G" --query-gpu=index,uuid,name,driver_version --format=csv; nvidia-smi; uptime; } > "$OUT/nvidia_smi_start.txt" 2>&1
rc=0
# fine reference first and last, coarse grids between, so drift shows up
for spec in "4096 1" "1024 1" "2048 1" "512 1" "4096 2" "1024 2"; do
    set -- $spec
    ( while :; do
          echo "# $(date '+%T') load $(cut -d' ' -f1 /proc/loadavg)"
          nvidia-smi --query-gpu=index,utilization.gpu,memory.used,power.draw,clocks.sm --format=csv,noheader
          nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader
          sleep 2
      done ) > "$OUT/nvsmi_$1_$2.log" 2>&1 &
    SP=$!
    python -W ignore "$HERE/coarse_timing.py" --scene-root "$SNAP" --n "$1" --rep "$2" --out "$OUT" || rc=$?
    kill "$SP"; wait "$SP" 2>/dev/null
done
{ date '+%F %T'; nvidia-smi; uptime; } > "$OUT/nvidia_smi_end.txt" 2>&1
[ "$rc" -eq 0 ] && echo COARSE_TIMING_DONE
exit "$rc"
