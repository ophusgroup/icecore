"""Radial power spectra, Fourier ring correlation and noise power, in physical units.

Power spectral densities are per unit area (Angstrom^2) for images in contrast units
c = I / <I> - 1, so they do not depend on pixel size:
    PSD(q) = |FFT(c)|^2 * dx^2 / N   (N = number of pixels), ring-averaged.
White Poisson noise of a dose D (e/A^2) on an image of mean intensity <I> (incident = 1)
then has PSD = 1 / (D <I>) in the same units, times 1/DQE(q) for a real detector.
"""
from __future__ import annotations

import numpy as np


def ring_bins(n: int, dx: float, nbins: int | None = None, q_max: float | None = None):
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    dq = 1.0 / (n * dx)
    if q_max is None:
        q_max = 0.5 / dx
    if nbins is None:
        nbins = int(q_max / dq)
    edges = np.linspace(0, q_max, nbins + 1)
    idx = np.digitize(qq, edges) - 1
    idx[(qq == 0) | (idx >= nbins)] = -1
    centers = 0.5 * (edges[1:] + edges[:-1])
    return idx, centers, edges


def _ring_mean(x, idx, nb):
    m = idx >= 0
    s = np.bincount(idx[m], x[m], minlength=nb)
    c = np.bincount(idx[m], minlength=nb)
    return s / np.maximum(c, 1), c


def contrast(img: np.ndarray) -> np.ndarray:
    return img / img.mean() - 1.0


def radial_psd(img: np.ndarray, dx: float, idx, nb) -> np.ndarray:
    F = np.fft.fft2(img)
    p = np.abs(F) ** 2 * dx * dx / img.size
    return _ring_mean(p, idx, nb)[0]


def radial_cross(a: np.ndarray, b: np.ndarray, dx: float, idx, nb) -> np.ndarray:
    A, B = np.fft.fft2(a), np.fft.fft2(b)
    p = (A * np.conj(B)).real * dx * dx / a.size
    return _ring_mean(p, idx, nb)[0]


def frc(a: np.ndarray, b: np.ndarray, idx, nb) -> np.ndarray:
    A, B = np.fft.fft2(a), np.fft.fft2(b)
    num = _ring_mean((A * np.conj(B)).real, idx, nb)[0]
    da = _ring_mean(np.abs(A) ** 2, idx, nb)[0]
    db = _ring_mean(np.abs(B) ** 2, idx, nb)[0]
    return num / np.sqrt(np.maximum(da * db, 1e-300))


def shot_noise_psd(dose_e_per_A2: float, mean_intensity: float, dqe=1.0) -> float:
    """White Poisson noise PSD (A^2) of a contrast image."""
    return 1.0 / (dose_e_per_A2 * mean_intensity) / dqe


def band_mean(y: np.ndarray, centers: np.ndarray, lo: float, hi: float) -> float:
    m = (centers >= lo) & (centers < hi)
    return float(np.mean(y[m]))


def solvent_split(c1: np.ndarray, c2: np.ndarray, dx: float, idx, nb):
    """Two images with the same solutes and different water seeds.

    Correlated part (signal of the fixed solutes + mean water) and uncorrelated part
    (solvent noise): PSD_signal = cross-spectrum, PSD_solvent = PSD((c1 - c2)/sqrt 2).
    """
    sig = radial_cross(c1, c2, dx, idx, nb)
    noise = radial_psd((c1 - c2) / np.sqrt(2.0), dx, idx, nb)
    return sig, noise


# Resolution bands for the acceptance test (spatial frequency in 1/A). Each band spans a factor
# of 1.25 either side of its nominal resolution: near 20 A (typical cryoET) and near 4 A
# (subtomogram averaging).
BANDS = {"20A": (1 / 25.0, 1 / 16.0), "4A": (1 / 5.0, 1 / 3.2)}
BAND_LABEL = {"20A": "near 20 Å (16–25 Å)", "4A": "near 4 Å (3.2–5 Å)"}
REF_NOTE = "Error relative to our best model (multislice, atomic water), not to experiment"
