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

import os

import numpy as np
import torch

from . import physics as ph


from functools import lru_cache


@lru_cache(maxsize=256)
def _sigma_out(z, q_cut, energy_ev):
    return ph.cross_section_beyond(z, q_cut, energy_ev)


def default_device() -> str:
    """$ICEFWD_DEVICE if set (e.g. cuda:1), else CUDA, then the Apple GPU (MPS), then the CPU."""
    env = os.environ.get("ICEFWD_DEVICE")
    if env:
        return env
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def sync(device) -> None:
    if str(device).startswith("mps"):
        torch.mps.synchronize()
    elif str(device).startswith("cuda"):
        torch.cuda.synchronize(device)


def empty_cache(device) -> None:
    """Return cached GPU memory to the driver."""
    if str(device).startswith("mps"):
        torch.mps.empty_cache()
    elif str(device).startswith("cuda"):
        torch.cuda.empty_cache()


def reset_peak_memory(device) -> None:
    """Start a new peak for device_memory on CUDA (MPS reports what the driver holds now)."""
    if str(device).startswith("cuda"):
        torch.cuda.reset_peak_memory_stats(device)


def device_memory(device) -> float:
    """Memory the GPU driver holds for this process, in bytes (0 on the CPU)."""
    if str(device).startswith("mps"):
        return float(torch.mps.driver_allocated_memory())
    if str(device).startswith("cuda"):
        return float(torch.cuda.max_memory_allocated(device))
    return 0.0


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


# united-atom hydrogens -------------------------------------------------------------------------
WATER_UA = 108          # a whole water molecule deposited at its oxygen
BONDED_H = 200          # 200 + Z: the hydrogens bonded to an atom of element Z, weight = their number;
                        # 200 alone: all bonded hydrogens in one channel, at the mean bond length R_XH_MEAN
R_XH = {6: 1.09, 7: 1.01, 8: 0.96, 15: 1.42, 16: 1.34}
R_XH_MEAN = 1.06
R_OH_WATER = 0.9572

# water atoms and the bonding correction ---------------------------------------------------------
WATER_O = 110           # the oxygen of an explicit water molecule
WATER_H = 111           # a hydrogen of an explicit water molecule
WATER_CODES = {WATER_O: 8, WATER_H: 1}
# Bonding moves valence electrons over about 1 A, which changes the scattering factor at low q
# only; the cores and high q stay isolated-atom. Per species code, (delta, q_b) in
#     f(q) = f_isolated(q) * (1 - delta * exp(-(q / q_b)^2)),   q = 1/d in 1/A.
# Water: the measured mean inner potential of liquid water is 4.48 +- 0.19 V against 4.865 V for
# isolated atoms (Yesibolati et al., PRL 124, 065502 (2020)), so delta = 1 - 4.48/4.865 = 0.079,
# which gives 4.22 V for vitreous ice at 0.94 g/cm3. q_b = 0.42/A comes from a bonded-hydrogen
# model (Slater 1s contraction): the correction is half at d = 3 A and 3% at d = 1 A. The q = 0
# value is measured; the shape above 1/3 per A is a model (talk/mip/literature.md).
# Other species (proteins) stay isolated-atom until a value is set here.
# Organic atoms (H, C, N, O, P, S of proteins, RNA and lipids, their united-atom hydrogens and the
# coarse-grained beads): no measured protein MIP; organic and covalent solids fall 8 to 14% below
# isolated atoms (talk/mip/literature.md), so "all" uses the water factor for them too (0.92 +- 0.04).
# Ions and metals (Na, Mg, Cl, K, Ca, Mn, Fe, Zn) stay isolated-atom in every mode.
WATER_BONDING = (0.079, 0.42)
ORGANIC = (1, 6, 7, 8, 15, 16)
BEAD_MIN = 300
BONDING_PRESETS: dict[str, dict] = {
    "none": {},
    "water": {WATER_O: WATER_BONDING, WATER_H: WATER_BONDING, WATER_UA: WATER_BONDING},
}
BONDING_PRESETS["all"] = {**BONDING_PRESETS["water"], **{z: WATER_BONDING for z in ORGANIC},
                          BONDED_H: WATER_BONDING, "beads": WATER_BONDING}
# Default: $ICEFWD_BONDING (none, water, all). Unset means "none", isolated atoms, so that other code
# importing icefwd (code-against-code tests against abTEM, other studies) is unchanged; the benchmark
# runs set ICEFWD_BONDING=all, and run_ladder records the mode in each summary.json.
BONDING_MODE = os.environ.get("ICEFWD_BONDING", "none")
BONDING: dict = BONDING_PRESETS[BONDING_MODE]


def _bonding_key(code: int):
    if code >= BEAD_MIN:
        return "beads"
    if code >= BONDED_H:
        return BONDED_H
    return code


def bonding_factor(code: int, q, bonding: dict | None = None):
    """Low-q bonding factor of one species code (1 where none is set)."""
    b = (BONDING if bonding is None else bonding).get(_bonding_key(int(code)))
    if not b or b[0] == 0:
        return 1.0
    delta, q_b = b
    return 1.0 - delta * np.exp(-(np.asarray(q, dtype=float) / q_b) ** 2)


def water_codes(Z: np.ndarray) -> np.ndarray:
    """Element numbers of a water-only stream (8, 1) -> the water species codes."""
    return np.where(Z == 8, WATER_O, WATER_H).astype(np.uint8)


# coarse-grained beads ---------------------------------------------------------------------------
# code (>= 300) -> {element: (r, w)}: the atoms of one bead type as distances r from the bead centre
# with weights w (mean number of such atoms per bead). Filled by the scene that makes the beads.
PROFILES: dict[int, dict] = {}
MAX_CODE = 1024


