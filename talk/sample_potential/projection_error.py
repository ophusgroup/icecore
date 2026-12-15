"""Images from the four slice potentials of projection_methods.py, against 3D integration.

    ~/data/icecore/forward/bin/py projection_error.py [--thick 1000 2000] [--n 1024 256] [--device mps]

Same test as potential_models.py: 250 x 250 A crop of the benchmark cell around the 20S proteasome, lamellae of
100 and 200 nm, 2.5 A slices, 300 kV, multislice with both absorptive terms (the same, grid-based, for every
method: the energy-loss profile is 10 A wide, so it cannot be stamped), benchmark optics (3 um underfocus,
10 mrad). Only the elastic potential changes. Error: power of the contrast difference in a band over the shot
noise power of one tilt (3 e/A^2, zero-loss). Reference: int3d, the only one without the projection in depth
(atom heights to 0.25 A, tails past two slices go to the second).
  stamp_cut   the same patches cut at +-3 A with no taper and no restored integral, to show what the fix does.
Writes projection_error.json in the slide folder.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import torch

import common as C
import potential_models as PM
import projection_methods as P3
from icefwd import metrics as M
from icefwd import physics as ph
from icefwd.optics import Optics
from icefwd.potential import BONDING_PRESETS, Grid, InelasticModel, SliceBuilder, water_codes

WAVES = ("int3d", "fft", "stamp", "stamp_cut", "int2d")
ELEMENTS = (1, 6, 7, 8, 11, 12, 15, 16, 17, 19, 20, 25, 26, 30)
DZ, PAD, SUB, INT = PM.DZ, PM.PAD, PM.SUB, PM.INT_SPECIES


def run(atoms, t_A, n, F, dev):
    g = Grid(n, F, device=dev)
    none = BONDING_PRESETS["none"]
    sb = SliceBuilder(g, 300e3, PM.SPECIES, True, InelasticModel(), bonding=none)
    sbV = SliceBuilder(g, 300e3, PM.SPECIES, False, None, bonding=none)
    K = torch.as_tensor(PM.zsplit_kernels(g), device=dev)
    st = {"stamp": P3.Stamp(n, g.dx, ELEMENTS, g.antialias, dev),
          "stamp_cut": P3.Stamp(n, g.dx, ELEMENTS, g.antialias, dev, fix=False),
          "int2d": P3.Radial2D(n, g.dx, ELEMENTS, g.antialias, dev)}
    lam = ph.wavelength(300e3)
    prop = g.tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * DZ) * g.antialias(g.q_full), dtype=torch.complex64)
    half, ns = t_A / 2, int(round(t_A / DZ))
    P = np.concatenate([atoms["pos_s"], atoms["pos_w"]])
    code = np.concatenate([atoms["Z_s"], water_codes(atoms["Z_w"])])
    z_top = PM.Z_MID - half
    k = (P[:, 2] >= z_top) & (P[:, 2] < PM.Z_MID + half)
    P, code = P[k], code[k]
    zr = P[:, 2].astype(np.float64) - z_top
    sl = np.clip(np.floor(zr / DZ).astype(np.int64), 0, ns - 1)
    sub = np.clip(np.floor((zr - sl * DZ) / (DZ / SUB)).astype(np.int64), 0, SUB - 1)
    o = np.argsort(sl, kind="stable")
    P, code, sl, sub = P[o], code[o], sl[o], sub[o]
    bounds = np.searchsorted(sl, np.arange(ns + 1))
    int_idx = np.full(1024, -1)
    for i, c in enumerate(INT):
        int_idx[c] = i
    zero = lambda: torch.zeros((n, n // 2 + 1), dtype=torch.complex64, device=dev)  # noqa: E731
    acc, queue = {}, {}
    psi = {w: torch.ones((n, n), dtype=torch.complex64, device=dev) for w in WAVES}
    mean_v = {w: 0.0 for w in WAVES}
    t0 = time.perf_counter()
    for sa in range(-PAD, ns + 2 * PAD):
        if 0 <= sa < ns:
            a, b = bounds[sa], bounds[sa + 1]
            xy, cz = P[a:b, :2], code[a:b]
            spec = sb.spectra(xy, cz)
            ii = int_idx[cz]
            mi_ = ii >= 0
            if mi_.any():
                grids, present = PM.deposit_channels(g, xy[mi_], ii[mi_] * SUB + sub[a:b][mi_], len(INT) * SUB)
                Fk = torch.fft.rfft2(grids)
                for mi, m in enumerate(range(-PAD, PAD + 1)):
                    acc.setdefault(sa + m, zero())
                    for c0 in range(0, present.numel(), 20):
                        acc[sa + m] += (Fk[c0:c0 + 20] * K[mi][present[c0:c0 + 20]]).sum(0)
            if (~mi_).any():
                acc.setdefault(sa, zero())
                acc[sa] += sbV.spectra(xy[~mi_], cz[~mi_])["V"]
            queue[sa] = {"fft": sb.real(spec["V"]), "mod": torch.exp(-0.5 * sb.real(spec["A"] + spec["Ain"])),
                         **{w: s.build(xy, cz) for w, s in st.items()}}
        s = sa - PAD
        if s < -PAD:
            continue
        Vint = acc.pop(s, None)
        item = queue.pop(s, None) or {}
        item["int3d"] = sb.real(Vint) if Vint is not None else None
        mod = item.get("mod")
        for w in WAVES:
            V = item.get(w)
            if V is None:
                t = torch.ones((n, n), dtype=torch.complex64, device=dev)
            else:
                mean_v[w] += float(V.mean())
                t = torch.polar(mod if mod is not None else torch.ones_like(V), V * sb.sigma)
            t = torch.fft.ifft2(torch.fft.fft2(t) * sb.aa_full)
            psi[w] = torch.fft.ifft2(torch.fft.fft2(psi[w] * t) * prop)
    H = torch.as_tensor(Optics().transfer(g.q_full, 1.0 / F), dtype=torch.complex64, device=dev)
    back = torch.as_tensor(np.exp(1j * math.pi * lam * g.q_full ** 2 * (half + PAD * DZ)), dtype=torch.complex64,
                           device=dev)
    ims = {w: (torch.fft.ifft2(torch.fft.fft2(psi[w]) * back * H).abs() ** 2).cpu().numpy().astype(np.float64)
           for w in WAVES}
    print(f"n {n}, {t_A / 10:g} nm: {len(code):,} atoms, {time.perf_counter() - t0:.0f} s", flush=True)
    return ims, {w: v / t_A for w, v in mean_v.items()}, len(code)


def metrics(ims, n, F):
    dx = F / n
    idx, qc, _ = M.ring_bins(n, dx, q_max=min(0.44, 0.5 / dx))
    I = float(ims["int3d"].mean())
    shot = 1.0 / (C.DOSE * I)
    con = {w: v / v.mean() - 1.0 for w, v in ims.items()}
    out = {}
    for w in WAVES[1:]:
        p = M.radial_psd(con[w] - con["int3d"], dx, idx, len(qc))
        out[w] = {b: M.band_mean(p, qc, lo, hi) / shot for b, (lo, hi) in M.BANDS.items() if lo < (2 / 3) * 0.5 / dx * 0.8}
    return dict(mean_I=I, error_over_shot=out,
                mean_intensity_change_pct={w: 100 * (ims[w].mean() / I - 1) for w in WAVES[1:]})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thick", type=float, nargs="+", default=[1000.0, 2000.0])
    ap.add_argument("--n", type=int, nargs="+", default=[1024, 256])
    ap.add_argument("--device", default="mps")
    ap.add_argument("--out", default=str(C.SLIDES / "projection_error.json"))
    args = ap.parse_args()
    F = 250.0
    atoms = PM.gather(F, 1000.0)
    res = dict(scene="cell1000 snapshot 0c86c335, water seed 1, 250 A crop on the 20S proteasome", crop_A=F,
               slice_A=DZ, shifts=P3.SHIFTS, reach_A=P3.REACH, dose=C.DOSE, reference="int3d", bands=M.BANDS, rows=[])
    for n in args.n:
        for t in args.thick:
            ims, mv, N = run(atoms, t, n, F, args.device)
            row = dict(n=n, pixel_A=F / n, thickness_nm=t / 10, atoms=N, mean_potential_V=mv, **metrics(ims, n, F))
            res["rows"].append(row)
            for w, e in row["error_over_shot"].items():
                print(f"  {w:10s}", {b: f"{v:.2e}" for b, v in e.items()},
                      f"mean I {row['mean_intensity_change_pct'][w]:+.3f}%  mean V {mv[w]:.4f} (int3d {mv['int3d']:.4f})",
                      flush=True)
            Path(args.out).write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
