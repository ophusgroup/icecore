"""Charging as a weak lens: image distortion at the edge of the field against the net charge per area.

    python fig_charging.py

A uniformly charged disk larger than the field gives the phase phi(r) = phi0 - c r^2 with
c = sigma s / (4 eps0) (charging.py). At defocus D the image is displaced by D (lambda / 2 pi) |grad phi|,
which is 2 c D lambda r / (2 pi) at radius r. We plot it at r = 500 A (the edge of a 1000 A field) for 1, 3 and
5 um underfocus, at 300 kV. The red line is the micro-lens that Russo and Henderson (2018, Ultramicroscopy
187:43) measured on ice in 1.2 um holes (focusing at -60 mm), converted to the net charge of a uniform disk. The top axis is the field just outside a large charged sheet, s / (2 eps0),
without the dielectric response of the ice. Writes motion/fig_charging.png.
"""
from __future__ import annotations

import math

import numpy as np

import charging as Q
import common as C

import matplotlib.pyplot as plt  # noqa: E402

R_EDGE = 500.0


def main():
    C.apply()
    rho = np.logspace(-7, -2, 200)                       # e / A^2
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    for D, col in ((1e4, C.GREY), (3e4, C.BLUE), (5e4, C.PURPLE)):
        d = np.array([Q.image_displacement_A(r, R_EDGE, D) for r in rho])
        ax.plot(rho, d, color=col, label=f"{D / 1e4:.0f} µm underfocus")
    ax.axhline(1.0, color=C.INK2, lw=1.2, ls="--")
    ax.text(1.3e-7, 1.12, "1 Å at r = 50 nm", fontsize=14, color=C.INK2, ha="left", va="bottom")
    # the micro-lens of Russo and Henderson 2018 (f = 60 mm), as the net charge of a uniform disk
    lam = Q.wavelength()
    rho_rh = 4 * math.pi / (lam * 6e8) / Q.sigma() / Q.s_over_eps0(1.0)
    ax.axvline(rho_rh, color=C.RED, lw=2.0)
    ax.text(rho_rh * 1.25, 3e-4, "Lens measured by\nRusso and Henderson\n(f = 60 mm)", fontsize=14, color=C.RED,
            va="bottom")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1e-7, 1e-2)
    ax.set_ylim(1e-4, 1e2)
    ax.set_xlabel("Net charge per area (e/Å²)")
    ax.set_ylabel("Image distortion (Å)")
    ax.legend(loc="upper left", fontsize=14)
    dec = lambda v: ["0.1", "1", "10", "100", "1000"][int(round(np.log10(v))) + 1]          # noqa: E731
    ax.set_xticks([1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2])
    ax.set_xticklabels([rf"$10^{{{k}}}$" for k in range(-7, -1)])
    ax.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1, 10, 100])
    ax.set_yticklabels([r"$10^{-4}$", "0.001", "0.01", "0.1", "1", "10", "100"])
    ax.minorticks_off()
    top = ax.secondary_xaxis("top", functions=(lambda r: Q.s_over_eps0(1.0) * np.asarray(r) / 2 * 1e4,
                                               lambda E: np.asarray(E) * 2 / Q.s_over_eps0(1.0) / 1e4))
    top.set_xlabel("Field at the surface (V/µm)", fontsize=16)
    top.set_xticks([0.1, 1, 10, 100, 1000])
    top.set_xticklabels([dec(v) for v in (0.1, 1, 10, 100, 1000)])
    top.minorticks_off()
    C.save(fig, "fig_charging.png")
    for r in (1e-5, 1e-4, 1e-3):
        print(f"{r:.0e} e/A^2: f = {Q.lens_focal_length_A(r) / 1e7:.3g} mm, field {Q.s_over_eps0(r) / 2 * 1e4:.3g} V/um, "
              f"distortion at 3 um {Q.image_displacement_A(r, R_EDGE, 3e4):.3g} A")


if __name__ == "__main__":
    main()
