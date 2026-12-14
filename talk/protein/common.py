"""Shared pieces for the protein slides: one reference target from the cell scene in a small box.

The target is taken from the frozen scene snapshot the benchmark uses, with the orientation it has
in the scene, and placed alone in a periodic box (vacuum). Everything here runs on any torch device
(--device cpu, cuda, mps) and reads data paths from arguments or $ICECORE_DATA.
"""
from __future__ import annotations

import math
import os
import sys
import time
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "forward"))

DATA = Path(os.environ.get("ICECORE_DATA", "~/data/icecore")).expanduser()
SNAPSHOT = DATA / "forward" / "scene_snapshots" / "cell1000_0c86c335"
OUT = DATA / "talk" / "protein"
_TALK = Path("~/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET").expanduser()
# figures go to the talk folder on Colin's Mac, else under $ICECORE_DATA (e.g. on a Linux workstation)
FIGS = Path(os.environ.get("PROTEIN_FIGS", _TALK / "protein" if _TALK.exists() else OUT / "figs")).expanduser()
DEVICE = os.environ.get("ICEFWD_DEVICE", "cpu")     # set by mallard's run.sh to cuda:0

DOSE = 3.0           # e/A^2 per tilt, as the forward README and the noise slide
N_AVG = 1e4          # old fixed particle count (v03); not used on the v04 slides
PASS = 0.1           # proposed pass line: error power below 10% of the shot noise power of one tilt (deck CONVENTIONS.md);
                     # for an average of N particles a systematic error must stay below PASS / N
# resolution bands of the deck (CONVENTIONS.md): 1.25x either side of 20 A (structures), 7 A (helices and
# beta sheets) and 3 A (residues)
BANDS = {"20A": (1 / 25.0, 1 / 16.0), "7A": (1 / 8.75, 1 / 5.6), "3A": (1 / 3.75, 1 / 2.4)}
BAND_LABEL = {"20A": "20 Å\nshape", "7A": "7 Å\nhelices,\nsheets", "3A": "3 Å\nside chains"}   # as deck slide 3


def map_transfer(q, d):
    """Amplitude transfer of a map at resolution d: Gaussian blur that halves the amplitude at q = 1/d."""
    return 2.0 ** (-(q * d) ** 2)


def map_sigma(d):
    """Real-space rms width of the same Gaussian (A)."""
    return d * math.sqrt(math.log(2.0) / 2.0) / math.pi


class Target:
    """Atoms, united atoms and beads of one scene instance, centred in an L x L box.

    z is measured from the instance centre (the lamella mid-plane for the reference targets)."""

    def __init__(self, name="proteasome_20S", root=None, box=256.0, beads=True):
        from icefwd.realscene import BeadScene, KIND_NAME, STD_AA, STD_NT, RealScene

        root = str(root or SNAPSHOT)
        t0 = time.time()
        if beads:
            sc = BeadScene("cell1000", 1, root=root)     # bead types and profiles exactly as row (a)
            self.code_of = sc.code_of
            self.extra_species = sc.extra_species
        else:
            sc = RealScene("cell1000", 1, water_cache=False, root=root)
            self.extra_species = ()
        self.t_load = time.time() - t0
        s = sc.sc
        man = s.manifest()
        m = next(m for m in man if m["type"] == name and m["role"] == "reference")
        self.name, self.id = name, int(m["id"])
        R = np.asarray(m["R"], np.float64)
        tpl = s.template(name)
        p = tpl["pos"].astype(np.float64) @ R.T
        c = 0.5 * (p.max(0) + p.min(0))
        shift = np.array([box / 2 - c[0], box / 2 - c[1], 0.0])
        self.box = float(box)
        self.pos = (p + shift).astype(np.float32)            # instance frame: z = 0 at the instance centre
        self.Z = tpl["Z"].astype(np.int64)
        self.nh = s.template_nh(name).astype(np.int64)
        self.radius = float(s.inst_radius[self.id])
        self.mass_kDa = float(np.sum(_mass(self.Z))) / 1e3
        if beads:
            b = s.template_beads(name)
            self.bead_pos = (b["pos"].astype(np.float64) @ R.T + shift).astype(np.float32)
            names = [str(x) for x in b["name"]]
            kinds = np.asarray(b["kind"], np.int64)
            code = [self.code_of[n] if (n in STD_AA or n in STD_NT) else self.code_of[f"other {KIND_NAME[min(int(k), 3)]}"]
                    for n, k in zip(names, kinds)]
            self.bead_code = np.asarray(code, np.int64)

    def rotated(self, R):
        """Copy of the target turned by the extra rotation R (3x3) about its bounding-box centre,
        re-centred in x and y in the box, with z still measured from the box-centre plane."""
        import copy

        t = copy.copy(self)
        c = 0.5 * (self.pos.max(0) + self.pos.min(0))
        new = (self.pos.astype(np.float64) - c) @ np.asarray(R, np.float64).T
        c2 = 0.5 * (new.max(0) + new.min(0))
        shift = np.array([self.box / 2, self.box / 2, 0.0]) - np.array([c2[0], c2[1], c2[2]])
        t.pos = (new + shift).astype(np.float32)
        if hasattr(self, "bead_pos"):
            t.bead_pos = (((self.bead_pos.astype(np.float64) - c) @ np.asarray(R, np.float64).T) + shift).astype(np.float32)
        return t

    # ------------------------------------------------------------------ deposit lists per representation
    def z_range(self, dz):
        z0 = math.floor((float(self.pos[:, 2].min()) - 0.5) / dz) * dz
        z1 = math.ceil((float(self.pos[:, 2].max()) + 0.5) / dz) * dz
        return z0, z1

    def lists(self, rep):
        """(pos (N,3), code, weights) of one representation."""
        from icefwd.potential import BONDED_H

        if rep == "all":
            return self.pos, self.Z, None
        if rep == "ua":
            hv = self.Z > 1
            P, Z, nh = self.pos[hv], self.Z[hv], self.nh[hv]
            h = nh > 0
            pos = np.concatenate([P, P[h]])
            code = np.concatenate([Z, np.full(int(h.sum()), BONDED_H, np.int64)])
            w = np.concatenate([np.ones(len(Z), np.float32), nh[h].astype(np.float32)])
            return pos, code, w
        if rep == "beads":
            return self.bead_pos, self.bead_code, None
        raise ValueError(rep)

    def counts(self):
        hv = int((self.Z > 1).sum())
        return {"all": int(len(self.Z)), "ua": hv, "beads": int(len(self.bead_code))}


