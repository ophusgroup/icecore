"""Validate the fast water generator against the ATOMODE reference network.

    python validate_water.py

Writes figs/validation_water.png and prints the numbers (also saved to figs/validation_water.json).
"""
import json, time, sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
import water as W
from analysis import gr_periodic_xy, coordination, sq_from_positions
from cellscene import DATA

out = {}
figs = Path(__file__).parent / "figs"
L = 192.0
sig_th = 0.05
gen = W.WaterGenerator(L, L, density=0.94, seed=11, n_steps=20, sigma_thermal=sig_th)
gen.chunk_oxygens(0, n_steps=2)
ic = 5
t0 = time.time()
atoms = gen.chunk_atoms(ic)
out["seconds_per_chunk"] = time.time() - t0
O = atoms[0::3].astype(np.float64)
z0, z1 = ic * gen.chunk_dz, (ic + 1) * gen.chunk_dz
N = len(O)
out["density_g_cm3"] = N * W.M_H2O * W.AMU_PER_A3_TO_G_CM3 / (L * L * gen.chunk_dz)
out["molecules"] = N

# ---- g(r), coordination, minimum distance
r, g = gr_periodic_xy(O, L, L, z0, z1, rmax=12.0, dr=0.05, n_dens=gen.n_dens)
cn = coordination(O, L, L, 3.25)
out["fast"] = dict(first_peak_r=float(r[np.argmax(g[:70])]), first_peak_g=float(g[:70].max()), cn_3p25=float(cn.mean()),
                   frac_cn4=float(np.mean(cn == 4)), min_OO=coordination(O, L, L, 3.25, return_min=True))
i2 = 76 + np.argmax(g[76:110]); out["fast"]["second_peak_r"] = float(r[i2]); out["fast"]["second_peak_g"] = float(g[i2])
im = np.argmax(g[:70]) + np.argmin(g[np.argmax(g[:70]):80]); out["fast"]["first_min_r"] = float(r[im]); out["fast"]["first_min_g"] = float(g[im])

ref = np.load(DATA / "ref" / "tricor_lda_O.npz")
Pr, cell = ref["positions"], ref["cell"]
tree = cKDTree(Pr, boxsize=cell)
edges = np.arange(0, 12.0 + 0.025, 0.05)
cum = tree.count_neighbors(tree, edges, cumulative=True).astype(float)
gr_ref = np.diff(cum) / (len(Pr) * len(Pr) / np.prod(cell) * 4 / 3 * np.pi * np.diff(edges ** 3))
cnr = tree.query_ball_point(Pr, 3.25, return_length=True) - 1
out["atomode_reference"] = dict(N=int(len(Pr)), first_peak_r=float(r[np.argmax(gr_ref[:70])]), first_peak_g=float(gr_ref[:70].max()),
                               cn_3p25=float(cnr.mean()), frac_cn4=float(np.mean(cnr == 4)))

# ---- O-O-O angle distribution (three-body), neighbours within 3.25 A
def angles(P, box=None):
    t = cKDTree(P, boxsize=box)
    nb = t.query_ball_point(P[: min(len(P), 20000)], 3.25)
    cs = []
    for i, lst in enumerate(nb):
        lst = [j for j in lst if j != i]
        if len(lst) < 2:
            continue
        d = P[lst] - P[i]
        if box is not None:
            d -= box * np.round(d / box)
        d /= np.linalg.norm(d, axis=1, keepdims=True)
        c = d @ d.T
        cs.append(c[np.triu_indices(len(lst), 1)])
    return np.degrees(np.arccos(np.clip(np.concatenate(cs), -1, 1)))
mid = O[(O[:, 2] > z0 + 20) & (O[:, 2] < z1 - 20) & (O[:, 0] > 20) & (O[:, 0] < L - 20) & (O[:, 1] > 20) & (O[:, 1] < L - 20)]
tr_all = cKDTree(O)
ang_fast = angles(O[tr_all.query_ball_point(mid[:1], 60.0)[0]])
ang_ref = angles(Pr, cell)

