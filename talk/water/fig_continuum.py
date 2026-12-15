"""Slide figures: the two errors of continuum water against atomic water, on the deck's common error axis.

    /Users/cophus/repos/tempest/.venv/bin/python fig_continuum.py

Input: <ICECORE_DATA>/talk/water/continuum_error.npz (continuum_error.py). Error axis (CONVENTIONS.md): error power over
the shot noise power of one tilt (Poisson noise of a 3 e/A^2 energy-filtered image), band means in the 20, 7 and 3 A
bands, log scale, pass line at 10%.
fig_err_different.png: the solvent noise continuum water leaves out (two water seeds, PSD((c1 - c2)/sqrt 2)). It is
    different in every particle, so in an average of N its power falls as 1 / N, like shot noise: one pass line for any N.
fig_err_same.png: the protein contrast error, |1 - H|^2 P_b. It is the same in every particle, so it stays in an
    average while the shot noise falls: the pass line for an average of N is 10% / N.
Both are drawn at their size on the slide (fonts in true points). Also writes continuum_summary.json for the slide text.
"""
from __future__ import annotations

import json

import numpy as np
import matplotlib.pyplot as plt

import common as C


W, H_FIG, FS = 4.6, 2.42, 13          # inches on the slide, points


def panel(values, tnm, lo, hi, ticks):
    """One plot at slide size: a curve per band, thickness axis, percent ticks."""
    fig = plt.figure(figsize=(W, H_FIG))
    ax = fig.add_axes([0.215, 0.235, 0.765, 0.735])
    for b in C.BANDS:
        ax.plot(tnm, values[b], "-o", color=C.BAND_COLOR[b], ms=6, lw=2.4, zorder=3)
    ax.set_yscale("log")
    ax.set_ylim(lo, hi)
    ax.set_yticks([v for v, _ in ticks])
    ax.set_yticklabels([l for _, l in ticks])
    ax.set_xscale("log")
    ax.set_xticks([25, 50, 100, 200, 400, 800])
    ax.set_xticklabels(["25", "50", "100", "200", "400", "800"])
    ax.minorticks_off()
    ax.set_xlim(21, 960)
    ax.tick_params(labelsize=FS)
    ax.set_xlabel("Lamella thickness (nm)", fontsize=FS + 1, labelpad=2)
    ax.set_ylabel("Error / shot noise\nof one tilt", fontsize=FS, labelpad=3)
    ax.axhline(C.PASS, color=C.INK, lw=1.6, ls="--", zorder=2)
    return fig, ax


def save(fig, name):
    fig.savefig(C.SLIDES / name, dpi=300)               # no tight box: the plot keeps its slide size
    plt.close(fig)
    print("wrote", C.SLIDES / name)


def main():
    C.apply()
    d = np.load(C.CACHE / "continuum_error.npz")
    th = d["thicknesses"]
    tnm = th / 10
    two = bool(d["have_seed2"]) and all(f"band_3A_solv_{int(t)}" in d.files for t in th)
    key = "solv" if two else "res1"
    shot = np.array([float(d[f"shot_{int(t)}"]) for t in th])
    vals = {k: {b: np.array([float(d[f"band_{b}_{k}_{int(t)}"]) for t in th]) / shot for b in C.BANDS}
            for k in (key, "sys1")}
    # different in every particle: one pass line, the same for an average of any N
    fig, ax = panel(vals[key], tnm, 0.01, 1.0, [(0.01, "1%"), (0.1, "10%"), (1, "100%")])
    ax.text(920, 0.066, "pass: one tilt,\nor an average of any N", ha="right", va="top", fontsize=FS, color=C.INK)
    save(fig, "fig_err_different.png")
    # same in every particle: the pass line falls as 1 / N
    fig, ax = panel(vals["sys1"], tnm, 1e-5, 1.0,
                    [(1e-4, "0.01%"), (1e-3, "0.1%"), (1e-2, "1%"), (1e-1, "10%"), (1, "100%")])
    ax.text(920, C.PASS * 1.25, "pass: one tilt", ha="right", va="bottom", fontsize=FS, color=C.INK)
    for N, y in ((100, 1e-3), (1000, 1e-4)):
        ax.axhline(y, color=C.INK, lw=1.4, ls=":", zorder=2)
        ax.text(920, y * 0.8, f"average of {N:,}", ha="right", va="top", fontsize=FS, color=C.INK)
    save(fig, "fig_err_same.png")
    # protein contrast in continuum water against atomic water: 1/H - 1, the largest over the three bands
    H = {int(t): {b: float(d[f"band_{b}_H_{int(t)}"]) for b in C.BANDS} for t in th}
    hi = {t: max(1 / h - 1 for h in H[t].values()) for t in H}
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
