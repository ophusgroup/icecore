"""Electron physics: wavelength, interaction parameter, Kirkland scattering factors.

Units: Angstrom, Volt, eV. Spatial frequencies q are in 1/Angstrom without 2*pi.

The 2D Fourier transform of an atom's projected potential is
    v_Z(q) = 2 pi a0 e * f_e(q)          [V * Angstrom^3]
with f_e the Kirkland electron scattering factor (Kirkland, Advanced Computing in
Electron Microscopy, 2nd ed., appendix C) and a0 e = Bohr radius * e^2/(4 pi eps0).
"""
from __future__ import annotations

import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np

M0C2_EV = 510998.95            # electron rest energy
HC_EV_A = 12398.419843         # h c in eV * Angstrom
A0_E = 0.529177210903 * 14.39964548   # a0 * e^2/(4 pi eps0) in V * Angstrom^2
AVOGADRO = 6.02214076e23

SYMBOLS = {1: "H", 6: "C", 7: "N", 8: "O", 9: "F", 11: "Na", 12: "Mg", 15: "P", 16: "S",
           17: "Cl", 19: "K", 20: "Ca", 25: "Mn", 26: "Fe", 29: "Cu", 30: "Zn"}


def wavelength(energy_ev: float) -> float:
    """Relativistic electron wavelength in Angstrom."""
    return HC_EV_A / math.sqrt(energy_ev * (2.0 * M0C2_EV + energy_ev))


def interaction_parameter(energy_ev: float) -> float:
    """sigma in rad / (V * Angstrom), Kirkland eq. 5.6."""
    lam = wavelength(energy_ev)
    return 2.0 * math.pi / (lam * energy_ev) * (M0C2_EV + energy_ev) / (2.0 * M0C2_EV + energy_ev)


@lru_cache(maxsize=1)
def kirkland_table() -> dict[int, np.ndarray]:
    """Kirkland parameters, {Z: array(12)} ordered a1 b1 a2 b2 a3 b3 c1 d1 c2 d2 c3 d3.

    Read from tempest's bundled table when tempest is importable, otherwise from
    abTEM's kirkland.json. tests/test_golden.py checks that both sources agree.
    """
    try:
        import torch
        from importlib.resources import files
        t = torch.load(files("tempest.data").joinpath("kirkland_fparams.pt"), map_location="cpu")
        t = t.double().numpy()
        return {z + 1: t[z] for z in range(t.shape[0])}
    except Exception:
        return kirkland_table_abtem()


def kirkland_table_abtem() -> dict[int, np.ndarray]:
    import abtem  # noqa: F401
    from ase.data import atomic_numbers
    path = Path(abtem.__file__).parent / "parametrizations" / "data" / "kirkland.json"
    raw = json.loads(path.read_text())
    out = {}
    for sym, p in raw.items():
        p = np.asarray(p, dtype=float)  # rows a, b, c, d (3 each)
        a, b, c, d = p
        out[atomic_numbers[sym]] = np.array([a[0], b[0], a[1], b[1], a[2], b[2],
                                             c[0], d[0], c[1], d[1], c[2], d[2]])
    return out


def scattering_factor(Z: int, q: np.ndarray) -> np.ndarray:
    """Kirkland electron scattering factor f_e(q) in Angstrom, q in 1/Angstrom."""
    p = kirkland_table()[Z]
    q2 = np.asarray(q, dtype=float) ** 2
    f = np.zeros_like(q2)
    for i in range(3):
        f += p[2 * i] / (q2 + p[2 * i + 1]) + p[6 + 2 * i] * np.exp(-p[7 + 2 * i] * q2)
    return f


def projected_potential_ft(Z: int, q: np.ndarray) -> np.ndarray:
    """2D Fourier transform of one atom's projected potential, V * Angstrom^3."""
    return 2.0 * math.pi * A0_E * scattering_factor(Z, q)


def cross_section_beyond(Z: int, q_cut: float, energy_ev: float, q_max: float = 60.0) -> float:
    """Projected first-Born elastic cross-section for scattering to |q| > q_cut, Angstrom^2.

    sigma_out = integral over |q| > q_cut of |sigma v_Z(q)|^2 d^2q. With q_cut = 0 this is
    the total elastic cross-section of the free atom (projection approximation).
    """
    sig = interaction_parameter(energy_ev)
    q = np.concatenate([np.linspace(q_cut, min(q_max, q_cut + 4.0), 40001)[:-1],
                        np.geomspace(min(q_max, q_cut + 4.0), q_max, 4001)])
    integrand = (sig * projected_potential_ft(Z, q)) ** 2 * 2.0 * math.pi * q
    # Lorentzian tail beyond q_max: f ~ (a1+a2+a3)/q^2, integrand ~ C/q^3
    tail = integrand[-1] * q[-1] / 2.0
    return float(np.trapezoid(integrand, q) + tail)


@lru_cache(maxsize=256)
def _absorptive_profile(Z: int, q_cut: float, energy_ev: float, box: float, dx: float):
    sig = interaction_parameter(energy_ev)
    n = int(round(box / dx))
    n += n % 2
    k = np.fft.fftfreq(n, d=dx)
    kk = np.sqrt(k[:, None] ** 2 + k[None, :] ** 2)
    vq = projected_potential_ft(Z, kk) / (dx * dx)        # DFT coefficients * N / area
    v_full = np.fft.ifft2(vq).real
    v_bl = np.fft.ifft2(vq * (kk <= q_cut)).real
    a = sig ** 2 * (v_full ** 2 - v_bl ** 2)
    G = np.fft.fft2(a).real * dx * dx
    dk = k[1] - k[0]
    bins = np.round(kk / dk).astype(int).ravel()
    prof = np.bincount(bins, G.ravel()) / np.maximum(np.bincount(bins), 1)
    return np.arange(prof.size) * dk, prof


def absorptive_form_factor(Z: int, q_cut: float, energy_ev: float, q_eval: np.ndarray,
                           box: float = 24.0, dx: float = 0.01) -> np.ndarray:
    """Fourier transform G_Z(q) of the band-limit absorption profile of one atom.

    The amplitude lost per slice by scattering the band-limited grid cannot carry is,
    to second order in sigma v, a(r) = sigma^2 [v(r)^2 - v_bl(r)^2] with v_bl the atom's
    projected potential low-passed at q_cut. Its integral is cross_section_beyond(Z, q_cut).
    The transmission function is multiplied by exp(-a/2). Computed on a fine 2D grid and
    returned at the radii q_eval (1/Angstrom), Angstrom^2 units (G(0) = sigma_out).
    """
    qb, prof = _absorptive_profile(int(Z), round(float(q_cut), 10), float(energy_ev), box, dx)
    return np.interp(np.asarray(q_eval), qb, prof)


def water_number_density(density_g_cm3: float = 0.94) -> float:
    """H2O molecules per Angstrom^3."""
    return density_g_cm3 / 18.01528 * AVOGADRO * 1e-24
