"""Shared numbers, paths and plot style for the mean inner potential (MIP) slide.

Isolated-atom values use the Kirkland scattering factors of icefwd (imported read-only from ../../forward):
V0 = 2 pi a0 e sum_i f_i(0) / Omega. Run with the forward Python:
    ~/data/icecore/forward/bin/py fig_mip.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "forward"))

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
SLIDES = TALK / "mip"

INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#b0b0b0"
BLUE = "#257de0"
ORANGE = "#f47230"
GREEN = "#00a884"
GREY = "#8c8c8c"
BAND = "#d9e8f7"

RHO_ICE = 0.94        # vitreous ice density of the forward model, g/cm^3
RHO_PROTEIN = 1.35    # protein density, g/cm^3
# average residue composition used for the protein value (C, H, N, O, S per residue)
RESIDUE = {6: 4.94, 1: 7.76, 7: 1.36, 8: 1.48, 16: 0.04}
MASS = {1: 1.008, 6: 12.011, 7: 14.007, 8: 15.999, 16: 32.06}

# Measured liquid water, Yesibolati et al., PRL 124, 065502 (2020): 4.48 +- 0.19 V at 25 C (0.997 g/cm^3)
V_WATER_MEAS, V_WATER_ERR, RHO_WATER_MEAS = 4.48, 0.19, 0.997


def f0(Z):
    import numpy as np
    from icefwd import physics as ph
    return float(ph.scattering_factor(Z, np.array([0.0]))[0])


def iam_water(rho=RHO_ICE):
    from icefwd import physics as ph
    return 2 * math.pi * ph.A0_E * (f0(8) + 2 * f0(1)) * ph.water_number_density(rho)


def iam_protein(rho=RHO_PROTEIN):
    from icefwd import physics as ph
    m = sum(n * MASS[z] for z, n in RESIDUE.items())
    fsum = sum(n * f0(z) for z, n in RESIDUE.items())
    return 2 * math.pi * ph.A0_E * fsum * rho / (m / ph.AVOGADRO) * 1e-24


def water_ratio():
    """Measured / isolated atoms for liquid water at the density of the measurement, with its 1 sigma."""
    r = V_WATER_MEAS / iam_water(RHO_WATER_MEAS)
    return r, r * V_WATER_ERR / V_WATER_MEAS


def apply():
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "font.family": "Arial", "font.size": 17, "axes.labelsize": 18,
        "xtick.labelsize": 15, "ytick.labelsize": 15, "legend.fontsize": 15,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
        "axes.edgecolor": AXIS, "axes.linewidth": 1.2, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "lines.linewidth": 2.8, "legend.frameon": False,
        "savefig.dpi": 250,
    })


def save(fig, name):
    SLIDES.mkdir(parents=True, exist_ok=True)
    out = SLIDES / name
    fig.savefig(out, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("wrote", out)
    return out
