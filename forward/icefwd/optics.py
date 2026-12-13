"""Imaging optics shared by every rung of the ladder.

Sign conventions (checked against the weak-phase limit in tests/test_golden.py):
* Free-space propagation forward by d: P(q, d) = exp(-i pi lambda q^2 d).
* defocus_A > 0 is underfocus. Wave transfer H(q) = A(q) E(q) exp(-i chi(q)) with
      chi(q) = pi lambda q^2 (Cs lambda^2 q^2 / 2 - defocus).
  A weak phase object then images as I(q) = delta(q) + 2 sigma V(q) sin(chi(q)), so at
  underfocus atoms (V > 0) are dark at low q, as in cryo-EM.
* The defocus is referenced to the lamella mid-plane: the exit wave is first propagated
  back by the distance from the mid-plane to the exit plane.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, asdict

import numpy as np

from . import physics as ph


@dataclass
class Optics:
    energy_ev: float = 300e3
    defocus_A: float = 30000.0          # 3 um underfocus at the lamella mid-plane
    Cs_A: float = 2.7e7                 # 2.7 mm
    aperture_mrad: float = 10.0         # objective aperture semi-angle
    aperture_soft_px: float = 1.0       # edge softening, in reciprocal pixels
    focal_spread_A: float = 0.0         # temporal coherence envelope (0 = off)
    illumination_mrad: float = 0.0      # spatial coherence envelope semi-angle (0 = off)

    @property
    def wavelength(self) -> float:
        return ph.wavelength(self.energy_ev)

    @property
    def q_aperture(self) -> float:
        return self.aperture_mrad * 1e-3 / self.wavelength

    def chi(self, q: np.ndarray) -> np.ndarray:
        lam = self.wavelength
        return math.pi * lam * q * q * (0.5 * self.Cs_A * lam * lam * q * q - self.defocus_A)

    def aperture(self, q: np.ndarray, dq: float) -> np.ndarray:
        w = max(self.aperture_soft_px * dq, 1e-12)
        return np.clip(0.5 - (q - self.q_aperture) / w, 0.0, 1.0)

    def envelope(self, q: np.ndarray) -> np.ndarray:
        lam = self.wavelength
        e = np.ones_like(q)
        if self.focal_spread_A > 0:
            e *= np.exp(-0.5 * (math.pi * lam * self.focal_spread_A) ** 2 * q ** 4)
        if self.illumination_mrad > 0:
            a = self.illumination_mrad * 1e-3
            dchi = 2 * math.pi * lam * q * (self.Cs_A * lam * lam * q * q - self.defocus_A)  # d chi / d q
            e *= np.exp(-(a / (2.0 * lam)) ** 2 * dchi ** 2)   # a = 1/e semi-angle (Frank)
        return e

    def transfer(self, q: np.ndarray, dq: float) -> np.ndarray:
        """Complex wave transfer function H(q)."""
        return self.aperture(q, dq) * self.envelope(q) * np.exp(-1j * self.chi(q))

    def as_dict(self) -> dict:
        return asdict(self)


def propagator(q: np.ndarray, d: float, energy_ev: float) -> np.ndarray:
    return np.exp(-1j * math.pi * ph.wavelength(energy_ev) * q * q * d)