def _mass(Z):
    table = {1: 1.008, 6: 12.011, 7: 14.007, 8: 15.999, 11: 22.99, 12: 24.305, 15: 30.974, 16: 32.06,
             17: 35.45, 19: 39.098, 20: 40.078, 25: 54.938, 26: 55.845, 30: 65.38}
    return np.array([table[int(z)] for z in Z])


def builder(n, box, device, extra_species=()):
    from icefwd.ladder import LadderConfig
    from icefwd.potential import BONDED_H, Grid, SliceBuilder

    g = Grid(n, box, device=device)
    species = sorted(set(LadderConfig.species) | {BONDED_H} | set(extra_species))
    return g, SliceBuilder(g, 300e3, species, True, None)


def slice_spectra(sb, pos, code, w, z0, z1, dz):
    """Half-plane spectra V and A of every slice [z0 + k dz, z0 + (k+1) dz)."""
    import torch

    from icefwd.potential import sync

    n_s = int(round((z1 - z0) / dz))
    k = np.clip(np.floor((pos[:, 2] - z0) / dz).astype(np.int64), 0, n_s - 1)
    order = np.argsort(k, kind="stable")
    bounds = np.searchsorted(k[order], np.arange(n_s + 1))
    V, A = [], []
    sync(sb.grid.device)
    t0 = time.perf_counter()
    for s in range(n_s):
        sel = order[bounds[s]:bounds[s + 1]]
        spec = sb.spectra(pos[sel, :2], code[sel], weights=None if w is None else w[sel])
        V.append(spec["V"])
        A.append(spec["A"])
    sync(sb.grid.device)
    return torch.stack(V), torch.stack(A), time.perf_counter() - t0


def multislice(sb, V, A, dz, psi=None):
    """Plane wave through the slices (spectra V, A); returns the exit wave at the bottom face."""
    import torch

    g = sb.grid
    lam = _lam()
    prop = g.tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * dz) * g.antialias(g.q_full), dtype=torch.complex64)
    if psi is None:
        psi = torch.ones((g.n, g.n), dtype=torch.complex64, device=g.device)
    for s in range(V.shape[0]):
        t = sb.transmission({"V": V[s], "A": A[s]})
        psi = torch.fft.ifft2(torch.fft.fft2(psi * t) * prop)
    return psi


