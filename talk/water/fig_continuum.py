"""Slide figure: what continuum water gets wrong, against thickness and spatial frequency.

    /Users/cophus/repos/tempest/.venv/bin/python fig_continuum.py

Inputs: <ICECORE_DATA>/talk/water/continuum_error.npz (continuum_error.py) and ua_water_check.json
(ua_water_check.py). Left: solute contrast in atomic water over continuum water, H(q), per thickness.
Right: band-mean error power over the counting noise of one tilt at 3 e/A^2 (noise session's rule,
approved by Colin). Random errors (the solvent noise continuum water leaves out, united-atom water) differ
in every copy and average down with the noise, so they are read against one tilt (line at 100%).
Systematic error (the contrast scale) repeats in every copy, so it is read as N_max = P_noise / P_err on
the right axis: the number of particles that can be averaged before it shows.
"""
from __future__ import annotations

import json

import numpy as np
import matplotlib.pyplot as plt

import common as C



def main():
    C.apply()
    d = np.load(C.CACHE / "continuum_error.npz")
    ua = json.loads((C.CACHE / "ua_water_check.json").read_text())
    th = d["thicknesses"]
    tnm = th / 10
    q = d["q"]
    two = bool(d["have_seed2"]) and all(f"sys_{int(t)}" in d.files for t in th)
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(12.2, 5.4), gridspec_kw=dict(width_ratios=[1, 1.05], wspace=0.52))
    # ---- left: contrast transfer H(q)
    g = 5                                     # average 5 rings: H = sum(cross) / sum(power)
    k = (len(q) // g) * g
    qg = q[:k].reshape(-1, g).mean(1)
    m = (qg > 0.02) & (qg < 0.34)
    ylab = {}
    for i, t in enumerate(th):
        Pb = d[f"P_b_{int(t)}"][:k].reshape(-1, g).sum(1)
        X = (d[f"H_{int(t)}"] * d[f"P_b_{int(t)}"])[:k].reshape(-1, g).sum(1)
        H = X / Pb
        a1.plot(qg[m], H[m], color=C.RAMP[i], lw=2.6)
        ylab[t] = float(np.median(H[(qg > 0.28) & (qg < 0.34)]))
    # thickness labels at the right edge, spread so they do not overlap
    ys = sorted(ylab.items(), key=lambda kv: kv[1])
    last = -1
    for i, (t, y) in enumerate(ys):
        y = max(y, last + 0.028)
        last = y
        a1.text(0.343, y, f"{t / 10:g} nm", color=C.RAMP[list(th).index(t)] if t >= 1000 else C.INK2, fontsize=14, va="center")
    for lo, hi, lab in ((1 / 25, 1 / 16, "20 Å"), (1 / 5, 1 / 3.2, "4 Å")):
        a1.axvspan(lo, hi, color="#f2f2f2", zorder=0, lw=0)
        a1.text(0.5 * (lo + hi), 1.065, lab, ha="center", fontsize=15, color=C.INK2)
    a1.set_xlim(0, 0.34)
    a1.set_ylim(0.6, 1.05)
    a1.set_xlabel("Spatial frequency (1/Å)")
    a1.set_ylabel("Solute contrast, atomic / continuum")
    # ---- right: band powers over counting noise
    shot = np.array([float(d[f"shot_{int(t)}"]) for t in th])
    col = {"20A": C.BLUE, "4A": C.ORANGE}
    for b in ("20A", "4A"):
        # solvent noise: two seeds when present (PSD((c1 - c2)/sqrt 2)), else the seed-1 residual.
        # contrast error: the scale part |1 - H|^2 P_b, which is precise; the two-seed estimate of all
        # systematic error (sys) agrees with it within its noise at 4 A and is reported in the notes.
        key = "solv" if two else "res1"
        solv = np.array([float(d[f"band_{b}_{key}_{int(t)}"]) for t in th]) / shot
        sysm = np.array([float(d[f"band_{b}_sys1_{int(t)}"]) for t in th]) / shot
        lab = "20 Å" if b == "20A" else "4 Å"
        # random parts: error / counting noise of one tilt; systematic part: also read as N_max = 1 / y
        a2.plot(tnm, solv, "-o", color=col[b], ms=7)
        a2.plot(tnm, np.maximum(sysm, 1e-12), "--o", color=col[b], ms=7, mfc="white")
        ut = [25, 100]
        uv = [ua["250"][f"err_over_shot_{b}"], ua["1000"][f"err_over_shot_{b}"]]
        a2.plot(ut, uv, "s", color=col[b], ms=10, mfc="white", mew=2.2)
    a2.axhline(1.0, color=C.INK, lw=1.6)
    a2.text(900, 1.25, "noise of one tilt", ha="right", fontsize=15, color=C.INK)
    a2.set_xscale("log")
    a2.set_yscale("log")
    a2.set_xticks([25, 50, 100, 200, 400, 800])
    a2.set_xticklabels(["25", "50", "100", "200", "400", "800"])
    a2.set_xlim(20, 1000)
    a2.set_ylim(1.5e-5, 2.2)
    yt = [1e-4, 1e-3, 1e-2, 1e-1, 1]
    a2.set_yticks(yt)
    a2.set_yticklabels(["0.01%", "0.1%", "1%", "10%", "100%"])
    a2.minorticks_off()
    a2.set_xlabel("Lamella thickness (nm)")
    a2.set_ylabel("Error / noise of one tilt")
    a2.set_title("All images: 3 µm underfocus, 3 e/Å² per tilt", fontsize=15, color=C.INK2, loc="right", pad=14)
    # systematic error: N_max on the right axis (same positions, N = 1 / y)
    r = a2.secondary_yaxis("right", functions=(lambda y: 1 / np.maximum(y, 1e-30), lambda n: 1 / np.maximum(n, 1e-30)))
    r.set_yticks([1e4, 1e3, 1e2, 10, 1])
    r.set_yticklabels(["10,000", "1,000", "100", "10", "1"])
    r.minorticks_off()
    r.set_ylabel(r"Particles averaged, $N_{max}$ (systematic)")
    # direct labels instead of a legend
    a2.text(28, 0.42, "solvent noise left out, random", fontsize=15, color=C.INK)
    a2.text(215, 2.3e-4, "contrast error,\nsystematic", fontsize=15, color=C.INK, va="center")
    a2.text(23.5, 1.45e-2, "united atom,\nrandom", fontsize=15, color=C.INK, va="center")
    a2.text(900, 4.5e-5, "20 Å band", fontsize=15, color=C.BLUE, ha="right")
    a2.text(900, 2.2e-5, "4 Å band", fontsize=15, color=C.ORANGE, ha="right")
    C.save(fig, "fig_continuum.png")
    print("solvent noise from two seeds" if two else "solvent noise from the seed-1 residual")


if __name__ == "__main__":
    main()
