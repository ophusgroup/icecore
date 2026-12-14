"""Shared setup for the beam and detection slides: microscope parameters, paths, plot style.

Every parameter of the typical cryoET setup is defined here once, with its source. Values marked
ESTIMATE are typical values we assumed, not measurements of a particular microscope.

Numerical scripts need only numpy, scipy and matplotlib. Data paths come from ICECORE_DATA
(default ~/data/icecore) or from command line arguments, and nothing here needs a GPU.
"""
from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore"))
FORWARD_RUNS = DATA / "forward" / "runs"
CACHE = DATA / "talk" / "beam_detection"
SLIDES = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/beam_detection"

# ------------------------------------------------------------------ physical constants
M0C2_EV = 510998.95
HC_EV_A = 12398.419843


def wavelength(energy_ev: float) -> float:
    """Relativistic electron wavelength in Angstrom (same as icefwd.physics.wavelength)."""
    return HC_EV_A / math.sqrt(energy_ev * (2.0 * M0C2_EV + energy_ev))


# ------------------------------------------------------------------ typical cryoET setup
E0 = 300e3                       # eV
LAM = wavelength(E0)             # 0.01969 A
DEFOCUS = 3.0e4                  # A, underfocus at the lamella mid-plane (forward default; cryoET uses 2-6 um)
CS = 2.7e7                       # A, Titan Krios objective (Thermo spec, forward default)
CC = 2.7e7                       # A, Titan Krios objective (Thermo spec)
APERTURE_MRAD = 10.0             # objective aperture semi-angle (forward default)
DE_FWHM = 0.8                    # eV, X-FEG energy spread (ESTIMATE of a typical value; E-CFEG about 0.3-0.4 eV)
ALPHA_MRAD = 0.02                # illumination semi-angle, 1/e of a Gaussian (ESTIMATE)
ASTIG_A = 500.0                  # A, residual astigmatism, defocus difference df1 - df2 (ESTIMATE, 50 nm)
BEAM_TILT_MRAD = 0.2             # residual beam tilt (axial coma) after alignment (ESTIMATE)
FIELD_A = 1.0e4                  # A, field of view across the tilt axis (1 um, ESTIMATE)
TILT_MAX_DEG = 60.0              # tilt range +-60 deg
TILT_STEP_DEG = 3.0              # 3 deg steps (dose-symmetric scheme)
DOSE_PER_TILT = 3.0              # e/A^2, the noise session's dose per tilt
N_PARTICLES = 1.0e4              # copies averaged in the subtomogram average (noise session's example)
PIXEL_DET_A = 1.5                # A, detector pixel at the specimen (ESTIMATE, subtomogram averaging data)
MAG_ANISO = 0.005                # anisotropic magnification, major/minor - 1 (ESTIMATE, 0.5%)
INEL_MFP_A = 3950.0              # A, ice at 300 kV (Rice et al. 2018, as in the forward runs)
COINCIDENCE_LOSS = 0.03          # fractional count loss at a typical dose rate (PLACEHOLDER, to be sourced)
SLIT_INELASTIC_FRACTION = 0.05   # fraction of single-loss electrons inside a 20 eV slit (PLACEHOLDER)
# counting detector MTF at 300 kV against the fraction of detector Nyquist (PLACEHOLDER: ideal pixel sinc)
DET_F = [0.0, 0.25, 0.5, 0.75, 1.0]
DET_MTF = [1.0, 0.974, 0.900, 0.784, 0.637]

BANDS = {"20A": (1 / 25.0, 1 / 16.0), "4A": (1 / 5.0, 1 / 3.2)}   # same as icefwd.metrics.BANDS


def relativistic_factor(e_ev: float = E0) -> float:
    """dU*/U* per dU/U, with U* = U (1 + eU / 2 m c^2) the relativistically corrected voltage."""
    return (1 + e_ev / M0C2_EV) / (1 + e_ev / (2 * M0C2_EV))


def focal_spread(de_fwhm: float = DE_FWHM, cc: float = CC, e_ev: float = E0) -> float:
    """rms focal spread (A) from the energy spread alone: Cc (sigma_E / E) times the relativistic factor."""
    sigma_e = de_fwhm / (2 * math.sqrt(2 * math.log(2)))
    return cc * sigma_e / e_ev * relativistic_factor(e_ev)


# ------------------------------------------------------------------ transfer functions
def chi(qx, qy, defocus=DEFOCUS, cs=CS, astig=0.0, astig_angle=0.0, lam=LAM):
    """Aberration phase (rad), defocus > 0 is underfocus (icefwd.optics convention).

    astig is the defocus difference df1 - df2 between the two principal directions."""
    q2 = qx * qx + qy * qy
    phi = np.arctan2(qy, qx)
    df = defocus + 0.5 * astig * np.cos(2 * (phi - astig_angle))
    return math.pi * lam * q2 * (0.5 * cs * lam * lam * q2 - df)


def temporal_envelope(q, spread, lam=LAM):
    return np.exp(-0.5 * (math.pi * lam * spread) ** 2 * q ** 4)


def spatial_envelope(q, alpha_rad, defocus=DEFOCUS, cs=CS, lam=LAM):
    """Gaussian source with 1/e semi-angle alpha (Frank 1973), as in icefwd.optics."""
    dchi = 2 * math.pi * lam * q * (cs * lam * lam * q * q - defocus)
    return np.exp(-(alpha_rad / (2.0 * lam)) ** 2 * dchi ** 2)


# ------------------------------------------------------------------ plot style (as the other slide sessions)
INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#b0b0b0"
BLUE = "#257de0"
ORANGE = "#f47230"
GREEN = "#00a884"
PURPLE = "#6a4ce2"
GREY = "#8c8c8c"
RED = "#a51c1c"


def apply_style():
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "font.family": "Arial", "font.size": 17, "axes.labelsize": 18,
        "xtick.labelsize": 15, "ytick.labelsize": 15, "legend.fontsize": 15,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
        "axes.edgecolor": AXIS, "axes.linewidth": 1.2, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "lines.linewidth": 2.8, "legend.frameon": False,
        "savefig.dpi": 250, "mathtext.fontset": "custom", "mathtext.rm": "Arial",
        "mathtext.it": "Arial:italic",
    })
    return plt


def save(fig, name):
    import matplotlib.pyplot as plt
    SLIDES.mkdir(parents=True, exist_ok=True)
    out = SLIDES / name
    fig.savefig(out, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("wrote", out)
    return out
