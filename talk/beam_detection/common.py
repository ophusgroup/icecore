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
DEFOCUS = 3.0e4                  # A, underfocus at the lamella mid-plane (forward default; lamella studies use
                                 # 2.5-5 um, Hoffmann et al., Nat Commun 13:7435, 2022)
CS = 2.7e7                       # A, Krios C-TWIN objective (Glaeser et al., Ultramicroscopy 222:113213, 2021, Table 1)
CC = 2.7e7                       # A, same sources (also Nakane et al., Nature 587:152, 2020)
APERTURE_MRAD = 10.0             # objective aperture semi-angle (forward default)
DE_FWHM = 0.7                    # eV, X-FEG, measured 0.71 eV FWHM (Nakane et al. 2020); cold FEG 0.28 eV
DE_FWHM_CFEG = 0.3
HT_STAB = 0.02e-6                # high-tension and objective current stability assumed by Nakane et al. 2020
LENS_STAB = 0.1e-6
ALPHA_MRAD = 0.002               # illumination semi-angle: 1-2 urad estimated for low-dose Krios illumination
                                 # (Glaeser et al. 2021); taken here as the 1/e semi-angle (ESTIMATE)
ALPHA_SIMULATORS = (0.03, 0.05, 0.1)   # mrad used by InSilicoTEM (code) and Parakeet (Parkhurst et al. 2021)
ASTIG_A = 500.0                  # A, defocus difference df1 - df2; tilt series show 20-220 nm (Mastronarde, JSB
                                 # 216:108057, 2024), under 7 nm after careful stigmation (Glaeser et al. 2021)
BEAM_TILT_MRAD = 0.2             # residual beam tilt after coma-free alignment, up to about 0.25 mrad (Zivanov et
                                 # al., eLife 7:e42166, 2018); 0.10 mrad in PACE-tomo (Eisenstein et al., Nat Methods 20:131, 2023)
FIELD_A = 1.0e4                  # A, field across the tilt axis: 0.5 to 1.25 um in Hoffmann et al. 2022 (ESTIMATE)
TILT_MAX_DEG = 60.0              # tilt range +-60 deg (Hagen et al., JSB 197:191, 2017)
TILT_STEP_DEG = 3.0              # 3 deg steps (dose-symmetric scheme)
DOSE_PER_TILT = 3.0              # e/A^2, the noise session's dose per tilt (41 tilts, 123 e/A^2)
# N_max near 4 A of multislice without the zero-loss term against the reference (row c, cell1000s_rowc seed 1),
# from talk/synthesis/grid_numbers.json cells/c4/nmax4_total. Used as the reference level for 4 A, not as a particle count.
NMAX_MULTISLICE = {"1000": 124336.0, "2000": 30394.0, "4000": 11129.0}
PIXEL_DET_A = 1.0                # A, detector pixel at the specimen (ESTIMATE): the 3 A band reaches 2.4 A, which needs pixels of 1.2 A or less
MAG_ANISO = 0.005                # anisotropic magnification: vendor spec below 0.5% (Krios G4 datasheet);
                                 # measured 0.5-2.7% (Grant and Grigorieff 2015; Zivanov 2020; Dickerson et al., Ultramicroscopy 256:113883, 2024)
PARTICLE_A = 300.0               # A, particle box after per-particle alignment (ribosome size; ESTIMATE)
INEL_MFP_A = 3950.0              # A, L_in of ice at 300 kV with a 15 eV slit (Rice et al., JSB 204:38, 2018; 435 nm with 20 eV), as in the forward runs
COINCIDENCE_LOSS = 0.09          # Falcon 4i loses about 17% at 8 e/px/s (Thermo application note v1.6, 2022);
                                 # 9% at 4 e/px/s assuming loss = 1 - exp(-rate tau) (ESTIMATE)
SLIT_EV = 15.0
SLIT_INELASTIC_FRACTION = 0.03   # a 15 eV slit passes about 3% of the plasmon losses of ice (Himes and Grigorieff,
                                 # IUCrJ 8:943, 2021, from the spectrum of Du and Jacobsen 2018)
# Falcon 4i at 300 kV (datasheet DS0371, 2022): DQE 0.92, 0.72, 0.50 at 0, 1/2 and 1 x Nyquist. No MTF values are
# published as numbers; we estimate MTF = sqrt(DQE / DQE(0)), which holds for a white noise power spectrum (ESTIMATE).
DET_F = [0.0, 0.5, 1.0]
DET_DQE = [0.92, 0.72, 0.50]
DET_MTF = [float(math.sqrt(d / DET_DQE[0])) for d in DET_DQE]
DETECTORS = {
    "Falcon 4i": {"f": DET_F, "dqe": DET_DQE, "mtf": DET_MTF},
    "K3": {"f_dqe": [0.5], "dqe": [0.71]},
}

