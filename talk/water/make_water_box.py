"""Pure bulk water boxes for the surrogate test, made with the scene's own water generator.

    python make_water_box.py --code <dir with water.py> --L 128 --thick 2000 --seed 2 --out <dir>

Uses the frozen scene code (the copy the benchmark uses, scene commit 5bc0f16 water) read-only.
Writes <out>/water_L<L>_s<seed>.npz with pos (N,3 float32, O,H,H per molecule), Z (uint8),
z from 0 to --thick, periodic in x and y. Runs on the CPU (numba); no GPU needed.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--code", default=str(Path("~/data/icecore/forward/scene_snapshots/cell1000_0c86c335/code").expanduser()))
    ap.add_argument("--L", type=float, default=128.0)
    ap.add_argument("--thick", type=float, default=2000.0)
    ap.add_argument("--seed", type=int, default=2)
    ap.add_argument("--max-chunks", type=int, default=0, help="stop after this many chunks (0 = all), for timing")
    ap.add_argument("--out", default=str(Path("~/data/icecore/talk/water/boxes").expanduser()))
    a = ap.parse_args()
    sys.path.insert(0, a.code)
    from water import WaterGenerator
    g = WaterGenerator(a.L, a.L, density=0.94, seed=a.seed, n_steps=20, sigma_thermal=0.05)
    chunks = list(g.chunk_range(0.0, a.thick))
    if a.max_chunks:
        chunks = chunks[: a.max_chunks]
    pos = []
    t0 = time.time()
    for ic in chunks:
        p = g.chunk_atoms(ic)
        pos.append(p)
        print(f"chunk {ic}: {len(p) // 3} molecules, {time.time() - t0:.1f} s", flush=True)
    pos = np.concatenate(pos)
    # keep whole molecules whose oxygen lies in [0, thick)
    zo = pos[0::3, 2]
    keep = np.repeat((zo >= 0) & (zo < a.thick), 3)
    pos = pos[keep]
    Z = np.tile(np.array([8, 1, 1], np.uint8), len(pos) // 3)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    f = out / f"water_L{a.L:g}_s{a.seed}.npz"
    np.savez(f, pos=pos, Z=Z, L=a.L, thick=a.thick, seed=a.seed, density_g_cm3=g.n_dens * 18.01528 * 1.66053907,
             seconds=time.time() - t0, code=a.code)
    print(f"wrote {f}: {len(pos) // 3} molecules, {time.time() - t0:.1f} s")


if __name__ == "__main__":
    main()
