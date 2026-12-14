"""Fraction of each element's elastic scattering beyond the band limit of the pixel grid, 300 kV.

The multislice potential is band-limited to 2/3 of Nyquist, q_BL = 1/(3 dx), which is the angle
theta_BL = lambda / (3 dx). The fraction is sigma(q > q_BL) / sigma(all q), from the projected first-Born
cross-section of the isolated atom (Kirkland scattering factors, icefwd.physics.cross_section_beyond).
Writes fig_bandlimit.png and bandlimit_fractions.json in the slide folder.
"""
from __future__ import annotations

import json

import numpy as np

import common as C
from icefwd import physics as ph

E = 300e3
APERTURE_MRAD = 10.0
ELEMENTS = [(8, "O", C.RED), (7, "N", C.BLUE), (6, "C", C.INK), (1, "H", C.GREY)]


def fractions(dx):
    lam = ph.wavelength(E)
    out = {}
    for Z, sym, _ in ELEMENTS:
        tot = ph.cross_section_beyond(Z, 0.0, E)
        out[sym] = np.array([ph.cross_section_beyond(Z, 1.0 / (3.0 * d), E) / tot for d in dx])
    return lam, out


def main():
    C.apply()
    dx = np.geomspace(0.05, 2.0, 61)
    lam, frac = fractions(dx)
    table_dx = [0.0625, 0.125, 0.25, 0.5, 1.0, 2.0]
    _, ftab = fractions(np.array(table_dx))
    dx_ap = lam / (3 * APERTURE_MRAD * 1e-3)
    table = {"wavelength_A": lam, "pixel_where_band_limit_equals_aperture_A": dx_ap,
             "pixel_A": table_dx, "theta_BL_mrad": [1e3 * lam / (3 * d) for d in table_dx],
             "fraction_beyond_band_limit": {k: [round(float(x), 4) for x in v] for k, v in ftab.items()}}
    (C.SLIDES / "bandlimit_fractions.json").write_text(json.dumps(table, indent=1))
    print(json.dumps(table, indent=1))

    fig, ax = C.plt.subplots(figsize=(6.6, 4.7))
    ax.axvspan(dx_ap, dx[-1], color="#fde3d3", zorder=0, lw=0)
    ax.text(np.sqrt(dx_ap * dx[-1]), 0.13, "band limit\ninside the\naperture",
            ha="center", va="bottom", fontsize=14, color=C.ORANGE)
    for _, sym, col in ELEMENTS:
        ax.plot(dx, 100 * frac[sym], color=col, label=sym)
    o = dict(zip(table_dx, ftab["O"]))
    for d in (0.125, 0.25, 0.5):
        ax.plot(d, 100 * o[d], "o", color=C.RED, ms=8, zorder=5)
        ax.annotate(f"{100 * o[d]:.0f}%", (d, 100 * o[d]), xytext=(-12, 8), textcoords="offset points",
                    ha="right", fontsize=15, color=C.RED)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(dx[0], dx[-1])
    ax.set_ylim(0.1, 100)
    ax.set_xticks([0.05, 0.1, 0.25, 0.5, 1, 2])
    ax.set_xticklabels(["0.05", "0.1", "0.25", "0.5", "1", "2"])
    ax.set_yticks([0.1, 1, 10, 100])
    ax.set_yticklabels(["0.1%", "1%", "10%", "100%"])
    ax.set_xlabel("Pixel size (Å)")
    ax.set_ylabel("Scattering beyond band limit")
    ax.legend(loc="lower right", ncol=2, bbox_to_anchor=(0.62, 0.0), handlelength=1.4, columnspacing=1.0)
    top = ax.secondary_xaxis("top", functions=(lambda d: 1e3 * lam / (3 * d), lambda t: 1e3 * lam / (3 * t)))
    top.set_xticks([50, 20, 10, 5])
    top.set_xticklabels(["50", "20", "10", "5"])
    top.set_xlabel("Band limit θ$_{max}$ at $k$ = 2/3 (mrad)", fontsize=16, color=C.INK2)
    top.tick_params(colors=C.INK2)
    top.spines["top"].set_color(C.AXIS)
    C.save(fig, "fig_bandlimit.png")


if __name__ == "__main__":
    main()
