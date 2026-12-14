"""Mean inner potential (MIP) of water and vitreous ice: isolated atoms against measurements and DFT.

Every value is scaled to 0.94 g/cm^3 (the vitreous ice density of the forward model) with MIP proportional
to mass density. Sources and the density each value was reported at are in mip_literature.md.
The isolated-atom value uses Kirkland f(0): V0 = 2 pi a0 e sum_i f_i(0) / Omega.
"""
from __future__ import annotations

import math

import common as C
from icefwd import physics as ph

RHO = 0.94


def iam_ice(rho=RHO):
    f0 = ph.scattering_factor(8, 0.0) + 2 * ph.scattering_factor(1, 0.0)
    return float(2 * math.pi * ph.A0_E * f0 * ph.water_number_density(rho))


def rows():
    s1 = RHO / 1.0      # reported at 1 g/cm^3 (or density-corrected to it by Yesibolati et al. Table 1)
    s97 = RHO / 0.997   # liquid water at 25 C
    return [
        # label, value, error, colour
        ("Isolated atoms (Kirkland)", iam_ice(), 0.0, C.INK),
        ("Liquid water, holography\nYesibolati et al. 2020", 4.48 * s97, 0.19 * s97, C.BLUE),
        ("Vitreous ice, holography\nHarscher and Lichte 1998", 3.5, 1.2, C.BLUE),
        ("DFT, Remsing et al. 2014", 4.32 * s1, 0.20 * s1, C.ORANGE),
        ("DFT, Leung 2010", 3.94 * s1, 0.0, C.ORANGE),
        ("DFT, Kathmann et al. 2009", 3.87 * s1, 0.0, C.ORANGE),
        ("cryoEM simulation input\nShang and Sigworth 2012", 3.6, 0.0, C.GREEN),
    ]


def main():
    C.apply()
    R = rows()
    for r in R:
        print(f"{r[0].replace(chr(10), ' / '):55s} {r[1]:.2f} +- {r[2]:.2f} V")
    fig, ax = C.plt.subplots(figsize=(7.4, 4.9))
    y = list(range(len(R)))[::-1]
    iam = R[0][1]
    ax.axvline(iam, color=C.INK, lw=1.2, ls=":", zorder=0)
    for yi, (label, v, e, col) in zip(y, R):
        ax.errorbar(v, yi, xerr=e if e > 0 else None, fmt="o", color=col, ms=10, capsize=5, lw=2.2)
        txt = f"{v:.2f} V" if e == 0 else (f"{v:.1f} ± {e:.1f} V" if e >= 1 else f"{v:.2f} ± {e:.2f} V")
        ax.text(4.82, yi, txt, va="center", fontsize=14, color=col)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in R], fontsize=13)
    ax.set_xlim(2.2, 5.75)
    ax.set_xticks([2.5, 3.0, 3.5, 4.0, 4.5])
    ax.set_ylim(-0.6, len(R) - 0.4)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Mean inner potential at 0.94 g/cm³ (V)")
    C.save(fig, "fig_mip.png")


if __name__ == "__main__":
    main()
