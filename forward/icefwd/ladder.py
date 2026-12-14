"""The forward-model ladder, run on nested lamellae in a single pass through the scene.

One pass streams the scene from the top of the thickest lamella to its bottom, builds
each slice once, and feeds it to every model that needs it:

* rung 1 (linear projection) and rung 2 (phase grating) need the projected potential of
  each lamella. Lamellae are nested about the mid-plane, so slices are accumulated into
  shells (lamella k minus lamella k-1) and summed at the end.
* rung 3 (single scattering, CTF per slab) needs, per lamella, the slice spectra weighted
  by cos and sin of the Fresnel phase pi lambda q^2 d from the slice to the mid-plane;
  also accumulated by shell, and optics-independent.
* rung 4 (multislice) and rung 5 (multislice with inelastic zero-loss absorption) need
  one wave per lamella, launched at the lamella's top face and stored at its bottom face.

One frame = one full forward run of one scene state, so per-frame displaced scenes
(beam-induced motion) can be run by calling run_lamellae once per frame.

All outputs are exit-plane or mid-plane quantities that do not depend on the optics;
images for any Optics are formed afterwards by `images()`.
"""
from __future__ import annotations

import math
import time
from dataclasses import dataclass, field

import numpy as np
import torch

from . import physics as ph
from .optics import Optics
from .potential import Grid, InelasticModel, SliceBuilder, device_memory, sync

Z_MID = 4000.0


@dataclass
class LadderConfig:
    n: int = 1024
    extent: float = 256.0
    thicknesses_A: tuple = (250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0)
    slice_A: float = 2.5
    energy_ev: float = 300e3
    z_mid: float = Z_MID
    bandlimit_absorption: bool = True
    inelastic: InelasticModel | None = field(default_factory=InelasticModel)
    species: tuple = (1, 6, 7, 8, 11, 12, 15, 16, 17, 19, 20, 25, 26, 30, 110, 111)   # 110, 111: water O, H
    slab_A: float = 50.0
    multislice: bool = True
    waves: tuple = ("ms", "ms_in")      # which multislice variants to propagate
    projections: bool = True            # accumulate rung 1-3 inputs
    device: str | None = None
    loss_bin_A: float | None = None     # track electrons removed by the absorptive terms, per depth bin
    bonding: dict | None = None         # low-q bonding factors per species code (None: potential.BONDING)


class RunTimer:
    def __init__(self, device):
        self.device = device
        self.t = {}

    def add(self, key, t0):
        sync(self.device)
        self.t[key] = self.t.get(key, 0.0) + time.perf_counter() - t0


