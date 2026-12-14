"""Slide figure: the non-learned water surrogate (seeded Gaussian slice potential) against explicit water.

    /Users/cophus/repos/tempest/.venv/bin/python fig_surrogate.py [--t 2000]

Inputs: <ICECORE_DATA>/talk/water/surrogate/*.npz from surrogate_test.py (128 A box, 512^2 of 0.25 A,
2.5 A slices, 300 kV). Left: power spectrum of the image of the water (the solvent noise, contrast
units, benchmark optics) for the surrogate over explicit water, at one thickness; grey band = the
spread between two explicit water seeds. Right: transmission inside the 10 mrad aperture against thickness.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import matplotlib.pyplot as plt

import common as C

D = C.CACHE / "surrogate"


def load(names):
    return [np.load(D / f) for f in names]


def smooth(q, y, g=3):
    k = (len(q) // g) * g
    return q[:k].reshape(-1, g).mean(1), y[:k].reshape(-1, g).mean(1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=int, default=2000)
    ap.add_argument("--L", default="128", help="box size in the file names (128 or 512)")
    ap.add_argument("--n", default="512", help="grid in the file names")
    ap.add_argument("--thick", type=int, nargs="+", default=[250, 500, 1000, 2000])
    a = ap.parse_args()
    C.apply()
    L, n = a.L, a.n
    ex = load([f"explicit_water_L{L}_s3_n{n}.npz", f"explicit_water_L{L}_s4_n{n}.npz"])
    ind = load([f"surrogate_seed11_n{n}.npz", f"surrogate_seed12_n{n}.npz"])
    rho = load([f"surrogate_rho_seed11_n{n}.npz", f"surrogate_rho_seed12_n{n}.npz"])
    co = np.load(D / f"continuum_n{n}.npz")
    t = a.t
    q = ex[0][f"q_{t}"]
    P = lambda ds: np.mean([d[f"psd_img_{t}"] for d in ds], axis=0)
    Pex = P(ex)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(13.5, 5.4), gridspec_kw=dict(width_ratios=[1.25, 1], wspace=0.3))
    m = (q > 0.03) & (q < 0.5)
    qs, r_ind = smooth(q[m], P(ind)[m] / Pex[m])
    _, r_rho = smooth(q[m], P(rho)[m] / Pex[m])
    _, r_ee = smooth(q[m], ex[0][f"psd_img_{t}"][m] / ex[1][f"psd_img_{t}"][m])
    spread = np.abs(np.log(r_ee)) / 2
    a1.fill_between(qs, np.exp(-spread), np.exp(spread), color="#e4e4e4", lw=0, label="Explicit water, seed to seed")
    a1.axhline(1.0, color=C.INK, lw=1.6)
    a1.plot(qs, r_ind, color=C.ORANGE, label="Gaussian, independent slices")
    a1.plot(qs, r_rho, color=C.BLUE, label="Gaussian, neighbour slices correlated")
    for lo, hi, lab in ((1 / 25, 1 / 16, "20 Å"), (1 / 5, 1 / 3.2, "4 Å")):
        a1.axvspan(lo, hi, color="#f4f4f4", zorder=0, lw=0)
        a1.text(0.5 * (lo + hi), 2.08, lab, ha="center", fontsize=15, color=C.INK2)
    a1.set_xlim(0, 0.5)
    a1.set_ylim(0.6, 1.8)
    a1.set_xlabel("Spatial frequency (1/Å)")
    a1.set_ylabel(f"Solvent noise, surrogate / explicit")
    a1.text(0.49, 0.64, f"{t / 10:g} nm of water\nimages at 3 µm underfocus", ha="right", va="bottom", fontsize=15, color=C.INK2)
    a1.legend(loc="upper right", fontsize=14, bbox_to_anchor=(1.0, 1.0))
    a1.set_ylim(0.6, 2.05)
    # transmission against thickness
    th = np.array(a.thick)
    Tm = lambda ds: np.array([np.mean([float(d[f"T_ap_{x}"]) for d in ds]) for x in th])
    a2.plot(th / 10, Tm(ex), "o", color=C.INK, ms=11, mfc="white", mew=2.4, label="Explicit water", zorder=5)
    a2.plot(th / 10, Tm(rho), "-", color=C.BLUE, label="Gaussian surrogate")
    a2.plot(th / 10, [float(co[f"T_ap_{x}"]) for x in th], "--", color=C.GREY, label="Uniform water")
    a2.set_xlim(0, th.max() / 10 * 1.05)
    a2.set_ylim(min(0.82, float(Tm(ex).min()) - 0.03), 1.005)
    a2.set_xlabel("Water thickness (nm)")
    a2.set_ylabel("Transmission inside 10 mrad")
    a2.legend(loc="lower left", fontsize=14)
    C.save(fig, "fig_surrogate.png" if L == "128" else f"fig_surrogate_L{L}.png")
    summary = {}
    for x in th:
        e = {b: np.mean([float(d[f"band_{b}_img_{x}"]) for d in ex]) for b in ("20A", "4A")}
        summary[int(x)] = dict(
            T_ap=dict(explicit=Tm(ex)[list(th).index(x)], gauss_rho=Tm(rho)[list(th).index(x)],
                      gauss_ind=Tm(ind)[list(th).index(x)], uniform=float(co[f"T_ap_{x}"])),
            solvent_ratio={f"{nm}_{b}": np.mean([float(d[f"band_{b}_img_{x}"]) for d in ds]) / e[b]
                           for nm, ds in (("ind", ind), ("rho", rho)) for b in ("20A", "4A")},
            explicit_seed_ratio={b: float(ex[0][f"band_{b}_img_{x}"]) / float(ex[1][f"band_{b}_img_{x}"]) for b in ("20A", "4A")},
            phase_std=dict(explicit=np.mean([float(d[f"phase_std_{x}"]) for d in ex]),
                           gauss_rho=np.mean([float(d[f"phase_std_{x}"]) for d in rho])),
            amp_std=dict(explicit=np.mean([float(d[f"amp_moments_{x}"][1]) for d in ex]),
                         gauss_rho=np.mean([float(d[f"amp_moments_{x}"][1]) for d in rho])),
            coherent=dict(explicit=np.mean([float(d[f"coherent_{x}"]) for d in ex]),
                          gauss_rho=np.mean([float(d[f"coherent_{x}"]) for d in rho])))
    (C.CACHE / ("surrogate_summary.json" if L == "128" else f"surrogate_summary_L{L}.json")).write_text(json.dumps(summary, indent=1, default=float))
    print(json.dumps(summary, indent=1, default=float)[:3000])


if __name__ == "__main__":
    main()