# ---- S(q)
q, S = sq_from_positions(O, [L, L, 1.0], q_max=7.0, z_window=(z0 + 4.0, z1 - 4.0), n_dens=gen.n_dens)
qr, Sr = sq_from_positions(Pr, cell, q_max=7.0)
rng = np.random.default_rng(0)
Pp = rng.uniform(0, 1, (N, 3)) * np.array([L, L, gen.chunk_dz]) + np.array([0, 0, z0])
qp, Sp = sq_from_positions(Pp, [L, L, 1.0], q_max=7.0, z_window=(z0 + 4.0, z1 - 4.0), n_dens=gen.n_dens)
out["S_low_q"] = {f"{qq:.2f}": float(ss) for qq, ss in zip(q[:6], S[:6])}
out["S_low_q_poisson"] = {f"{qq:.2f}": float(ss) for qq, ss in zip(qp[:6], Sp[:6])}
ipk = np.argmax(S[(q > 1.2) & (q < 3.5)]) + np.argmax(q > 1.2)
out["fast"]["S_peak_q"] = float(q[ipk]); out["fast"]["S_peak"] = float(S[ipk])

# ---- number variance in randomly placed cubes (long-wavelength density fluctuations)
out["number_variance_over_mean"] = {}
tO = cKDTree(O)
for a in (10.0, 20.0, 40.0):
    c = rng.uniform(0, 1, (3000, 3)) * np.array([L - a - 2, L - a - 2, gen.chunk_dz - a - 12]) + np.array([a / 2 + 1, a / 2 + 1, z0 + a / 2 + 6])
    cnt = tO.query_ball_point(c, a / 2, p=np.inf, return_length=True)
    out["number_variance_over_mean"][f"{a:.0f}A"] = float(cnt.var() / cnt.mean())
    cp = cKDTree(Pp).query_ball_point(c, a / 2, p=np.inf, return_length=True)
    out["number_variance_over_mean"][f"{a:.0f}A_poisson"] = float(cp.var() / cp.mean())

# ---- seams: the same molecules generated with a different chunking
gen2 = W.WaterGenerator(L, L, density=0.94, seed=11, n_steps=20, sigma_thermal=sig_th, chunk_cells=27)
zb = z1                                  # boundary between chunks ic and ic+1 of `gen`
A = np.concatenate([gen.chunk_atoms(ic)[0::3], gen.chunk_atoms(ic + 1)[0::3]]).astype(np.float64)
ids = []
for k in gen2.chunk_range(zb - 30, zb + 30, margin=0):
    ids.append(gen2.chunk_atoms(k)[0::3])
B = np.concatenate(ids).astype(np.float64)
selA = A[np.abs(A[:, 2] - zb) < 12.0]
tB = cKDTree(np.concatenate([B, B + [L, 0, 0], B - [L, 0, 0], B + [0, L, 0], B - [0, L, 0]]))
dd, _ = tB.query(selA)
out["seam"] = dict(test="molecules within 12 A of a chunk boundary, regenerated with a different chunk grid (27 instead of 40 cells)",
                   n=int(len(selA)), rms_shift=float(np.sqrt(np.mean(dd ** 2))), median_shift=float(np.median(dd)),
                   frac_moved_gt_0p1=float(np.mean(dd > 0.1)), frac_moved_gt_1=float(np.mean(dd > 1.0)), max_shift=float(dd.max()))