def run_lamellae(scene, cfg: LadderConfig, progress: bool = True) -> dict:
    """Run all rungs for all thicknesses on one scene state. Returns a dict of tensors (CPU)."""
    grid = Grid(cfg.n, cfg.extent, **({"device": cfg.device} if cfg.device else {}))
    dev = grid.device
    species = tuple(cfg.species) + tuple(getattr(scene, "extra_species", ()))
    sb = SliceBuilder(grid, cfg.energy_ev, species, cfg.bandlimit_absorption, cfg.inelastic, bonding=cfg.bonding)
    timer = RunTimer(dev)
    lam = ph.wavelength(cfg.energy_ev)
    n, nh = cfg.n, cfg.n // 2 + 1
    th = sorted(cfg.thicknesses_A)
    K = len(th)
    dz = cfg.slice_A
    half = [t / 2.0 for t in th]
    for h in half:
        r = h / dz
        if abs(r - round(r)) > 1e-6:
            raise ValueError(f"half-thickness {h} is not a multiple of slice {dz}")
    z_top = cfg.z_mid - half[-1]
    n_slices = int(round(2 * half[-1] / dz))

    q_half = grid.tensor(grid.q_half)
    cplx = torch.complex64
    shell = lambda: torch.zeros((K, n, nh), dtype=cplx, device=dev)  # noqa: E731
    acc = {"V": shell(), "C": shell(), "S": shell()}
    if sb.kernel_a is not None:
        acc["A"] = shell()
    if sb.kernel_i is not None:
        acc["Ain"] = shell()

    # multislice waves: rung 4 (elastic) and rung 5 (with inelastic absorption)
    variants = [v for v in cfg.waves if v == "ms" or (v == "ms_in" and sb.kernel_i is not None)]
    psi = {v: [None] * K for v in variants}
    exit_waves = {v: [None] * K for v in variants}
    # depth-resolved intensity removed by the band-limit term ('A') and the inelastic term ('in')
    track = cfg.loss_bin_A is not None and cfg.multislice
    if track:
        n_bins = int(math.ceil(n_slices * dz / cfg.loss_bin_A - 1e-9))
        loss = {(v, kind): [None] * K for v in variants for kind in ("A", "in")}
    prop = grid.tensor(np.exp(-1j * math.pi * lam * grid.q_full ** 2 * dz) * grid.antialias(grid.q_full),
                       dtype=cplx)

    peak_mem = 0
    atoms_total = 0
    t_start = time.perf_counter()
    s_index = 0
    for pos, Z in scene.iter_slabs(z_top, z_top + n_slices * dz, cfg.slab_A):
        t0 = time.perf_counter()
        n_in_slab = int(round(cfg.slab_A / dz))
        if len(Z):
            sl = np.floor((pos[:, 2].astype(np.float64) - z_top) / dz).astype(np.int64)
            # the scene assigned these atoms to this slab: keep float32 edge round-off inside it
            sl = np.clip(sl, s_index, min(s_index + n_in_slab, n_slices) - 1)
            order = np.argsort(sl, kind="stable")
            pos, Z, sl = pos[order], Z[order], sl[order]
            s_lo = int(sl[0]) if len(sl) else s_index
            s_hi = int(sl[-1]) if len(sl) else s_index
            bounds = np.searchsorted(sl, np.arange(s_lo, s_hi + 2))
        else:
            s_lo, s_hi, bounds = s_index, s_index - 1, np.array([0])
        timer.add("scene_bin", t0)
        for s in range(s_index, s_index + n_in_slab):
            if s >= n_slices:
                break
            if s_lo <= s <= s_hi:
                a, b = bounds[s - s_lo], bounds[s - s_lo + 1]
            else:
                a = b = 0
            t0 = time.perf_counter()
            spec = sb.spectra(pos[a:b, :2], Z[a:b])
            atoms_total += b - a
            timer.add("potential", t0)
            if hasattr(scene, "continuum"):           # continuum solvent (row b of the grid)
                t0 = time.perf_counter()
                for key, val in scene.continuum(z_top + s * dz, z_top + (s + 1) * dz, sb).items():
                    if key in spec:
                        spec[key] = spec[key] + val
                timer.add("continuum", t0)

            z_c = z_top + (s + 0.5) * dz           # slice centre
            dist = abs(z_c - cfg.z_mid)
            k_shell = next(k for k in range(K) if dist < half[k])
            # ---- projection accumulators (rungs 1-3)
            t0 = time.perf_counter()
            if not cfg.projections:
                k_shell = None
            # forward distance from the plane where multislice applies this slice (its top
            # face, abTEM convention) to the mid-plane; rungs 3 and 4 then share geometry
            d_mid = cfg.z_mid - (z_top + s * dz)
            if k_shell is not None:
                ph_f = math.pi * lam * d_mid * q_half * q_half
                acc["V"][k_shell] += spec["V"]
                acc["C"][k_shell] += spec["V"] * torch.cos(ph_f)
                acc["S"][k_shell] += spec["V"] * torch.sin(ph_f)
                if "A" in acc:
                    acc["A"][k_shell] += spec["A"]
                if "Ain" in acc:
                    acc["Ain"][k_shell] += spec["Ain"]
            timer.add("rungs123_accumulate", t0)

            # ---- multislice (rungs 4, 5)
            if cfg.multislice:
                t0 = time.perf_counter()
                z_lo = z_top + s * dz
                active = [k for k in range(K) if cfg.z_mid - half[k] - 1e-6 <= z_lo < cfg.z_mid + half[k] - 1e-6]
                if active:
                    trans = {v: sb.transmission(spec, inelastic=(v == "ms_in")) for v in variants}
                    if track:
                        keep_a = torch.exp(-sb.real(spec["A"])) if "A" in spec else None
                        keep_i = torch.exp(-sb.real(spec["Ain"])) if "Ain" in spec else None
                        b = min(int((z_lo - z_top) / cfg.loss_bin_A), n_bins - 1)
                    timer.add("transmission", t0)
                    t0 = time.perf_counter()
                    for v in variants:
                        for k in active:
                            if psi[v][k] is None:
                                psi[v][k] = torch.ones((n, n), dtype=cplx, device=dev)
                            if track:
                                I = psi[v][k].real ** 2 + psi[v][k].imag ** 2
                                for kind, keep in (("A", keep_a), ("in", keep_i if v == "ms_in" else None)):
                                    if keep is None:
                                        continue
                                    if loss[(v, kind)][k] is None:
                                        loss[(v, kind)][k] = torch.zeros((n_bins, n, n), dtype=torch.float32, device=dev)
                                    loss[(v, kind)][k][b] += I * (1.0 - keep)
                                    if kind == "A" and keep_i is not None and v == "ms_in":
                                        I = I * keep          # the inelastic loss acts on what is left
                            psi[v][k] = torch.fft.ifft2(torch.fft.fft2(psi[v][k] * trans[v]) * prop)
                            if abs(z_lo + dz - (cfg.z_mid + half[k])) < 1e-6:
                                exit_waves[v][k] = psi[v][k].cpu()
                                psi[v][k] = None
                    timer.add("multislice", t0)
        s_index += n_in_slab
        peak_mem = max(peak_mem, device_memory(dev))
        if progress and (s_index % max(1, int(round(500 / cfg.slab_A))) == 0 or s_index >= n_slices):
            el = time.perf_counter() - t_start
            print(f"  z = {z_top + s_index * dz:7.0f} A  slices {min(s_index, n_slices)}/{n_slices}  "
                  f"atoms {atoms_total:,}  {el:6.1f} s", flush=True)

    t0 = time.perf_counter()
    lamella = {key: torch.cumsum(v, dim=0).cpu() for key, v in acc.items()}
    timer.add("rungs123_accumulate", t0)
    sync(dev)
    extra = {}
    if track:
        extra["loss"] = {f"{v}_{kind}": [None if L is None else L.cpu() for L in Ls] for (v, kind), Ls in loss.items()}
        extra["loss_bin_edges"] = (z_top + cfg.loss_bin_A * np.arange(n_bins + 1)).tolist()
        extra["q_cut"] = float(grid.aa_cutoff - 0.5 * grid.aa_taper)
    return dict(
        **extra,
        cfg=cfg, grid=dict(n=n, extent=cfg.extent, dx=grid.dx), thicknesses=th,
        sigma=sb.sigma, lamella=lamella, exit_waves=exit_waves,
        timings=timer.t, atoms=atoms_total, wall=time.perf_counter() - t_start,
        peak_device_bytes=peak_mem,
        sigma_out=sb.sigma_out,
        inelastic=None if cfg.inelastic is None else vars(cfg.inelastic),
    )


