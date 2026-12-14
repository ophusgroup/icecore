"""Bragg amplitude of the seeding grid that survives in the water:  python lattice_memory.py [L]"""
import sys, time
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import water as W
from analysis import gr_periodic_xy, coordination, sq_from_positions

L = float(sys.argv[1]) if len(sys.argv) > 1 else 256.0
hkl = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (1, 1, 0), (1, 1, 1), (2, 0, 0)]
for kj, steps in ((1, 20), (4, 20), (4, 30)):
    gen = W.WaterGenerator(L, L, seed=5, jitter_order=kj, n_steps=steps)
    t = time.time(); O, gid = gen.chunk_oxygens(3); dt = time.time() - t
    z0, z1 = 3 * gen.chunk_dz, 4 * gen.chunk_dz
    amp = [abs(np.exp(2j * np.pi * (h * O[:, 0] / gen.ax + k * O[:, 1] / gen.ay + l * O[:, 2] / gen.az)).sum()) / len(O) for h, k, l in hkl]
    r, g = gr_periodic_xy(O, L, L, z0 + 6, z1 - 6, rmax=8.0, dr=0.05, n_dens=gen.n_dens)
    cn = coordination(O, L, L, 3.25)
    q, S = sq_from_positions(O, [L, L, 1.0], q_max=1.2, z_window=(z0 + 8.0, z1 - 8.0), n_dens=gen.n_dens)
    print(f"jitter order {kj}, {steps} steps: N {len(O)}, {len(O)/dt:.0f} mol/s, noise floor {1/np.sqrt(len(O)):.4f}")
    print("   Bragg amplitude at", " ".join(f"{h}{k}{l}: {a:.4f}" for (h, k, l), a in zip(hkl, amp)))
    print(f"   g(r) peak {r[np.argmax(g[:70])]:.2f} A / {g[:70].max():.2f}, CN {cn.mean():.2f}, min O-O {coordination(O, L, L, 3.25, return_min=True):.2f}, z excursion {max(z0 - O[:,2].min(), O[:,2].max() - z1):.1f} A")
    print("   S(q):", " ".join(f"{a:.2f}:{b:.3f}" for a, b in zip(q[:12:2], S[:12:2])))
