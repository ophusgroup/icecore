"""Slide figure: what each water model gets wrong, on the deck's common error axis.

    /Users/cophus/repos/tempest/.venv/bin/python fig_continuum.py

Inputs: <ICECORE_DATA>/talk/water/continuum_error.npz (continuum_error.py) and ua_water_check.json
(ua_water_check.py). Error axis (CONVENTIONS.md): error power over the shot noise power of one tilt
(Poisson noise of a 3 e/A^2 energy-filtered image), band means in the 20, 7 and 3 A bands, log scale,
pass line at 10%; for an average of N particles a systematic error must be below 10% / N.
Left, random errors: the water arrangement differs around each particle (and moves under the beam), so
these average out over particles like shot noise. The noise from the water arrangement, which continuum
water leaves out (two water seeds, PSD((c1 - c2)/sqrt 2)), and the error of united-atom water against
explicit water (water only; proteins keep every atom).
Right, systematic error (the same in every image, does not average out): the protein contrast error of
continuum water against atomic water, |1 - H|^2 P_b.
"""
from __future__ import annotations

import json

import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

import common as C


def pct(ax):
    ax.set_yscale("log")
    ax.set_ylim(1.2e-5, 4.0)
    ax.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1])
    ax.set_yticklabels(["0.01%", "0.1%", "1%", "10%", "100%"])
    ax.set_xscale("log")
    ax.set_xticks([25, 50, 100, 200, 400, 800])
    ax.set_xticklabels(["25", "50", "100", "200", "400", "800"])
    ax.minorticks_off()
    ax.set_xlim(20, 1000)
    ax.set_xlabel("Lamella thickness (nm)")


def main():
    C.apply()
    d = np.load(C.CACHE / "continuum_error.npz")
    ua = json.loads((C.CACHE / "ua_water_check.json").read_text())
    th = d["thicknesses"]
    tnm = th / 10
    two = bool(d["have_seed2"]) and all(f"band_3A_solv_{int(t)}" in d.files for t in th)
    key = "solv" if two else "res1"
    shot = np.array([float(d[f"shot_{int(t)}"]) for t in th])
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(10.2, 5.0), sharey=True, gridspec_kw=dict(wspace=0.07))
    for b in C.BANDS:
        col = C.BAND_COLOR[b]
        solv = np.array([float(d[f"band_{b}_{key}_{int(t)}"]) for t in th]) / shot
        sysm = np.array([float(d[f"band_{b}_sys1_{int(t)}"]) for t in th]) / shot
        a1.plot(tnm, solv, "-o", color=col, ms=7, zorder=3)
        a1.plot([25, 100], [ua["250"][f"err_over_shot_{b}"], ua["1000"][f"err_over_shot_{b}"]], "s",
                color=col, ms=10, mfc="white", mew=2.4, zorder=3)
        a2.plot(tnm, sysm, "-o", color=col, ms=7, zorder=3)
    for ax in (a1, a2):
        pct(ax)
        ax.axhline(C.PASS, color=C.INK, lw=1.6, ls="--", zorder=2)
    a1.set_ylabel("Error power / shot noise power of one tilt", fontsize=15)
    a1.set_title("Random: a different water\narrangement around each particle", fontsize=16, pad=8)
    a2.set_title("Systematic: the same\nin every image", fontsize=16, pad=8)
    # pass lines
    a1.text(560, 0.08, "pass for one tilt", ha="right", va="top", fontsize=15, color=C.INK)
    tr = a2.get_yaxis_transform()        # x in axes units, y in data units: labels right of the plot
    a2.text(1.03, C.PASS, "pass for\none tilt", transform=tr, va="center", fontsize=14, color=C.INK, clip_on=False)
    for N, y in ((100, 1e-3), (1000, 1e-4)):
        a2.axhline(y, color=C.INK2, lw=1.2, ls=":", zorder=2)
        a2.text(1.03, y, f"pass for an\naverage of {N:,}", transform=tr, va="center", fontsize=14, color=C.INK2,
                clip_on=False)
    # what each mark is
    a1.text(22, 1.35, "noise from the water arrangement,\nleft out by continuum water", fontsize=14, color=C.INK,
            va="center")
    a1.text(118, 3.2e-3, "united atom\nagainst explicit water", fontsize=14, color=C.INK, va="center")
    # protein contrast in continuum water against atomic water: 1/H - 1, the largest over the three bands
    H = {int(t): {b: float(d[f"band_{b}_H_{int(t)}"]) for b in C.BANDS} for t in th}
    hi = {t: max(1 / h - 1 for h in H[t].values()) for t in H}
    a2.text(22, 1.0, f"continuum water: protein\ncontrast {100 * hi[1000]:.0f}% too high at\n100 nm, "
            f"{100 * hi[8000]:.0f}% at 800 nm", fontsize=14, color=C.INK, va="center")
    hb = [Line2D([], [], color=C.BAND_COLOR[b], lw=3, marker="o", ms=7) for b in C.BANDS]
    a1.legend(hb, [C.BAND_LABEL[b] for b in C.BANDS], loc="lower right", fontsize=15,
              handlelength=1.6, borderaxespad=0.3, labelspacing=0.3)
    C.save(fig, "fig_continuum.png")
    # the numbers the slide text and notes quote (build_slides.py runs without numpy)
    solv = {b: [float(d[f"band_{b}_{key}_{int(t)}"]) / s for t, s in zip(th, shot)] for b in C.BANDS}
    sys1 = {b: [float(d[f"band_{b}_sys1_{int(t)}"]) / s for t, s in zip(th, shot)] for b in C.BANDS}
    summ = dict(rowb=str(d["rowb"]), rowc=str(d["rowc"]), thicknesses_A=[int(t) for t in th],
                solvent_over_shot=solv, sys1_over_shot=sys1, H=H, contrast_too_high=hi,
                solvent_max=max(max(v) for v in solv.values()),
                n_pass_7A={int(t): C.PASS / v for t, v in zip(th, sys1["7A"])})
    (C.CACHE / "continuum_summary.json").write_text(json.dumps(summ, indent=1))
    print("solvent noise from two seeds" if two else "solvent noise from the seed-1 residual")


if __name__ == "__main__":
    main()
