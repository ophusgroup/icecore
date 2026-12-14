#!/usr/bin/env bash
# mallard job: anti-aliasing fraction test (f = 2/3, 0.79, 0.95 at the same theta_max), one run per process,
# nvidia-smi logged every 2 s. Submitted through submit.sh:
#   ICE_TICKET=9 ICE_CWD=$B/repo_mip/forward $B/submit.sh aa_fraction \
#       bash $B/repo/talk/sample_potential/aa_fraction_job.sh
set -u
B=/data/users/cophus/icecore
SNAP=$B/data/forward/scene_snapshots/cell1000_0c86c335
OUT=$B/data/forward/runs/aa_fraction
HERE=$B/repo/talk/sample_potential
export ICEFWD_BONDING=all PYTHONPATH=$B/repo_mip/forward:${PYTHONPATH:-}
mkdir -p "$OUT"
G=$CUDA_VISIBLE_DEVICES
{ date '+%F %T'; nvidia-smi -i "$G" --query-gpu=index,uuid,name --format=csv; nvidia-smi; uptime; } > "$OUT/nvidia_smi_start.txt" 2>&1
rc=0
# theta_max of 0.244 A at f = 2/3 (26.9 mrad): n = 4096, 3456, 2880; of 0.488 A at f = 2/3 (13.4 mrad): n = 2048, 1440
for spec in "4096 0.6667" "2880 0.9481" "3456 0.7901" "2048 0.6667" "1440 0.9481"; do
    set -- $spec
    ( while :; do
          echo "# $(date '+%T') load $(cut -d' ' -f1 /proc/loadavg)"
          nvidia-smi --query-gpu=index,utilization.gpu,memory.used,power.draw,clocks.sm --format=csv,noheader
          nvidia-smi --query-compute-apps=gpu_uuid,pid,used_memory --format=csv,noheader
          sleep 2
      done ) > "$OUT/nvsmi_$1_$2.log" 2>&1 &
    SP=$!
    python -W ignore "$HERE/aa_fraction.py" --scene-root "$SNAP" --ref cell1000mip_rowc --n "$1" --f "$2" --out "$OUT" || rc=$?
    kill "$SP"; wait "$SP" 2>/dev/null
done
{ date '+%F %T'; nvidia-smi; uptime; } > "$OUT/nvidia_smi_end.txt" 2>&1
[ "$rc" -eq 0 ] && echo AA_FRACTION_DONE
exit "$rc"
