"""How much of the water's seeding grid survives, and how it grows with thickness, for the three versions
of scene/water.py used on 13 December 2026. This is the error that the forward session caught.

    ~/data/icecore/env/scene/bin/python water_lattice.py [--footprint 200] [--chunks 4] [--out DIR]

Versions (same generator, switches still in water.py):
  first water   jitter_order=1, row_shift=False   (until 16:05, caught by the scene's own projection check)
  16:05 water   jitter_order=4, row_shift=False   (caught by the forward session: spots that add up through z)
  final water   jitter_order=4, row_shift=True    (16:41, scene commit 5bc0f16)

For the oxygens of the first k chunks (thickness k * 126 A), we compute the projected structure factor at
the grid reflections (1,0) and (0,1), A_G = |sum_j exp(i G.r_j)| / N, and the same sum at 12 nearby
wavevectors that are not grid reflections (the diffuse level, about 1/sqrt(N)). A lattice that keeps the same
phase through z gives A_G constant with thickness, while the diffuse level falls as 1/sqrt(N). The spot to
diffuse intensity ratio, (A_G / A_diffuse)^2, therefore grows in proportion to N, that is to footprint area
times thickness. Small footprint only; nothing here touches the full scenes.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np

SCENE = Path(__file__).resolve().parents[2] / "scene"
sys.path.insert(0, str(SCENE))
import water as W  # noqa: E402

DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore"))
VERSIONS = (("first water", 1, False), ("16:05 water", 4, False), ("final water", 4, True))
NEAR = ((7, 0), (0, 7), (-7, 0), (0, -7), (5, 5), (-5, 5), (5, -5), (-5, -5), (11, 3), (-3, 11), (3, -11), (-11, -3))


def amplitudes(x, y, h, k, nx, ny):
    """Coherent amplitude at the grid reflection (h, k) and rms amplitude at nearby non-grid wavevectors."""
    N = len(x)
    a = abs(np.exp(2j * np.pi * (h * x + k * y)).sum()) / N
    nb = [abs(np.exp(2j * np.pi * ((h + dh / nx) * x + (k + dk / ny) * y)).sum()) / N for dh, dk in NEAR]
    return float(a), float(np.sqrt(np.mean(np.square(nb))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--footprint", type=float, default=200.0)
    ap.add_argument("--chunks", type=int, default=4)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", type=Path, default=DATA / "talk" / "golden_tests")
    a = ap.parse_args()
    res = dict(footprint_A=a.footprint, seed=a.seed, versions={})
    t0 = time.time()
    for name, jo, rs in VERSIONS:
        g = W.WaterGenerator(a.footprint, a.footprint, seed=a.seed, chunk_cells=40, row_shift=rs, jitter_order=jo)
        xs, ys, rows = [], [], []
        for ic in range(a.chunks):
            O, _ = g.chunk_oxygens(ic)
            xs.append(O[:, 0] / g.ax)
            ys.append(O[:, 1] / g.ay)
            x, y = np.concatenate(xs), np.concatenate(ys)
            amp = [amplitudes(x, y, h, k, g.nx, g.ny) for h, k in ((1, 0), (0, 1))]
            rows.append(dict(thickness_A=(ic + 1) * g.chunk_dz, n_molecules=int(len(x)),
                             grid_amplitude=float(np.mean([p[0] for p in amp])),
                             diffuse_amplitude=float(np.mean([p[1] for p in amp]))))
            print(f"{name:12s} t {rows[-1]['thickness_A']:6.0f} A  N {len(x):8d}  grid {rows[-1]['grid_amplitude']:.5f}"
                  f"  diffuse {rows[-1]['diffuse_amplitude']:.5f}", flush=True)
        res["versions"][name] = dict(jitter_order=jo, row_shift=rs, grid_spacing_A=[g.ax, g.ay, g.az], rows=rows)
    res["wall_s"] = time.time() - t0
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "water_lattice.json").write_text(json.dumps(res, indent=1))
    print("wrote", a.out / "water_lattice.json", f"{res['wall_s']:.0f} s")


if __name__ == "__main__":
    main()