# ----------------------------------------------------------------------------- imaging
def _full_from_half(half_spec: torch.Tensor, n: int) -> torch.Tensor:
    return torch.fft.fft2(torch.fft.irfft2(half_spec, s=(n, n)))


def addback_kernels(res: dict, optics: Optics, g: Grid, n_q: int = 600):
    """Fraction and lateral spread of the electrons removed by the band-limit term that still pass
    the objective aperture, per depth bin.

    The band-limit term removes elastic scattering beyond q_cut. Electrons scattered to q between
    q_cut and the aperture reach the detector, displaced by r(q) = lambda q (Cs lambda^2 q^2 - df + d),
    with d the height of the bin above the mid-plane (the same geometry as the CTF of rung 3). The
    angular weight is the scattering power of a water molecule, |f_O|^2 + 2|f_H|^2. Returns
    (f_det, K) with K (bins, n, n/2+1) the normalised blur of each bin in the half-plane layout."""
    from scipy.special import j0

    lam = ph.wavelength(optics.energy_ev)
    q_cut = res["q_cut"]
    q_ap = optics.q_aperture
    edges = np.asarray(res["loss_bin_edges"])
    zc = 0.5 * (edges[1:] + edges[:-1])
    qs = np.linspace(q_cut, 8.0, 20000)
    w_all = (ph.scattering_factor(8, qs) ** 2 + 2 * ph.scattering_factor(1, qs) ** 2) * qs
    f_det = float(w_all[qs < q_ap].sum() / w_all.sum()) if q_ap > q_cut else 0.0
    K = torch.zeros((len(zc), g.n, g.n // 2 + 1), dtype=torch.float32, device=g.device)
    if f_det == 0.0:
        return 0.0, K
    q = np.linspace(q_cut, q_ap, n_q)
    w = (ph.scattering_factor(8, q) ** 2 + 2 * ph.scattering_factor(1, q) ** 2) * q
    w = w / w.sum()
    k1 = np.linspace(0, g.q_half.max() * 1.001, 4000)
    for b, z in enumerate(zc):
        d = res["cfg"].z_mid - z
        r = np.abs(lam * q * (optics.Cs_A * lam ** 2 * q ** 2 - optics.defocus_A + d))
        prof = (w[None, :] * j0(2 * np.pi * k1[:, None] * r[None, :])).sum(1)
        K[b] = g.tensor(np.interp(g.q_half, k1, prof).astype(np.float32))
    return f_det, K


def addback_survival(lost, f_det):
    """Fraction of the electrons removed in each depth bin that still leave the lamella inside the
    aperture. Below their bin they scatter out of the aperture at the rate the main beam does in
    the same run: per bin, (1 - f_det) times the fraction of the beam the bin removed."""
    lost = np.asarray(lost, np.float64)
    I_in = np.clip(1.0 - np.concatenate([[0.0], np.cumsum(lost)[:-1]]), 1e-6, None)
    out_rate = (1.0 - f_det) * lost / I_in                 # fraction leaving the aperture, per bin
    keep = np.clip(1.0 - out_rate, 0.0, 1.0)
    below = np.concatenate([np.cumprod(keep[::-1])[::-1][1:], [1.0]])
    return below * np.sqrt(keep)                           # half of its own bin


def images(res: dict, optics: Optics, device: str = "cpu", rungs=(1, 2, 3, 4, 5),
           absorption: bool = True, addback: bool = False) -> dict:
    """Form images (intensity, incident = 1) for every rung and thickness.

    addback=True adds the electrons removed by the band-limit term that pass the objective
    aperture back as a blurred, incoherent background (needs a run with loss_bin_A set)."""
    n = res["grid"]["n"]
    dx = res["grid"]["dx"]
    g = Grid(n, res["grid"]["extent"], device=device)
    lam = ph.wavelength(optics.energy_ev)
    sigma = res["sigma"]
    dq = 1.0 / res["grid"]["extent"]
    H = torch.as_tensor(optics.transfer(g.q_full, dq), dtype=torch.complex64, device=device)
    Hh = torch.as_tensor(optics.transfer(g.q_half, dq), dtype=torch.complex64, device=device)
    chi_h = torch.as_tensor(optics.chi(g.q_half), dtype=torch.float32, device=device)
    amp_h = Hh.abs()
    aa = torch.as_tensor(g.antialias(g.q_full), dtype=torch.float32, device=device)
    out = {}
    kern = None
    L = res["lamella"]
    for k, t in enumerate(res["thicknesses"]):
        V = L["V"][k].to(device)
        if 1 in rungs:
            # I(q) = delta + 2 sigma V(q) |H| sin(chi)
            spec = 2.0 * sigma * V * amp_h * torch.sin(chi_h)
            img = torch.fft.irfft2(spec, s=(n, n)) + 1.0
            out[(1, t)] = img
        if 2 in rungs:
            phase = torch.fft.irfft2(V, s=(n, n)) * sigma
            mod = torch.ones_like(phase)
            if absorption and "A" in L:
                mod = torch.exp(-0.5 * torch.fft.irfft2(L["A"][k].to(device), s=(n, n)))
            tq = torch.fft.fft2(torch.polar(mod, phase)) * aa
            out[(2, t)] = torch.fft.ifft2(tq * H).abs() ** 2
        if 3 in rungs:
            C = L["C"][k].to(device)
            S = L["S"][k].to(device)
            spec = 2.0 * sigma * amp_h * (torch.sin(chi_h) * C + torch.cos(chi_h) * S)
            out[(3, t)] = torch.fft.irfft2(spec, s=(n, n)) + 1.0
        for rung, v in ((4, "ms"), (5, "ms_in")):
            if rung in rungs and v in res["exit_waves"] and res["exit_waves"][v][k] is not None:
                psi = res["exit_waves"][v][k].to(device)
                back = torch.as_tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * (-t / 2.0)),
                                       dtype=torch.complex64, device=device)
                out[(rung, t)] = torch.fft.ifft2(torch.fft.fft2(psi) * back * H).abs() ** 2
                Ls = res.get("loss", {}).get(f"{v}_A")
                if addback and Ls is not None and Ls[k] is not None:
                    if kern is None:
                        kern = addback_kernels(res, optics, g)
                    f_det, Kb = kern
                    if f_det > 0:
                        Lk = Ls[k].to(device)
                        surv = addback_survival(Lk.mean(dim=(1, 2)).cpu().numpy(), f_det)
                        w = torch.as_tensor(surv, dtype=torch.float32, device=device)[:, None, None]
                        spec = (torch.fft.rfft2(Lk) * Kb * w).sum(0)
                        out[(rung, t)] = out[(rung, t)] + f_det * torch.fft.irfft2(spec, s=(n, n))
    return out