BANDS = {"20A": (1 / 25.0, 1 / 16.0), "7A": (1 / 8.75, 1 / 5.6), "3A": (1 / 3.75, 1 / 2.4)}
# deck convention (talk/deck/CONVENTIONS.md): 20 A structures, 7 A helices and beta sheets, 3 A residues, 1.25x either side
BAND_NAMES = {"20A": "20 Å", "7A": "7 Å", "3A": "3 Å"}
PASS_LINE = 0.1                  # proposed pass line: error power below 10% of the shot noise power of one tilt


def relativistic_factor(e_ev: float = E0) -> float:
    """dU*/U* per dU/U, with U* = U (1 + eU / 2 m c^2) the relativistically corrected voltage."""
    return (1 + e_ev / M0C2_EV) / (1 + e_ev / (2 * M0C2_EV))


def focal_spread(de_fwhm: float = DE_FWHM, cc: float = CC, e_ev: float = E0, ht=HT_STAB, lens=LENS_STAB) -> float:
    """rms focal spread (A): Cc sqrt[(k sigma_E / E)^2 + (dV/V)^2 + (2 dI/I)^2], k the relativistic factor."""
    sigma_e = de_fwhm / (2 * math.sqrt(2 * math.log(2)))
    return cc * math.sqrt((sigma_e / e_ev * relativistic_factor(e_ev)) ** 2 + ht ** 2 + (2 * lens) ** 2)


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


# ------------------------------------------------------------------ shared error axes (aberration and incoherence plots)
RES_LIM = (50.0, 2.4)            # resolution axis, A (coarse on the left)
ERR_LIM = (1e-9, 30.0)           # error power / shot noise power of one tilt


def log_bins(q, y, n=70):
    """Mean of a radial spectrum y(q) in n log-spaced bins over the resolution axis; returns (q_centres, means)."""
    q = np.asarray(q)
    y = np.asarray(y)
    edges = np.geomspace(1 / RES_LIM[0], 1 / RES_LIM[1], n + 1)
    idx = np.digitize(q, edges) - 1
    ok = (idx >= 0) & (idx < n)
    s = np.bincount(idx[ok], y[ok], minlength=n)
    c = np.bincount(idx[ok], minlength=n)
    m = c > 0
    return np.sqrt(edges[1:] * edges[:-1])[m], s[m] / c[m]


def error_axes(ax):
    """Resolution (A, log, coarse left) against error power / shot noise power of one tilt (log), with the three
    deck bands shaded and named and the 10% pass line."""
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(*RES_LIM)
    ax.set_ylim(*ERR_LIM)
    ax.set_xticks([50, 20, 10, 7, 5, 3])
    ax.set_xticklabels(["50", "20", "10", "7", "5", "3"])
    ax.minorticks_off()
    ax.set_yticks([1e-8, 1e-6, 1e-4, 1e-2, 1])
    for b, (lo, hi) in BANDS.items():
        ax.axvspan(1 / lo, 1 / hi, color="#efefef", zorder=0, lw=0)
        ax.text(math.sqrt(1 / lo / hi), ERR_LIM[1] * 0.55, BAND_NAMES[b], ha="center", va="top", color=INK2,
                fontsize=14)
    ax.axhline(PASS_LINE, color=INK2, lw=1.6, ls="--", zorder=1)
    ax.set_xlabel("Resolution (Å)")
    ax.set_ylabel("Error power / shot noise\npower of one tilt")


def error_figure():
    """Figure with the shared error axes at a fixed position (identical in both backup plots) and room on the
    right for the legend."""
    import matplotlib.pyplot as plt
    W, H = 8.8, 4.6
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([1.35 / W, 0.85 / H, 4.4 / W, 3.55 / H])
    error_axes(ax)
    ax.text(48, PASS_LINE * 1.3, "10%", ha="left", va="bottom", color=INK2, fontsize=14)
    return fig, ax


def error_legend(ax):
    leg = ax.legend(loc="upper left", bbox_to_anchor=(1.03, 1.0), fontsize=14, handlelength=1.5,
                    title="200 nm lamella\n3 µm underfocus", title_fontsize=14, alignment="left", borderaxespad=0.0)
    leg.get_title().set_color(INK2)


def save_fixed(fig, name):
    """Save without cropping, so figures that share axes keep the same layout."""
    import matplotlib.pyplot as plt
    SLIDES.mkdir(parents=True, exist_ok=True)
    out = SLIDES / name
    fig.savefig(out)
    plt.close(fig)
    print("wrote", out)


def band_smooth(q, y, n=60):
    """Mean of a radial spectrum over [q0 / 1.25, 1.25 q0] for q0 on a log grid over the resolution axis. This is
    the band definition, so the curve at 20, 7 and 3 A equals the band values of the ranked chart."""
    q = np.asarray(q)
    y = np.asarray(y)
    qc = np.geomspace(1 / RES_LIM[0], 1 / RES_LIM[1], n)
    out = np.array([np.mean(y[(q >= c / 1.25) & (q < c * 1.25)]) for c in qc])
    return qc, out
