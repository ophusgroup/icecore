"""Backup figure: partial coherence envelopes against resolution, next to the focus spread of the lamella itself.

    python fig_incoherence.py

Analytic curves from common.py parameters:
    temporal  E_t(q) = exp[-(pi lambda Delta q^2)^2 / 2],  Delta = Cc sigma_E / E*  (rms focal spread)
    spatial   E_s(q) = exp[-(pi alpha / lambda)^2 (Cs lambda^3 q^3 - df lambda q)^2],  alpha the 1/e semi-angle
    thickness sinc(pi lambda q^2 t / 2): the mean transfer of scatterers spread evenly through a lamella of
              thickness t about the focal plane. This term is coherent: multislice or a CTF per slab includes
              it, and a projection model leaves it out.
Output: beam_detection/fig_incoherence.png
"""
from __future__ import annotations

import numpy as np

import common as cm


def main():
    plt = cm.apply_style()
    d = np.geomspace(2.5, 60, 500)
    q = 1 / d
    lam = cm.LAM
    spread = cm.focal_spread()
    spread_cfeg = cm.focal_spread(0.3)
    t = 2000.0
    x = np.pi * lam * q ** 2 * t / 2
    curves = [
        (f"Energy spread 0.8 eV", cm.temporal_envelope(q, spread), cm.INK, "-"),
        (f"Energy spread 0.3 eV", cm.temporal_envelope(q, spread_cfeg), cm.INK, ":"),
        ("Illumination 0.02 mrad, 3 µm", cm.spatial_envelope(q, 0.02e-3, 3e4), cm.BLUE, "-"),
        ("Illumination 0.02 mrad, 6 µm", cm.spatial_envelope(q, 0.02e-3, 6e4), cm.BLUE, "--"),
        ("Illumination 0.05 mrad, 3 µm", cm.spatial_envelope(q, 0.05e-3, 3e4), cm.PURPLE, "-"),
        ("Focus spread of a 200 nm lamella", np.sinc(x / np.pi), cm.ORANGE, "-"),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    for lo, hi in cm.BANDS.values():
        ax.axvspan(1 / hi, 1 / lo, color="#f1f1f1", zorder=0, lw=0)
    for name, y, c, ls in curves:
        ax.plot(d, y, color=c, ls=ls, label=name)
    ax.axhline(0, color=cm.AXIS, lw=1.0)
    ax.text(20, 1.08, "20 Å", ha="center", color=cm.INK2, fontsize=14)
    ax.text(4.0, 1.08, "4 Å", ha="center", color=cm.INK2, fontsize=14)
    ax.set_xscale("log")
    ax.set_xlim(60, 2.5)
    ax.set_ylim(-0.25, 1.15)
    ax.set_xticks([50, 20, 10, 5, 4, 3])
    ax.set_xticklabels(["50", "20", "10", "5", "4", "3"])
    ax.set_yticks([0, 0.5, 1])
    ax.set_xlabel("Resolution (Å)")
    ax.set_ylabel("Transfer")
    ax.legend(loc="lower left", fontsize=13, handlelength=1.6, borderaxespad=0.2, frameon=True, facecolor="white", edgecolor="none", framealpha=1.0)
    cm.save(fig, "fig_incoherence.png")
    print(f"focal spread 0.8 eV: {spread:.1f} A rms; 0.3 eV: {spread_cfeg:.1f} A; "
          f"200 nm lamella: {t / np.sqrt(12):.0f} A rms")
    for b, (lo, hi) in cm.BANDS.items():
        qb = np.linspace(lo, hi, 200)
        print(b, "E_t %.4f" % cm.temporal_envelope(qb, spread).mean(),
              "E_s(0.02,3um) %.3f" % cm.spatial_envelope(qb, 0.02e-3, 3e4).mean(),
              "E_s(0.02,6um) %.3f" % cm.spatial_envelope(qb, 0.02e-3, 6e4).mean(),
              "E_s(0.05,3um) %.3f" % cm.spatial_envelope(qb, 0.05e-3, 3e4).mean())


if __name__ == "__main__":
    main()
