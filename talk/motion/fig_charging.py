"""Charging as a weak lens: image distortion at the edge of the field against the net charge per area.

    python fig_charging.py

A uniformly charged disk larger than the field gives the phase phi(r) = phi0 - c r^2 with
c = sigma s / (4 eps0) (charging.py). At defocus D the image is displaced by D (lambda / 2 pi) |grad phi|,
which is 2 c D lambda r / (2 pi) at radius r. We plot it at r = 500 A (the edge of a 1000 A field) for 1, 3 and
5 um underfocus, at 300 kV. The red line is the micro-lens that Russo and Henderson (2018, Ultramicroscopy
187:43) measured on ice in 1.2 um holes (focusing at -60 mm), converted to the net charge of a uniform disk. The blue dot is the apparent shift at 3 um underfocus. Writes motion/fig_charging.png.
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
    ax.text(1.3e-7, 1.12, "1 Å", fontsize=14, color=C.INK2, ha="left", va="bottom")
    # the micro-lens of Russo and Henderson 2018 (f = 60 mm), as the net charge of a uniform disk
    lam = Q.wavelength()
    rho_rh = 4 * math.pi / (lam * 6e8) / Q.sigma() / Q.s_over_eps0(1.0)
    ax.axvline(rho_rh, color=C.RED, lw=2.0)
    d3 = Q.image_displacement_A(rho_rh, R_EDGE, 3e4)
    ax.plot([rho_rh], [d3], "o", color=C.BLUE, ms=9, zorder=5)
    ax.annotate(f"{d3:.3f} Å", xy=(rho_rh, d3), xytext=(2.2e-6, 0.15), fontsize=14, color=C.BLUE, ha="center",
                va="bottom", arrowprops=dict(arrowstyle="-", color=C.BLUE, lw=1.2, shrinkB=6))
    ax.text(rho_rh * 1.25, 3e-4, "Lens measured by\nRusso and Henderson\n(f = 60 mm)", fontsize=14, color=C.RED,
            va="bottom")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1e-7, 1e-2)
    ax.set_ylim(1e-4, 1e2)
    ax.set_xlabel("Net charge per area (e/Å²)")
    ax.set_ylabel("Apparent shift (Å)")
    ax.set_title("Feature 50 nm from the center of the lens", fontsize=16, pad=10)
    ax.legend(loc="upper left", fontsize=14)
    ax.set_xticks([1e-7, 1e-6, 1e-5, 1e-4, 1e-3, 1e-2])
    ax.set_xticklabels([rf"$10^{{{k}}}$" for k in range(-7, -1)])
    ax.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1, 10, 100])
    ax.set_yticklabels([r"$10^{-4}$", "0.001", "0.01", "0.1", "1", "10", "100"])
    ax.minorticks_off()
    C.save(fig, "fig_charging.png")
    print(f"measured lens: {rho_rh:.3g} e/A^2, surface field {Q.s_over_eps0(rho_rh) / 2 * 1e4:.3g} V/um, "
          f"shift at 50 nm and 3 um underfocus {d3:.3g} A; 1 A needs {1 / d3:.3g} times the charge")


if __name__ == "__main__":
    main()
