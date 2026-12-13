"""Streaming slice-potential engine for very large atomic scenes.

Atoms of one slice are spread onto the grid with a cubic B-spline (16 scatter-adds per
atom), one real FFT per species present, multiplied in Fourier space by the species'
projected-potential lookup v_Z(q) / W(q), with W the B-spline transfer function, and
summed. This is the Fourier-space form of a lookup-table potential: the cost per slice is
a handful of FFTs plus 16 adds per atom, independent of the atom's footprint.

Conventions follow abTEM's infinite projection: each atom is assigned wholly to the slice
that contains its centre; the slice potential is band-limited to the 2/3-Nyquist
anti-aliasing disc. Optional absorptive channels:

* "bandlimit": the elastic scattering beyond the anti-aliasing disc, which a band-limited
  multislice never generates, removed as a second-order absorptive term per atom
  (physics.absorptive_form_factor). Inside a real objective aperture these electrons are
  lost anyway, so this restores the correct attenuation.
* "inelastic": zero-loss attenuation for energy-filtered imaging, as a per-atom inelastic
  cross-section with a Gaussian delocalisation (InelasticModel).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import torch

from . import physics as ph


from functools import lru_cache


@lru_cache(maxsize=256)
def _sigma_out(z, q_cut, energy_ev):
    return ph.cross_section_beyond(z, q_cut, energy_ev)


def default_device() -> str:
    return "mps" if torch.backends.mps.is_available() else "cpu"


def sync(device) -> None:
    if str(device).startswith("mps"):
        torch.mps.synchronize()


@dataclass
class InelasticModel:
    """Zero-loss (energy-filtered) attenuation by inelastic scattering.

    mean_free_path_A: inelastic mean free path of vitreous ice (Angstrom). The per-atom
        cross-sections are scaled so pure ice at density_g_cm3 gives exactly this value.
    z_exponent: sigma_in(Z) proportional to Z**z_exponent (Lenz-model scaling, 0.5).
    delocalisation_A: rms width of the Gaussian absorption profile around each atom.
    source: where the default mean free path comes from.
    """
    mean_free_path_A: float = 3950.0
    z_exponent: float = 0.5
    delocalisation_A: float = 10.0
    density_g_cm3: float = 0.94
    source: str = ("Rice et al. 2018, 'Routine determination of ice thickness for cryo-EM grids', "
                   "bioRxiv 10.1101/302018 (J. Struct. Biol. 2018): 395 +/- 11 nm, Titan Krios "
                   "300 kV, BioQuantum filter, 100 um objective aperture, by tomography; agrees "
                   "with 400 nm of Yonekura et al. 2006 (300 kV Polara, 70 um aperture). "
                   "z_exponent and delocalisation_A are assumptions, not fitted.")

    def cross_section(self, Z: int) -> float:
        n_w = ph.water_number_density(self.density_g_cm3)
        k = 1.0 / (n_w * self.mean_free_path_A * (8.0 ** self.z_exponent + 2.0))
        return k * float(Z) ** self.z_exponent


@dataclass
class Grid:
    n: int
    extent: float
    device: str = field(default_factory=default_device)

    def __post_init__(self):
        self.dx = self.extent / self.n
        n, dx = self.n, self.dx
        self.qx = np.fft.fftfreq(n, d=dx)
        self.qy_half = np.fft.rfftfreq(n, d=dx)
        self.q_half = np.sqrt(self.qx[:, None] ** 2 + self.qy_half[None, :] ** 2)
        self.q_full = np.sqrt(self.qx[:, None] ** 2 + self.qx[None, :] ** 2)
        self.aa_cutoff = (2.0 / 3.0) / (2.0 * dx)     # abTEM: cutoff 2/3 of Nyquist
        self.aa_taper = 0.01 / dx

    def antialias(self, q: np.ndarray) -> np.ndarray:
        c, t = self.aa_cutoff, self.aa_taper
        a = 0.5 * (1.0 + np.cos(np.pi * (q - c + t) / t))
        a = np.where(q > c - t, a, 1.0)
        return np.where(q > c, 0.0, a)

    def bspline_transfer_half(self) -> np.ndarray:
        wx = np.sinc(self.qx * self.dx) ** 4
        wy = np.sinc(self.qy_half * self.dx) ** 4
        return wx[:, None] * wy[None, :]

    def tensor(self, a: np.ndarray, dtype=torch.float32) -> torch.Tensor:
        return torch.as_tensor(np.ascontiguousarray(a), dtype=dtype, device=self.device)


def _bspline_weights(frac: torch.Tensor) -> torch.Tensor:
    """Cubic B-spline weights for nodes floor(x) + (-1, 0, 1, 2); frac in [0, 1)."""
    u = frac
    u2 = u * u
    u3 = u2 * u
    w0 = (1.0 - u) ** 3 / 6.0
    w1 = (3.0 * u3 - 6.0 * u2 + 4.0) / 6.0
    w2 = (-3.0 * u3 + 3.0 * u2 + 3.0 * u + 1.0) / 6.0
    w3 = u3 / 6.0
    return torch.stack([w0, w1, w2, w3], dim=-1)


class SliceBuilder:
    """Builds slice spectra (half-plane rfft layout) from atoms, one slice at a time."""

    def __init__(self, grid: Grid, energy_ev: float = 300e3, species=(1, 6, 7, 8, 15, 16),
                 bandlimit_absorption: bool = True, inelastic: InelasticModel | None = None):
        self.grid = grid
        self.energy = energy_ev
        self.sigma = ph.interaction_parameter(energy_ev)
        self.species = tuple(sorted(int(z) for z in species))
        self.bandlimit_absorption = bandlimit_absorption
        self.inelastic = inelastic
        self.channel_of = np.full(256, -1, dtype=np.int64)
        for i, z in enumerate(self.species):
            self.channel_of[z] = i

        q = grid.q_half
        aa = grid.antialias(q)
        W = grid.bspline_transfer_half()
        norm = aa / (W * grid.dx * grid.dx)
        kv, ka, ki = [], [], []
        q_cut = grid.aa_cutoff - 0.5 * grid.aa_taper
        self.sigma_out = {}
        for z in self.species:
            kv.append(ph.projected_potential_ft(z, q) * norm)
            if bandlimit_absorption:
                ka.append(ph.absorptive_form_factor(z, q_cut, energy_ev, q) * norm)
                self.sigma_out[z] = _sigma_out(z, round(q_cut, 10), energy_ev)
            if inelastic is not None:
                s = inelastic.delocalisation_A
                ki.append(inelastic.cross_section(z) * np.exp(-2.0 * math.pi ** 2 * s * s * q * q) * norm)
        self.kernel_v = grid.tensor(np.stack(kv))
        self.kernel_a = grid.tensor(np.stack(ka)) if ka else None
        self.kernel_i = grid.tensor(np.stack(ki)) if ki else None
        self.aa_full = grid.tensor(grid.antialias(grid.q_full))

    # ------------------------------------------------------------------ deposition
    def deposit(self, xy: np.ndarray, Z: np.ndarray, chunk: int = 4_000_000):
        """Spread atoms onto per-species grids (cubic B-spline). Returns (grids, channels)."""
        g = self.grid
        n = g.n
        Z = np.asarray(Z)
        ch = self.channel_of[Z.astype(np.int64)]
        if (ch < 0).any():
            missing = sorted(set(Z[ch < 0].tolist()))
            raise ValueError(f"atomic numbers {missing} not in builder species {self.species}")
        present = np.unique(ch)
        remap = np.full(len(self.species), -1, dtype=np.int64)
        remap[present] = np.arange(present.size)
        grids = torch.zeros(present.size * n * n, dtype=torch.float32, device=g.device)
        offs = torch.arange(-1, 3, device=g.device)
        inv_dx = np.float32(1.0 / g.dx)
        for a in range(0, len(Z), chunk):
            c = torch.as_tensor(remap[ch[a:a + chunk]], device=g.device)
            u = torch.as_tensor(np.asarray(xy[a:a + chunk], dtype=np.float32) * inv_dx, device=g.device)
            i0 = torch.floor(u)
            w = _bspline_weights(u - i0)                         # (N, 2, 4)
            i0 = i0.to(torch.int64)
            ix = torch.remainder(i0[:, 0:1] + offs, n)           # (N, 4)
            iy = torch.remainder(i0[:, 1:2] + offs, n)
            flat = (c[:, None, None] * (n * n) + ix[:, :, None] * n + iy[:, None, :]).reshape(-1)
            vals = (w[:, 0, :, None] * w[:, 1, None, :]).reshape(-1)
            grids.index_add_(0, flat, vals)
        return grids.view(present.size, n, n), torch.as_tensor(present, device=g.device)

    def spectra(self, xy: np.ndarray, Z: np.ndarray) -> dict[str, torch.Tensor]:
        """Half-plane spectra of one slice (or a whole projection): 'V' (V*A^2 per area),
        and 'A' / 'Ain' absorption if enabled."""
        g = self.grid
        out = {}
        if len(Z) == 0:
            zero = torch.zeros((g.n, g.n // 2 + 1), dtype=torch.complex64, device=g.device)
            out["V"] = zero
            if self.kernel_a is not None:
                out["A"] = zero.clone()
            if self.kernel_i is not None:
                out["Ain"] = zero.clone()
            return out
        grids, present = self.deposit(xy, Z)
        F = torch.fft.rfft2(grids)                            # (S, n, n/2+1)
        out["V"] = (F * self.kernel_v[present]).sum(0)
        if self.kernel_a is not None:
            out["A"] = (F * self.kernel_a[present]).sum(0)
        if self.kernel_i is not None:
            out["Ain"] = (F * self.kernel_i[present]).sum(0)
        return out

    def real(self, spec: torch.Tensor) -> torch.Tensor:
        return torch.fft.irfft2(spec, s=(self.grid.n, self.grid.n))

    def transmission(self, spec: dict[str, torch.Tensor], inelastic: bool = False,
                     absorption: bool = True) -> torch.Tensor:
        """Band-limited transmission function exp(i sigma V - A/2) of one slice (or a projection)."""
        phase = self.real(spec["V"]) * self.sigma
        absorb = None
        if absorption and "A" in spec:
            absorb = self.real(spec["A"])
        if inelastic and "Ain" in spec:
            ai = self.real(spec["Ain"])
            absorb = ai if absorb is None else absorb + ai
        if absorb is None:
            t = torch.polar(torch.ones_like(phase), phase)
        else:
            t = torch.polar(torch.exp(-0.5 * absorb), phase)
        return torch.fft.ifft2(torch.fft.fft2(t) * self.aa_full)