# g(r) for centres within 6 A of the seam vs the bulk curve, and min distance there
both = A
near = both[np.abs(both[:, 2] - zb) < 6.0]
tt = cKDTree(np.concatenate([both, both + [L, 0, 0], both - [L, 0, 0], both + [0, L, 0], both - [0, L, 0]]))
cum = tt.count_neighbors(cKDTree(near), edges, cumulative=True).astype(float)
g_seam = np.diff(cum) / (len(near) * gen.n_dens * 4 / 3 * np.pi * np.diff(edges ** 3))
d2, _ = tt.query(near, k=2)
out["seam"]["min_OO_at_seam"] = float(d2[:, 1].min())
out["seam"]["max_abs_dg_vs_bulk"] = float(np.abs(g_seam[40:240] - g[40:240]).max())
# periodic boundary in x: same test for centres within 6 A of x = 0
nearx = both[(both[:, 0] < 6.0) | (both[:, 0] > L - 6.0)]
nearx = nearx[(nearx[:, 2] > z0 + 13) & (nearx[:, 2] < z1 + gen.chunk_dz - 13)]
cum = tt.count_neighbors(cKDTree(nearx), edges, cumulative=True).astype(float)
g_px = np.diff(cum) / (len(nearx) * gen.n_dens * 4 / 3 * np.pi * np.diff(edges ** 3))
out["periodic_boundary"] = dict(max_abs_dg_vs_bulk=float(np.abs(g_px[40:240] - g[40:240]).max()), min_OO=float(tt.query(nearx, k=2)[0][:, 1].min()))

# ---- hydrogens
H = atoms.reshape(-1, 3, 3)
def _mi(d):
    d = d.astype(np.float64); d[:, 0] -= L * np.round(d[:, 0] / L); d[:, 1] -= L * np.round(d[:, 1] / L); return d
oh = np.linalg.norm(_mi(H[:, 1] - H[:, 0]), axis=1); hh = np.linalg.norm(_mi(H[:, 1] - H[:, 2]), axis=1)
out["geometry"] = dict(r_OH=float(oh.mean()), HOH_deg=float(np.degrees(2 * np.arcsin(hh.mean() / 2 / oh.mean()))))

json.dump(out, open(figs / "validation_water.json", "w"), indent=1)
print(json.dumps(out, indent=1))

fig, ax = plt.subplots(1, 3, figsize=(17, 4.8))
ax[0].plot(r, gr_ref, color="0.55", lw=1.5, label="ATOMODE random network (LDA-like reference)")
ax[0].plot(r, g, color="tab:blue", lw=1.8, label="fast generator (20 steps)")
ax[0].plot(r, g_seam, color="tab:red", lw=0.9, ls="--", label="fast generator, within 6 A of a chunk seam")
ax[0].plot([2.80, 3.45, 4.5], [2.57, 0.84, 1.12], "k^", ms=7, label="liquid water, X-ray (approx. literature values)")
ax[0].set_xlim(1.5, 10); ax[0].set_ylim(0, 4.5); ax[0].set_xlabel("r (A)"); ax[0].set_ylabel("g_OO(r)"); ax[0].legend(fontsize=8)
ax[0].set_title("O-O pair distribution")
ax[1].plot(qr, Sr, color="0.55", lw=1.5, label="ATOMODE reference (44 A box)")
ax[1].plot(q, S, color="tab:blue", lw=1.8, label="fast generator")
ax[1].plot(qp, Sp, color="tab:green", lw=1.0, label="Poisson gas, same density")
ax[1].axhline(0.06, color="k", ls=":", lw=0.8); ax[1].text(5.0, 0.065, "S(0) of liquid water ~ 0.06", fontsize=8)
ax[1].set_yscale("log"); ax[1].set_ylim(5e-3, 5); ax[1].set_xlim(0, 7); ax[1].set_xlabel("q (1/A)"); ax[1].set_ylabel("S_OO(q)"); ax[1].legend(fontsize=8)
ax[1].set_title("O-O structure factor")
bins = np.arange(40, 181, 2.5)
ax[2].hist(ang_ref, bins=bins, density=True, histtype="step", color="0.55", lw=1.5, label="ATOMODE reference")
ax[2].hist(ang_fast, bins=bins, density=True, histtype="step", color="tab:blue", lw=1.8, label="fast generator")
ax[2].axvline(109.47, color="k", ls=":", lw=0.8)
ax[2].set_xlabel("O-O-O angle (deg), neighbours within 3.25 A"); ax[2].set_ylabel("probability density"); ax[2].legend(fontsize=8)
ax[2].set_title("three-body angle distribution")
fig.tight_layout(); fig.savefig(figs / "validation_water.png", dpi=120)
