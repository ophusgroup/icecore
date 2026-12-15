"""Energy filter slide figure: slit width sweep, error and signal over the shot noise of one tilt.

    python fig_energy_filter.py

Reads energy_filter_t<t>.json (energy_filter.py) for 100, 200 and 400 nm. Left: error of the electrons each slit
passes, against the 15 eV zero-loss model, over the shot noise power of one tilt of the zero-loss image (dot
200 nm, bar 100 to 400 nm). Right: signal over shot noise power of one tilt of the image each slit gives, 200 nm,
with the fraction of incident electrons that reach the camera. Drawn at slide size (6.5 x 3.95 in); no text under 12 pt.
Output: beam_detection/fig_energy_filter.png
"""
from __future__ import annotations

import json

import numpy as np

import common as cm

SLITS = ["none", "30", "20", "15", "10", "5"]
BANDS = [("20A", "20 Å: shape", cm.BLUE), ("7A", "7 Å: helices, sheets", cm.GREEN),
         ("3A", "3 Å: side chains", cm.ORANGE)]


def main():
    plt = cm.apply_style()
    d = {t: json.loads((cm.CACHE / f"energy_filter_t{t}.json").read_text()) for t in (1000, 2000, 4000)}
    W, H = 6.5, 3.95
    fig = plt.figure(figsize=(W, H))
    x = np.arange(len(SLITS))
    axA = fig.add_axes([0.95 / W, 0.78 / H, 2.1 / W, 2.6 / H])
    axB = fig.add_axes([4.0 / W, 0.78 / H, 2.45 / W, 2.6 / H])
    for ax in (axA, axB):
        ax.set_xticks(x)
        ax.set_xticklabels(["no\nfilter"] + SLITS[1:], fontsize=12.5)
        ax.set_xlim(-0.5, len(SLITS) - 0.5)
        ax.tick_params(axis="y", labelsize=12)
        ax.grid(True, axis="y", color=cm.GRID)
        ax.grid(False, axis="x")
    # left: error against the 15 eV model
    axA.set_yscale("log")
    axA.set_ylim(1e-4, 1.0)
    axA.axhline(cm.PASS_LINE, color=cm.INK2, lw=1.4, ls="--")
    axA.text(3.6, cm.PASS_LINE * 1.25, "10%", ha="center", va="bottom", fontsize=12.5, color=cm.INK2)
    for j, (b, _, c) in enumerate(BANDS):
        dx = (j - 1) * 0.18
        for i, s in enumerate(SLITS[:3]):
            v = [d[t]["slits"][s]["err"][b] for t in (1000, 2000, 4000)]
            axA.plot([i + dx] * 2, [min(v), max(v)], color=c, lw=4.5, alpha=0.35, solid_capstyle="round")
            axA.plot([i + dx], [v[1]], "o", color=c, ms=6.5, mec="white", mew=0.8)
    axA.text(3.05, 4.5e-3, "almost\nnone", ha="center", va="bottom", fontsize=12, color=cm.INK2, linespacing=1.05)
    axA.text(4.5, 2.2e-4, "no\nlosses\npass", ha="center", va="bottom", fontsize=12.5, color=cm.INK2,
             linespacing=1.05)
    axA.set_ylabel("Error / shot noise\npower of one tilt", fontsize=12.5)
    axA.set_xlabel("Slit width (eV)", fontsize=12.5)
    # right: signal / shot noise of the image each slit gives, 200 nm
    for b, _, c in BANDS:
        y = [d[2000]["slits"][s]["snr"][b] for s in SLITS]
        axB.plot(x, y, "-o", color=c, ms=6, mec="white", mew=0.8, lw=2)
    axB.set_ylim(0, 2.0)
    axB.set_ylabel("Signal / shot noise\npower of one tilt", fontsize=12.5)
    axB.set_xlabel("Slit width (eV)", fontsize=12.5)
    for i, s in enumerate(SLITS):
        axB.text(i, 1.86, f"{d[2000]['slits'][s]['mean_I']:.2f}", ha="center", va="center", fontsize=12,
                 color=cm.INK2)
    axB.text(-0.45, 1.68, "beam fraction on the camera", ha="left", va="center", fontsize=12,
             color=cm.INK2)
    # key: bands, dot and bar
    xk = 0.05
    for b, lab, c in BANDS:
        fig.text(xk / W, (H - 0.17) / H, lab, ha="left", va="center", fontsize=12, color=c, fontweight="bold")
        xk += {"20A": 1.35, "7A": 2.05, "3A": 0}[b]
    fig.add_artist(plt.Line2D([4.97 / W], [(H - 0.17) / H], marker="o", color=cm.INK2, ms=6, mec="white", ls=""))
    fig.text(5.05 / W, (H - 0.17) / H, "200 nm", va="center", fontsize=12, color=cm.INK)
    fig.add_artist(plt.Line2D([4.97 / W, 5.2 / W], [(H - 0.42) / H] * 2, color=cm.INK2, lw=4.5, alpha=0.35,
                              solid_capstyle="round"))
    fig.text(5.27 / W, (H - 0.42) / H, "100 to 400 nm", va="center", fontsize=12, color=cm.INK)
    cm.save_fixed(fig, "fig_energy_filter.png")
    for s in SLITS:
        r = d[2000]["slits"][s]
        print(s, f"I {r['mean_I']:.3f}", {b: f"{r['err'][b]:.2g}" for b, _, _ in BANDS},
              {b: f"{r['snr'][b]:.3g}" for b, _, _ in BANDS})


if __name__ == "__main__":
    main()