def stamps(sb, V, A, dz, K, place="centroid"):
    """K stamps: the slices split into K slabs of equal thickness, each projected into one
    transmission, with free-space propagation between them. Same exit plane as multislice.

    place="centroid": each stamp sits at the potential-weighted mean depth of its slab (slice s
    counted at z = s dz, where the reference multislice applies it); "middle": at the slab middle."""
    import torch

    g = sb.grid
    lam = _lam()
    n_s = V.shape[0]
    edges = np.round(np.linspace(0, n_s, K + 1)).astype(int)
    if place == "centroid":
        w = V[:, 0, 0].real.cpu().numpy().astype(np.float64)     # projected potential of each slice
        zs = np.arange(n_s) * dz
        centres = np.array([np.sum(w[a:b] * zs[a:b]) / np.sum(w[a:b]) if np.sum(w[a:b]) > 0 else 0.5 * (a + b) * dz
                            for a, b in zip(edges[:-1], edges[1:])])
    else:
        centres = 0.5 * (edges[1:] + edges[:-1]) * dz
    psi = torch.ones((g.n, g.n), dtype=torch.complex64, device=g.device)
    aa = g.antialias(g.q_full)

    def P(d):
        return g.tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * d) * aa, dtype=torch.complex64)

    z = 0.0
    for k in range(K):
        a, b = edges[k], edges[k + 1]
        if centres[k] > z:
            psi = torch.fft.ifft2(torch.fft.fft2(psi) * P(centres[k] - z))
        t = sb.transmission({"V": V[a:b].sum(0), "A": A[a:b].sum(0)})
        psi = psi * t
        z = centres[k]
    psi = torch.fft.ifft2(torch.fft.fft2(psi) * P(n_s * dz - z))
    return psi


def _lam():
    from icefwd import physics as ph

    return ph.wavelength(300e3)


def image(psi, n, box, z_exit, defocus=30000.0):
    """Contrast image c = I/<I> - 1 with the benchmark optics; defocus referenced to z = 0 (mid-plane)."""
    from icefwd.optics import Optics

    o = Optics(defocus_A=defocus)
    q = np.sqrt(np.fft.fftfreq(n, d=box / n)[:, None] ** 2 + np.fft.fftfreq(n, d=box / n)[None, :] ** 2)
    back = np.exp(-1j * math.pi * _lam() * q ** 2 * (-z_exit))
    I = np.abs(np.fft.ifft2(np.fft.fft2(psi) * back * o.transfer(q, 1.0 / box))) ** 2
    return I / I.mean() - 1.0


def window(n, dx, x0, y0, r, edge=20.0):
    """Soft circular window, as talk/noise/noise_terms.py (radius = instance radius, 20 A cosine edge)."""
    x = np.arange(n) * dx
    L = n * dx
    ddx = (x - x0 + L / 2) % L - L / 2
    ddy = (x - y0 + L / 2) % L - L / 2
    rr = np.sqrt(ddx[:, None] ** 2 + ddy[None, :] ** 2)
    return 0.5 * (1 + np.cos(np.pi * np.clip((rr - r) / edge, 0, 1)))


def ring(n, dx, q_max=0.5, nbins=None):
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    dq = 1.0 / (n * dx)
    nbins = nbins or int(q_max / dq)
    edges = np.linspace(0, q_max, nbins + 1)
    idx = np.digitize(qq, edges) - 1
    idx[(qq == 0) | (idx >= nbins)] = -1
    return idx, 0.5 * (edges[1:] + edges[:-1])


def ring_mean(x, idx, nb):
    m = idx >= 0
    return np.bincount(idx[m], x[m], minlength=nb) / np.maximum(np.bincount(idx[m], minlength=nb), 1)


def window_psd(a, w, dx, idx, nb):
    """PSD per unit window area (A^2), ring averaged, as talk/noise/noise_terms.py window_cross(a, a)."""
    A = np.fft.fft2(w * (a - np.sum(w * a) / w.sum()))
    return ring_mean(np.abs(A) ** 2 * dx * dx / np.sum(w ** 2), idx, nb)


def psd(a, dx, idx, nb):
    """PSD per unit area of a periodic image or wave (A^2), as icefwd.metrics.radial_psd."""
    F = np.fft.fft2(a)
    return ring_mean(np.abs(F) ** 2 * dx * dx / a.size, idx, nb)


def band_mean(y, q, band):
    lo, hi = BANDS[band]
    m = (q >= lo) & (q < hi)
    return float(np.mean(y[m]))


def zlp_mean(t_A, mfp_A=3950.0):
    """Mean zero-loss intensity of a lamella of thickness t (inelastic mean free path 395 nm, Rice et al. 2018).
    Used only where no saved run gives <I_zlp>."""
    return math.exp(-t_A / mfp_A)
