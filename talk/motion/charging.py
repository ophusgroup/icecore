"""Charging of the lamella as a slowly varying phase on the electron wave.

The projected electrostatic potential Phi(x, y) = int V dz of a charge distribution obeys the 2D Poisson
equation  laplacian Phi = -s / eps0,  where s(x, y) is the charge per area projected along the beam
(the z terms integrate to zero for a field that vanishes far above and below the lamella). The
phase is phi = sigma Phi.

* Inside a uniformly charged disk (the illuminated area) the phase is a paraboloid,
  phi(r) = phi0 - sigma s r^2 / (4 eps0), a thin lens of focal length f = 4 pi eps0 / (lambda sigma s).
  A lens in the object plane does not change an in-focus image. At defocus D it acts through the
  local deflection alpha(r) = (lambda / 2 pi) |grad phi|: the image is displaced by D alpha(r), which
  is a magnification change D / f about the centre of the charge.
* Off-centre, the linear part of phi is a beam tilt: an image shift D alpha plus axial coma through Cs.
* Discrete charges (Russo and Henderson 2018, "Microscopic charge fluctuations") add a random phase
  with PSD n (sigma e / (4 pi^2 eps0 q^2))^2 for n charges per A^2 at random positions.

The dielectric response of the ice and image charges in nearby conductors are not included; both
reduce the phase. Units: Angstrom, volts, e/A^2 for charge per area unless stated.
"""
from __future__ import annotations

import math

import numpy as np

E_CHARGE = 1.602176634e-19
EPS0 = 8.8541878128e-12          # F/m


def wavelength(energy_ev=300e3):
    m, c, h = 9.1093837015e-31, 299792458.0, 6.62607015e-34
    E = energy_ev * E_CHARGE
    return h / math.sqrt(2 * m * E * (1 + E / (2 * m * c * c))) * 1e10


def sigma(energy_ev=300e3):
    """Interaction parameter in rad / (V A)."""
    m, c = 9.1093837015e-31, 299792458.0
    lam = wavelength(energy_ev) * 1e-10
    E = energy_ev * E_CHARGE
    gamma = 1 + E / (m * c * c)
    h = 6.62607015e-34
    return 2 * math.pi * m * gamma * E_CHARGE * lam / h ** 2 * 1e-10


def s_over_eps0(charge_e_per_A2):
    """s / eps0 in V / A for a projected charge density in elementary charges per A^2."""
    s_SI = charge_e_per_A2 * E_CHARGE / 1e-20          # C / m^2
    return s_SI / EPS0 * 1e-10                          # V/m -> V/A


def disk_curvature(charge_e_per_A2, energy_ev=300e3):
    """c in phi(r) = phi0 - c r^2 (rad / A^2) inside a uniformly charged disk."""
    return sigma(energy_ev) * s_over_eps0(charge_e_per_A2) / 4.0


def lens_focal_length_A(charge_e_per_A2, energy_ev=300e3):
    c = disk_curvature(charge_e_per_A2, energy_ev)
    return math.pi / (wavelength(energy_ev) * c)


def deflection_rad(charge_e_per_A2, r_A, energy_ev=300e3):
    """Deflection at radius r from the centre of a uniformly charged disk (r inside the disk)."""
    c = disk_curvature(charge_e_per_A2, energy_ev)
    return wavelength(energy_ev) / (2 * math.pi) * 2 * c * r_A


def image_displacement_A(charge_e_per_A2, r_A, defocus_A, energy_ev=300e3):
    return defocus_A * deflection_rad(charge_e_per_A2, r_A, energy_ev)


def charge_for_displacement(disp_A, r_A, defocus_A, energy_ev=300e3):
    """Projected charge density (e/A^2) whose lens displaces the image by disp at radius r."""
    return disp_A / image_displacement_A(1.0, r_A, defocus_A, energy_ev)


def fluctuation_phase_psd(q, n_per_A2, energy_ev=300e3):
    """PSD (rad^2 A^2) of the phase of n point charges per A^2 at random positions."""
    q = np.asarray(q, np.float64)
    a = sigma(energy_ev) * s_over_eps0(1.0) / (4 * math.pi ** 2 * q ** 2)   # phase of one charge per unit area
    return n_per_A2 * a ** 2


def phase_map(n, extent, charge_e_per_A2, center=None, energy_ev=300e3):
    """Phase (rad) of a uniformly charged disk larger than the field, on an n x n grid of extent A."""
    x = (np.arange(n) + 0.5) * extent / n
    cx, cy = center if center is not None else (extent / 2, extent / 2)
    X, Y = np.meshgrid(x - cx, x - cy, indexing="ij")
    return -disk_curvature(charge_e_per_A2, energy_ev) * (X * X + Y * Y)


if __name__ == "__main__":
    lam, sg = wavelength(), sigma()
    print(f"300 kV: lambda = {lam:.5f} A, sigma = {sg:.6f} rad/(V A)")
    for rho in (1e-6, 1e-5, 1e-4, 1e-3):
        f = lens_focal_length_A(rho)
        d = image_displacement_A(rho, 500.0, 30000.0)
        print(f"charge {rho:.0e} e/A^2: s/eps0 = {s_over_eps0(rho):.3e} V/A, focal length {f / 1e7:.3g} mm, "
              f"shift at r = 500 A, 3 um defocus: {d:.3g} A")
