import sys, time
import numpy as np, numba as nb
sys.path.insert(0, str(__import__("pathlib").Path(__file__).resolve().parents[1]))
import water as W

L = float(sys.argv[1]); skin = float(sys.argv[2]); K = int(sys.argv[3]); dt = float(sys.argv[4]); dmax = float(sys.argv[5])
g = W.WaterGenerator(L, L, seed=1, n_steps=K, skin=skin, dt=dt, dmax=dmax)
g.chunk_oxygens(0, n_steps=2)
h = g.halo_cells; iz0 = 3 * g.chunk_cells; iz1 = iz0 + g.chunk_cells
t0 = time.time()
pos, gid = W._init_positions(np.uint64(1), g.nx, g.ny, iz0 - h, iz1 + h, g.ax, g.ay, g.az, g._zoff, g.jitter_order, g.row_shift)
t_init = time.time() - t0
zlo = (iz0 - h) * g.az; zhi = (iz1 + h) * g.az
n = len(pos); rc = W.SW_ACUT * g.sw_sigma; maxn = 40
vel = np.zeros_like(pos); F = np.zeros_like(pos); fnb = np.zeros((n, maxn, 3), np.float32)
scratch = np.zeros((nb.get_num_threads(), W._MAX3, 7))
t2, t3, inv_dr = W._make_tables(g.sw_sigma, g.r3cut, g.gs3)
tn = tp1 = tp2 = 0; nbuild = 0; nl = None; budget = 0
for it in range(K):
    if nl is None or budget > 0.5 * skin:
        t = time.time(); nl, nn, rev, over = W._build_nlist(pos, L, L, zlo - 8, zhi + 8, rc + skin, maxn); tn += time.time() - t; nbuild += 1; budget = 0
    soft = max(g.soft_end, g.soft_start - g.soft_ramp * it)
    t = time.time(); W._sw_pass1(pos, nl, nn, L, L, g.sw_sigma, g.sw_lambda, g.r3cut, g.gs3, g.r3cut - 1e-4, soft, F, fnb, scratch, t2, t3, inv_dr); tp1 += time.time() - t
    t = time.time(); budget += W._sw_pass2_step(pos, vel, F, fnb, nl, nn, rev, dt, dmax, zlo + 5, zhi - 5); tp2 += time.time() - t
tot = t_init + tn + tp1 + tp2
print(f"L={L:.0f} N={n} threads={nb.get_num_threads()} skin={skin} K={K}: init {t_init:.2f}s nlist {tn:.2f}s ({nbuild} builds, mean nn {nn.mean():.1f}, max {nn.max()}) pass1 {tp1:.2f}s pass2 {tp2:.2f}s"
      f" -> {n*K/ (tp1+tp2)/1e6:.1f} M atom-steps/s force only; emitted {n*g.chunk_cells/(g.chunk_cells+2*h)/tot/1e3:.0f} k mol/s")