def _profile_kernels(prof, q, q_cut, energy_ev, inelastic, absorb):
    """Orientation-averaged kernels of one bead type, sum_j v_j(q) sinc(2 pi q r_j), evaluated on a
    fine 1D |q| table and interpolated onto the grid."""
    q1 = np.linspace(0.0, float(q.max()) * 1.001 + 1e-6, 6000)
    v1 = np.zeros_like(q1)
    a1 = np.zeros_like(q1)
    n_in = 0.0
    for e, (r, w) in prof.items():
        r = np.asarray(r, np.float64)
        w = np.asarray(w, np.float64)
        s = np.sinc(2.0 * q1[:, None] * r[None, :]) @ w
        v1 += ph.projected_potential_ft(e, q1) * s
        if absorb:
            a1 += ph.absorptive_form_factor(e, q_cut, energy_ev, q1) * s
        if inelastic is not None:
            n_in += inelastic.cross_section(e) * w.sum()
    return np.interp(q, q1, v1), (np.interp(q, q1, a1) if absorb else None), n_in


def united_atom_parts(code: int):
    """(element, count, distance from the deposit position) making up one (pseudo-)species."""
    if code < 100:
        return [(code, 1.0, 0.0)]
    if code in WATER_CODES:
        return [(WATER_CODES[code], 1.0, 0.0)]
    if code == WATER_UA:
        return [(8, 1.0, 0.0), (1, 2.0, R_OH_WATER)]
    if code == BONDED_H:
        return [(1, 1.0, R_XH_MEAN)]
    if code > BONDED_H:
        return [(1, 1.0, R_XH.get(code - BONDED_H, 1.0))]
    raise ValueError(f"unknown species code {code}")


def _sinc_r(q, r):
    """Orientation average of exp(2 pi i q.r) for a fixed bond length r."""
    return np.sinc(2.0 * q * r) if r > 0 else 1.0


class SliceBuilder:
    """Builds slice spectra (half-plane rfft layout) from atoms, one slice at a time."""

    def __init__(self, grid: Grid, energy_ev: float = 300e3, species=(1, 6, 7, 8, 15, 16),
                 bandlimit_absorption: bool = True, inelastic: InelasticModel | None = None,
                 bonding: dict | None = None):
        """bonding: per-code (delta, q_b) low-q bonding factors (default BONDING, water only); it
        changes the elastic potential only, not the absorptive or inelastic terms."""
        self.grid = grid
        self.bonding = BONDING if bonding is None else bonding
        self.energy = energy_ev
        self.sigma = ph.interaction_parameter(energy_ev)
        self.species = tuple(sorted(int(z) for z in species))
        self.bandlimit_absorption = bandlimit_absorption
        self.inelastic = inelastic
        self.channel_of = np.full(MAX_CODE, -1, dtype=np.int64)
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
            if z in PROFILES:
                v, a, n_in = _profile_kernels(PROFILES[z], q, q_cut, energy_ev, inelastic, bandlimit_absorption)
                kv.append(v * bonding_factor(z, q, self.bonding) * norm)
                if bandlimit_absorption:
                    ka.append(a * norm)
                if inelastic is not None:
                    s = inelastic.delocalisation_A
                    ki.append(n_in * np.exp(-2.0 * math.pi ** 2 * s * s * q * q) * norm)
                continue
            # united-atom pseudo-species: list of (element, count, bond length) summed with an
            # orientation-averaged factor sinc(2 pi q r) for the atoms off the deposit position
            parts = united_atom_parts(z)
            v = sum(c * ph.projected_potential_ft(e, q) * _sinc_r(q, r) for e, c, r in parts)
            kv.append(v * bonding_factor(z, q, self.bonding) * norm)
            if bandlimit_absorption:
                ka.append(sum(c * ph.absorptive_form_factor(e, q_cut, energy_ev, q) * _sinc_r(q, r)
                              for e, c, r in parts) * norm)
                if z < 100 or z in WATER_CODES:
                    self.sigma_out[z] = _sigma_out(WATER_CODES.get(z, z), round(q_cut, 10), energy_ev)
            if inelastic is not None:
                s = inelastic.delocalisation_A
                ki.append(sum(c * inelastic.cross_section(e) for e, c, _ in parts)
                          * np.exp(-2.0 * math.pi ** 2 * s * s * q * q) * norm)
        self.kernel_v = grid.tensor(np.stack(kv))
        self.kernel_a = grid.tensor(np.stack(ka)) if ka else None
        self.kernel_i = grid.tensor(np.stack(ki)) if ki else None
        self.aa_full = grid.tensor(grid.antialias(grid.q_full))

    # ------------------------------------------------------------------ deposition
    def deposit(self, xy: np.ndarray, Z: np.ndarray, chunk: int = 4_000_000, weights=None):
        """Spread atoms onto per-species grids (cubic B-spline), with optional per-atom weights.
        Returns (grids, channels)."""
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
            vals = w[:, 0, :, None] * w[:, 1, None, :]
            if weights is not None:
                vals = vals * torch.as_tensor(np.asarray(weights[a:a + chunk], np.float32), device=g.device)[:, None, None]
            grids.index_add_(0, flat, vals.reshape(-1))
        return grids.view(present.size, n, n), torch.as_tensor(present, device=g.device)

    def spectra(self, xy: np.ndarray, Z: np.ndarray, weights=None) -> dict[str, torch.Tensor]:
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
        grids, present = self.deposit(xy, Z, weights=weights)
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
