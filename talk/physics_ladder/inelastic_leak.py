"""Estimate of the inelastic error: electrons a 20 eV energy slit lets through that our model removes.

    ~/data/icecore/env/scene/bin/python inelastic_leak.py [TAG]

Our inelastic rung (rung 5) removes every electron that lost energy, with the inelastic mean free
path of ice measured with a 15 eV slit, 395 nm (Rice et al., J. Struct. Biol. 204, 38 (2018)). That is
a 15 eV slit by construction: it passes losses below 7.5 eV. Most cryoET uses a 20 eV slit, which also
passes losses from 7.5 to 10 eV. Rice et al. measured 435 nm with the 20 eV slit, so those losses
occur at a rate 1/395 - 1/435 per nm, one event per 4.3 um. Here we add their image to rung 5.

Model of the leaked electrons (estimates, not fitted):
* Fraction of the beam: (t / 4.3 um) exp(-t / 395 nm), one 7.5-10 eV event and no larger loss. Their
  wave is the attenuated multislice exit wave of rung 5 (elastic contrast is kept by valence losses).
* Loss energies 8.0, 8.75 and 9.5 eV, equal weights.
* Chromatic defocus: dF = Cc (dE/E)(1 + E/m0c2)/(1 + E/2m0c2), Cc = 2.7 mm (assumed); a loss acts
  as overfocus, so the defocus becomes 3 um - dF (about 0.1 um).
* Inelastic angular spread: Lorentzian 1/(theta^2 + thetaE^2) up to a cutoff of 5 mrad (assumed),
  thetaE = dE / (gamma m0 v^2). Like a partially coherent source it multiplies the image spectrum
  by the 2D Fourier transform of this distribution at |d chi / d q| / lambda, with the event depth
  spread evenly through the lamella (defocus 3 um +- t/2). This is the linear-image approximation.

Error: band power of (c_slit - c_model), with c = I/<I> - 1, over the counting noise of one
3 e/Å² tilt (analysis.npz), as in fig_ladder_error.py. Writes inelastic_leak.json to the figure
folder and the contrast images to $ICECORE_DATA/talk/physics_ladder/leak_TAG.npz.
"""
import json
import math
import os
import sys
from pathlib import Path

import numpy as np
from scipy.special import j0

import slide_style as S

sys.path.insert(0, str(Path.home() / "repos/icecore/forward"))
from icefwd.optics import Optics  # noqa: E402

TAG = sys.argv[1] if len(sys.argv) > 1 else "standin_F256_px0.25_dz2.5"
root = S.RUNS / TAG
DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore")) / "talk/physics_ladder"
A = np.load(root / "analysis.npz")
SEED = sorted(d.name for d in root.glob("seed*") if (d / "exit_waves.npz").exists())[0]  # the seed analyze_ladder.py images
summ = json.loads((root / SEED / "summary.json").read_text())
W = np.load(root / SEED / "exit_waves.npz")
n, L = summ["n"], summ["extent"]
TH = summ["thicknesses"]
opt = Optics()
lam = opt.wavelength
E0, MC2 = 300e3, 510998.95
GAMMA = 1 + E0 / MC2
GMV2 = GAMMA * MC2 * (1 - 1 / GAMMA ** 2)          # gamma m0 v^2, eV
CC = 2.7e7                                         # Å, assumed (Krios class)
REL = (1 + E0 / MC2) / (1 + E0 / (2 * MC2))
LAM_15, LAM_20 = 3950.0, 4350.0                    # Å, Rice et al. 2018
LAM_LEAK = 1 / (1 / LAM_15 - 1 / LAM_20)
LOSSES = (8.0, 8.75, 9.5)
THETA_C = 5e-3

q1 = np.fft.fftfreq(n, d=L / n)
Q = np.hypot(q1[:, None], q1[None, :])
dq = 1 / L
area = (L / n) ** 2


def lorentz_ft(k, theta_e):
    """2D Fourier transform of the cut-off Lorentzian, normalised to 1 at k = 0."""
    th = np.geomspace(theta_e * 1e-3, THETA_C, 4000)
    w = th / (th ** 2 + theta_e ** 2) * np.gradient(th)
    kk = np.concatenate([[0.0], np.geomspace(1.0, max(k.max(), 2.0), 600)])   # lookup grid, 1/rad
    vals = j0(np.outer(kk, th)) @ w / w.sum()
    return np.interp(k, kk, vals)


def image(Psi, defocus):
    o = Optics(defocus_A=defocus)
    return np.abs(np.fft.ifft2(Psi * o.transfer(Q, dq))) ** 2


def band_ratio(ca, cb, band, k):
    d = np.abs(np.fft.fft2(ca - cb)) ** 2 * area ** 2 / L ** 2
    lo, hi = S.BANDS[band]
    m = (Q >= lo) & (Q < hi)
    return float(d[m].mean() / A[f"shot_{int(TH[k])}"])


out = {"tag": TAG, "lambda_leak_nm": LAM_LEAK / 10, "Cc_mm": CC / 1e7, "theta_c_mrad": THETA_C * 1e3,
       "losses_eV": LOSSES, "thickness_nm": [t / 10 for t in TH], "leak_fraction_of_zl": [],
       "seed": SEED, **{f"ratio_{b}": [] for b in S.BAND_KEYS}, "check_vs_saved_r5": []}
save = {}
for k, t in enumerate(TH):
    psi = W[f"ms_in_{k}"].astype(np.complex128)
    Psi = np.fft.fft2(psi) * np.exp(-1j * math.pi * lam * Q ** 2 * (-t / 2))
    I_zl = image(Psi, opt.defocus_A)
    spec = np.zeros((n, n), complex)
    for dE in LOSSES:
        f = opt.defocus_A - CC * dE / E0 * REL
        Ic = image(Psi, f)
        env = np.zeros((n, n))
        for u in np.linspace(-t / 2, t / 2, 7):
            dchi = 2 * math.pi * lam * Q * (opt.Cs_A * lam ** 2 * Q ** 2 - (f + u))
            env += lorentz_ft(np.abs(dchi) / lam, dE / GMV2) / 7
        spec += np.fft.fft2(Ic) * env / len(LOSSES)
    I_leak = (t / LAM_LEAK) * np.fft.ifft2(spec).real
    c_zl = I_zl / I_zl.mean() - 1
    I_sl = I_zl + I_leak
    c_sl = I_sl / I_sl.mean() - 1
    saved = np.load(root / "images" / f"r5_t{int(t)}.npy")
    out["check_vs_saved_r5"].append(float(np.abs(c_zl - saved).max() / np.abs(saved).max()))
    out["leak_fraction_of_zl"].append(float(I_leak.mean() / I_zl.mean()))
    for b in S.BAND_KEYS:
        out[f"ratio_{b}"].append(band_ratio(c_sl, c_zl, b, k))
    save[f"c_slit_{int(t)}"] = c_sl.astype(np.float32)
    save[f"c_zl_{int(t)}"] = c_zl.astype(np.float32)
    print(f"t {t / 10:5.0f} nm  leak/zl {out['leak_fraction_of_zl'][-1]:.3f}  "
          f"20A {out['ratio_20A'][-1]:.2e}  7A {out['ratio_7A'][-1]:.2e}  3A {out['ratio_3A'][-1]:.2e}  check {out['check_vs_saved_r5'][-1]:.1e}")
DATA.mkdir(parents=True, exist_ok=True)
np.savez(DATA / f"leak_{TAG}.npz", **save)
(S.OUT / "inelastic_leak.json").write_text(json.dumps(out, indent=1))
