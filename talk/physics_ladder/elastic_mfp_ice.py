"""Elastic cross-section of vitreous ice with and without interference between atoms.

    ~/data/icecore/env/scene/bin/python elastic_mfp_ice.py

Independent atoms overcount low-angle scattering in a dense amorphous solid: the water
structure factor S(q) is far below one for q < 0.3 1/A, so neighbouring molecules cancel
much of each other's small-angle scattering. Here we take a box of the scene's own water
(scene/water.py, 0.94 g/cm^3), project it along z (the q_z = 0 plane of its 3D Fourier
transform, which is where a 300 kV Ewald sphere sits at these angles), and compute the
first-Born cross-section per molecule from |sum_j f_j(q) exp(-2 pi i q.r_j)|^2. The
independent-atom value replaces that sum by sum_j |f_j(q)|^2. Kirkland f_e(q).
"""
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path.home() / "repos/icecore/scene"))
from water import WaterGenerator  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from scatter_fractions import A0_E, OUT, cross_section, f_e, lam, sigma  # noqa: E402

L, DX, RHO, N_CHUNK = 160.0, 0.04, 0.94, 2
t0 = time.time()
wg = WaterGenerator(L, L, density=RHO, seed=7)
pos = np.concatenate([wg.chunk_atoms(ic) for ic in range(N_CHUNK)])
n_mol = pos.shape[0] // 3
isO = np.zeros(pos.shape[0], bool)
isO[0::3] = True
thick = N_CHUNK * wg.chunk_dz
print(f"{n_mol} molecules, {L} x {L} x {thick:.1f} A, density {n_mol * 18.01528 / 0.602214 / (L * L * thick):.3f} g/cm3, {time.time() - t0:.0f} s")

n = int(round(L / DX))
q1 = np.fft.fftfreq(n, DX)
qx, qy = np.meshgrid(q1, q1, indexing="ij")
q = np.hypot(qx, qy)
# cloud-in-cell deposit, then divide by its transfer function sinc^2 in each axis
trans = (np.sinc(qx * DX) * np.sinc(qy * DX)) ** 2


def ft_counts(p):
    g = np.zeros((n, n))
    u = (p[:, 0] % L) / DX
    v = (p[:, 1] % L) / DX
    i0, j0 = np.floor(u).astype(int), np.floor(v).astype(int)
    fu, fv = u - i0, v - j0
    for di, wi in ((0, 1 - fu), (1, fu)):
        for dj, wj in ((0, 1 - fv), (1, fv)):
            np.add.at(g, ((i0 + di) % n, (j0 + dj) % n), wi * wj)
    return np.fft.fft2(g) / trans


FO, FH = ft_counts(pos[isO]), ft_counts(pos[~isO])
fO, fH = f_e("O", q), f_e("H", q)
pref = (sigma * 2 * math.pi * A0_E) ** 2 / L ** 2           # d^2q -> (1/L)^2 per grid point
coh = pref * np.abs(fO * FO + fH * FH) ** 2 / n_mol             # per molecule, with interference
ind = pref * (fO ** 2 + 2 * fH ** 2) * np.ones_like(q)          # per molecule, independent atoms
QC = 4.0                                                        # grid sum below QC, analytic above
q10 = 10e-3 / lam
m = (q < QC) & (q > 0)
tail = (cross_section("O") - cross_section("O", QC)) * 0 + cross_section("O", QC) + 2 * cross_section("H", QC)
res = {"box_A": [L, L, thick], "density_g_cm3": RHO, "n_molecules": int(n_mol)}
for name, arr in (("independent", ind), ("with_interference", coh)):
    s_tot = arr[m].sum() + tail
    s_out = arr[m & (q > q10)].sum() + tail
    res[name] = dict(sigma_total_A2=float(s_tot), sigma_beyond_10mrad_A2=float(s_out))
s_ind_exact = cross_section("O") + 2 * cross_section("H")
res["independent_analytic_sigma_total_A2"] = s_ind_exact
# radial curves for a figure: S-weighted vs independent integrand per unit q
edges = np.linspace(0, 1.5, 151)
k = np.digitize(q.ravel(), edges) - 1
ok = (k >= 0) & (k < len(edges) - 1)
cnt = np.bincount(k[ok], minlength=len(edges) - 1)
res["radial_q"] = (0.5 * (edges[1:] + edges[:-1])).tolist()
res["radial_ratio"] = (np.bincount(k[ok], coh.ravel()[ok], len(edges) - 1) / np.maximum(1e-30, np.bincount(k[ok], ind.ravel()[ok], len(edges) - 1))).tolist()
res["radial_count"] = cnt.tolist()
for dens in (0.93, 0.94):
    nw = dens / 18.01528 * 6.02214076e23 * 1e-24
    for name in ("independent", "with_interference"):
        r = res[name]
        r[f"mfp_total_nm_at_{dens}"] = float(1 / (nw * r["sigma_total_A2"]) / 10)
        r[f"mfp_beyond_10mrad_nm_at_{dens}"] = float(1 / (nw * r["sigma_beyond_10mrad_A2"]) / 10)
(OUT / "elastic_mfp_ice.json").write_text(json.dumps(res, indent=1))
for name in ("independent", "with_interference"):
    r = res[name]
    print(f"{name:18s} sigma {r['sigma_total_A2']:.5f} A2 (beyond 10 mrad {r['sigma_beyond_10mrad_A2']:.5f})  "
          f"mfp at 0.93: total {r['mfp_total_nm_at_0.93']:.0f} nm, beyond 10 mrad {r['mfp_beyond_10mrad_nm_at_0.93']:.0f} nm")
print(f"analytic independent sigma {s_ind_exact:.5f} A2; wall {time.time() - t0:.0f} s")
