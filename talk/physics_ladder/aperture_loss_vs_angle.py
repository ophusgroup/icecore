"""Elastic mean free path for scattering outside an objective aperture, as a function of its semi-angle.

    ~/data/icecore/env/scene/bin/python aperture_loss_vs_angle.py

First-Born cross-sections (Kirkland f_e, scatter_fractions.py) of ice at 0.94 g/cm^3 (the model's density), with the
interference between molecules from elastic_mfp_ice.json (S(q) of the scene's water, binned to
q < 1.5 1/Å; S = 1 above). Single scattering, no plural scattering back into the aperture.
Compared with Rice et al. 2018 (J Struct Biol 204:38), Krios, 100 um objective aperture, no angle
stated: aperture-limited coefficient 322 nm with the 20 eV slit, 3329 nm without a filter, and
an inelastic mean free path of 435 +- 30 nm with the 20 eV slit. Writes aperture_loss_vs_angle.json.
"""
import json
import math

import numpy as np

from scatter_fractions import A0_E, OUT, f_e, lam, sigma

M = json.loads((OUT / "elastic_mfp_ice.json").read_text())
qS, S = np.array(M["radial_q"]), np.array(M["radial_ratio"])
nw = 0.94 / 18.01528 * 6.02214076e23 * 1e-24            # molecules per Å^3


def s_of_q(q):
    return np.where(q < qS[-1], np.interp(q, qS[1:], S[1:]), 1.0)


def l_out_nm(theta, interference=True):
    qc = theta / lam
    q = np.concatenate([np.linspace(qc, qc + 4, 40001)[:-1], np.geomspace(qc + 4, 60, 4001)])
    ind = (sigma * 2 * math.pi * A0_E) ** 2 * (f_e("O", q) ** 2 + 2 * f_e("H", q) ** 2) * 2 * math.pi * q
    w = ind * (s_of_q(q) if interference else 1.0)
    s = np.trapezoid(w, q) + w[-1] * q[-1] / 2
    return 1 / (nw * s) / 10


th = np.arange(4, 31) * 1e-3
L_int = np.array([l_out_nm(t) for t in th])
L_ind = np.array([l_out_nm(t, False) for t in th])


def theta_for(L_target):
    return float(np.interp(L_target, L_int, th) * 1e3)   # L_out rises with angle


out = {"theta_mrad": (th * 1e3).tolist(), "L_out_nm_interference": L_int.tolist(), "L_out_nm_independent": L_ind.tolist()}
for L_in in (405.0, 435.0, 465.0):
    need = 1 / (1 / 322.0 - 1 / L_in)
    out[f"needed_L_out_nm_for_322_with_L_in_{L_in:.0f}"] = need
    out[f"theta_mrad_for_322_with_L_in_{L_in:.0f}"] = theta_for(need)
out["theta_mrad_for_unfiltered_3329"] = theta_for(3329.0)
(OUT / "aperture_loss_vs_angle.json").write_text(json.dumps(out, indent=1))
for t, a, b in zip(th * 1e3, L_int, L_ind):
    if t in (5, 6, 8, 9, 10, 11, 12, 13, 15, 20, 25, 30):
        print(f"{t:4.0f} mrad  L_out {a:6.0f} nm (independent atoms {b:6.0f})  with L_in 435: ALS {1 / (1 / 435 + 1 / a):4.0f} nm")
for k, v in out.items():
    if k.startswith(("needed", "theta_mrad_for")):
        print(k, round(v, 1))
