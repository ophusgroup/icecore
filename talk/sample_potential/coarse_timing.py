"""Clean timing of coarse pixels against the fine reference, one pixel size per process.

    python coarse_timing.py --scene-root <snapshot> --n 1024 --out <folder>

Same lamellae and code path as forward/scripts/coarse_pixel.py (cell1000, seed 1, multislice only,
band-limit absorptive term, 2.5 A slices, six thicknesses to 800 nm), timed on its own:
  coarse grid (n < 4096): term + loss bookkeeping, then rung-4 images with the add-back
  reference (n = 4096):   term only, no bookkeeping, then rung-4 images (the ladder's rung 4)
GPU stages are synchronised (icefwd RunTimer). The scene reader (CPU, water cache) is not a stage;
it shows up in wall_s only. Writes <out>/timing_<n>_<rep>.json. Run under mallard's run.sh, so the
GPU holds no other user's job; the job script logs nvidia-smi alongside.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

import torch

from icefwd.ladder import LadderConfig, images, run_lamellae
from icefwd.optics import Optics
from icefwd.potential import BONDING_MODE, default_device, sync
from icefwd.realscene import RealScene



def gpu_apps():
    try:
        return subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
    except Exception as e:                                  # noqa: BLE001
        return [f"nvidia-smi failed: {e}"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="cell1000")
    ap.add_argument("--scene-root", required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--rep", type=int, default=1)
    ap.add_argument("--bin", type=float, default=500.0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--fine", type=int, default=4096, help="grid of the reference (no add-back)")
    ap.add_argument("--thick-nm", type=float, nargs="+", default=None, help="test only: fewer thicknesses")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = default_device()
    apps_before = gpu_apps()

    sc = RealScene(args.scene, args.seed, root=args.scene_root)
    coarse = args.n < args.fine
    cfg = LadderConfig(n=args.n, extent=sc.footprint, bandlimit_absorption=True, inelastic=None, waves=("ms",),
                       projections=False, loss_bin_A=args.bin if coarse else None,
                       **({"thicknesses_A": tuple(10.0 * t for t in args.thick_nm)} if args.thick_nm else {}))
    t0 = time.perf_counter()
    res = run_lamellae(sc, cfg, progress=False)
    run_wall = time.perf_counter() - t0
    tm = {k: float(v) for k, v in res["timings"].items()}
    t1 = time.perf_counter()
    im = images(res, Optics(), device=dev, rungs=(4,), addback=coarse)
    sync(dev)
    images_s = time.perf_counter() - t1
    _ = [im[(4, t)].mean().item() for t in res["thicknesses"]]

    forward_s = sum(v for k, v in tm.items() if k != "scene_bin")
    rec = dict(
        n=args.n, rep=args.rep, dx=sc.footprint / args.n, footprint=sc.footprint, q_cut=res.get("q_cut"),
        variant="term + add-back" if coarse else "term (reference, rung 4)",
        stages_s=tm, forward_s=forward_s, images_s=images_s, total_s=forward_s + images_s,
        run_wall_s=run_wall, slices=int(round(max(res["thicknesses"]) / cfg.slice_A)),
        atoms=int(res["atoms"]), peak_device_GB=res["peak_device_bytes"] / 1e9,
        device=str(dev), gpu_name=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        bonding=BONDING_MODE,
        gpu_apps_before=apps_before, gpu_apps_after=gpu_apps(),
        when=time.strftime("%Y-%m-%d %H:%M:%S"),
    )
    (out / f"timing_{args.n}_{args.rep}.json").write_text(json.dumps(rec, indent=1))
    print(f"n = {args.n} rep {args.rep}: forward {forward_s:.1f} s, images {images_s:.1f} s, "
          f"wall {run_wall:.1f} s, peak {rec['peak_device_GB']:.1f} GB", flush=True)


if __name__ == "__main__":
    main()
