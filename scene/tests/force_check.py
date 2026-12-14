"""Finite-difference check of the two-pass force kernel against the serial energy."""
import sys
import numpy as np
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import numba as nb
import water as W

rng = np.random.default_rng(0)
L = 22.0
g = W.WaterGenerator(L, L, seed=3, n_steps=0)
N = int(g.n_dens * L * L * 20)
for r3c in (g.r3cut, 3.75):
    g2 = W.WaterGenerator(L, L, seed=3, n_steps=0, r3cut=r3c)
    pos, gid = W._init_positions(np.uint64(3), g2.nx, g2.ny, 0, 6, g2.ax, g2.ay, g2.az, 1 << 20, 4, True)
    # relax a little so no pair is inside the soft cap
    g2._relax(pos, 0.0, 6 * g2.az, 30, freeze=False)
    n = len(pos)
    nl = np.empty((n, 40), np.int32); nn = np.zeros(n, np.int32); rev = np.zeros((n, 40), np.uint8)
    over = W._build_nlist(pos, L, L, -8.0, 6 * g2.az + 8.0, W.SW_ACUT * g2.sw_sigma + 0.8, nl, nn, rev)
    F = np.zeros_like(pos); fnb = np.zeros((n, 40, 3), np.float32)
    scratch = np.zeros((nb.get_num_threads(), W._MAX3, 7))
    W._sw_pass1(pos, nl, nn, L, L, g2.sw_sigma, g2.sw_lambda, g2.r3cut, g2.gs3, g2.r3cut - 1e-4, 0.5, F, fnb, scratch, *W._make_tables(g2.sw_sigma, g2.r3cut, g2.gs3))
    Ft = F.astype(np.float64).copy()
    for i in range(n):
        for a in range(nn[i]):
            Ft[i] += fnb[nl[i, a], rev[i, a]]
    err = []
    for i in rng.choice(n, 6, replace=False):
        for k in range(3):
            h = 1e-4
            p1 = pos.copy(); p1[i, k] += h
            p2 = pos.copy(); p2[i, k] -= h
            fd = -(W._sw_energy(p1, L, L, g2.sw_sigma, g2.sw_lambda, g2.r3cut, g2.gs3) - W._sw_energy(p2, L, L, g2.sw_sigma, g2.sw_lambda, g2.r3cut, g2.gs3)) / (2 * h)
            err.append((Ft[i, k], fd))
    err = np.array(err)
    print(f"r3cut {r3c:.2f}: N={n} max |F - F_fd| = {np.abs(err[:,0]-err[:,1]).max():.2e}, typical |F| = {np.abs(err[:,1]).mean():.2f}; dtype {pos.dtype}")
