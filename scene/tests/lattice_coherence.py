"""Coherent amplitude of the seeding grid in the water, measured on several million molecules:

    python lattice_coherence.py [L] [cells]

Prints |sum exp(i G.r)| / N for the grid reflections G, without and with the row offsets, next to the rms of
the same sum at nearby wavevectors that are not grid reflections (the diffuse level).
"""
import sys, time
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import water as W

L = float(sys.argv[1]) if len(sys.argv) > 1 else 512.0
cells = int(sys.argv[2]) if len(sys.argv) > 2 else 120
hk = [(1, 0), (0, 1), (1, 1), (1, -1), (2, 0), (0, 2)]
for shift in (False, True):
    g = W.WaterGenerator(L, L, seed=1, chunk_cells=cells, row_shift=shift)
    t = time.time(); O, gid = g.chunk_oxygens(1); dt = time.time() - t
    N = len(O)
    x, y = O[:, 0] / g.ax, O[:, 1] / g.ay
    print(f"row shift {shift}: N {N}, {dt:.0f} s, z excursion {max(cells * g.az - O[:, 2].min(), O[:, 2].max() - 2 * cells * g.az):.1f} A", flush=True)
    for h, k in hk:
        a = abs(np.exp(2j * np.pi * (h * x + k * y)).sum()) / N
        # diffuse level: the same sum at 24 nearby wavevectors that are not grid reflections
        nb = []
        for dh, dk in ((7, 0), (0, 7), (-7, 0), (0, -7), (5, 5), (-5, 5), (5, -5), (-5, -5), (11, 3), (-3, 11), (3, -11), (-11, -3)):
            nb.append(abs(np.exp(2j * np.pi * ((h + dh / g.nx) * x + (k + dk / g.ny) * y)).sum()) / N)
        rms = float(np.sqrt(np.mean(np.square(nb))))
        print(f"   ({h:2d},{k:2d},0)  amplitude {a:.5f}   diffuse rms {rms:.5f}   ratio {a / rms:5.1f}", flush=True)
