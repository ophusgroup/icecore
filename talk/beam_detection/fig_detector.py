"""Backup figure: MTF and DQE of counting detectors at 300 kV against spatial frequency, with the bands marked.

    python fig_detector.py

Falcon 4i DQE at 0, 1/2 and 1 x Nyquist and the K3 lower bound at 1/2 Nyquist are published values (common.py).
The Falcon 4i MTF is our estimate sqrt(DQE / DQE(0)), which assumes a white noise power spectrum. The ideal
pixel MTF sinc(f / 2) is drawn for reference. The 20, 7 and 3 A
bands are drawn for the detector pixel of common.PIXEL_DET_A at the specimen.
Output: beam_detection/fig_detector.png
"""
from __future__ import annotations

import numpy as np

import common as cm


def main():
    plt = cm.apply_style()
    fig, ax = plt.subplots(figsize=(7.2, 4.4))
    qn = 1 / (2 * cm.PIXEL_DET_A)
    for name, (lo, hi) in cm.BANDS.items():
        ax.axvspan(lo / qn, min(hi / qn, 1.0), color="#f1f1f1", zorder=0, lw=0)
        ax.text(0.5 * (lo + min(hi, qn)) / qn, 1.04, name.replace("A", " Å"), ha="center", color=cm.INK2,
                fontsize=14)
    f = np.linspace(0, 1, 200)
    ax.plot(f, np.sinc(f / 2), color=cm.GREY, ls=":", lw=2.2, label="Ideal pixel MTF")
    fal = cm.DETECTORS["Falcon 4i"]
    ax.plot(fal["f"], fal["dqe"], color=cm.BLUE, marker="o", ms=7, label="Falcon 4i DQE, datasheet")
    ax.plot(fal["f"], fal["mtf"], color=cm.BLUE, ls="--", marker="o", ms=7, mfc="white",
            label="Falcon 4i MTF, estimate")
    k3 = cm.DETECTORS["K3"]
    ax.plot(k3["f_dqe"], k3["dqe"], ls="none", marker="^", ms=10, color=cm.ORANGE, label="K3 DQE, lower bound")
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1.1)
    ax.set_yticks([0, 0.25, 0.5, 0.75, 1.0])
    ax.set_xlabel(f"Spatial frequency / Nyquist ({cm.PIXEL_DET_A:g} Å pixels)")
    ax.set_ylabel("MTF, DQE")
    ax.legend(loc="lower left", fontsize=13, handlelength=1.8, borderaxespad=0.2, frameon=True, facecolor="white",
              edgecolor="none", framealpha=1.0)
    cm.save(fig, "fig_detector.png")


if __name__ == "__main__":
    main()
