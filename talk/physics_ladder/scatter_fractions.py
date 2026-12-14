"""Elastic and inelastic mean free paths of vitreous ice at 300 kV, and the fraction of
electrons scattered zero, one, and two or more times at each lamella thickness.

    ~/data/icecore/env/scene/bin/python scatter_fractions.py

Elastic: first-Born cross-sections of independent neutral O and H atoms (Kirkland
parameters, read from abTEM's kirkland.json), so bonding is ignored. Inelastic: the
measured 395 nm of Rice et al. 2018 (J Struct Biol 204:38, 15 eV slit, 300 kV).
Writes scatter_fractions.json next to the figures.
"""
import json
import math
from pathlib import Path

import numpy as np

KIRKLAND = Path.home() / "repos/abTEM/abtem/parametrizations/data/kirkland.json"
OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/physics_ladder"
E = 300e3                     # eV
M0C2 = 510998.95              # eV
HC = 12398.419843             # eV A
A0_E = 0.5291772109 * 14.399645  # a0 e in V A^2 (Kirkland's 2 pi a0 e prefactor uses this)
RHO = 0.94                    # g/cm^3, the scene and forward model (talk/deck/CONVENTIONS.md)
LAMBDA_IN_NM = 395.0          # Rice et al. 2018
T_NM = np.array([25, 50, 100, 200, 400, 800], float)

lam = HC / math.sqrt(E * (2 * M0C2 + E))
sigma = 2 * math.pi / (lam * E) * (M0C2 + E) / (2 * M0C2 + E)
raw = json.loads(KIRKLAND.read_text())


def f_e(sym, q):
    a, b, c, d = (np.asarray(r, float) for r in raw[sym])
    q2 = q * q
    return sum(a[i] / (q2 + b[i]) + c[i] * np.exp(-d[i] * q2) for i in range(3))


def cross_section(sym, q_cut=0.0, q_max=60.0):
    """Integral over |q| > q_cut of |sigma V(q)|^2 d^2q, in A^2."""
    q = np.concatenate([np.linspace(q_cut, q_cut + 4, 40001)[:-1], np.geomspace(q_cut + 4, q_max, 4001)])
    integ = (sigma * 2 * math.pi * A0_E * f_e(sym, q)) ** 2 * 2 * math.pi * q
    return float(np.trapezoid(integ, q) + integ[-1] * q[-1] / 2)


def main():
    n_w = RHO / 18.01528 * 6.02214076e23 * 1e-24            # molecules per A^3
    q10 = 10e-3 / lam                                        # 10 mrad in 1/A
    s_tot = cross_section("O") + 2 * cross_section("H")
    s_out = cross_section("O", q10) + 2 * cross_section("H", q10)
    lam_el = 1 / (n_w * s_tot) / 10                          # nm
    lam_out = 1 / (n_w * s_out) / 10
    res = dict(energy_kV=300, density_g_cm3=RHO, wavelength_A=lam,
               sigma_el_total_A2=s_tot, sigma_el_beyond_10mrad_A2=s_out,
               mfp_elastic_nm=lam_el, mfp_elastic_beyond_10mrad_nm=lam_out,
               mfp_inelastic_nm=LAMBDA_IN_NM, thickness_nm=T_NM.tolist())
    for name, L in (("elastic", lam_el), ("inelastic", LAMBDA_IN_NM)):
        m = T_NM / L
        p0 = np.exp(-m)
        p1 = m * p0
        p2 = 1 - p0 - p1
        res[name] = dict(t_over_mfp=m.tolist(), p0=p0.tolist(), p1=p1.tolist(), p2plus=p2.tolist(),
                         p2_over_p1=(m / 2).tolist())
    m = T_NM / lam_el + T_NM / LAMBDA_IN_NM
    res["unscattered_any"] = np.exp(-m).tolist()
    (OUT / "scatter_fractions.json").write_text(json.dumps(res, indent=1))
    print(f"lambda {lam:.5f} A, n_w {n_w:.5f}/A^3")
    print(f"elastic mfp total {lam_el:.0f} nm, beyond 10 mrad {lam_out:.0f} nm, inelastic {LAMBDA_IN_NM:.0f} nm")
    for i, t in enumerate(T_NM):
        e = res["elastic"]
        print(f"{t:5.0f} nm  elastic: P0 {e['p0'][i]:.3f} P1 {e['p1'][i]:.3f} P2+ {e['p2plus'][i]:.3f} "
              f"P2/P1 {e['p2_over_p1'][i]:.2f}   inelastic P1+ {1 - res['inelastic']['p0'][i]:.3f}   "
              f"no scattering at all {res['unscattered_any'][i]:.3f}")


if __name__ == "__main__":
    main()
