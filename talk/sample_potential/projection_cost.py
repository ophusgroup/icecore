"""Time per 2.5 A slice of the whole benchmark cell for the four slice potentials of projection_methods.py.

    py projection_cost.py [--scene-root <snapshot>] [--n 4096 1024] [--device cuda|mps] [--reps 7]

One script for any GPU; on an L40S the printed times are the answer. On another GPU they become L40S estimates in
two parts, because the per-atom part (sorting, copying the atoms to the GPU) and the grid part scale differently:
  per atom: the time on a 128^2 grid, x (5.6 ms, the engine on one L40S at 512^2) / (engine here at 128^2)
  grid:     the rest, x (23.95 - 5.6 ms, the engine's grid part on one L40S at 4096^2) / (the same part here)
The engine here is icefwd's SliceBuilder with the elastic and band-limit absorption terms, timed on one L40S in
coarse_pixel_mip_timing. The grid ratio is an FFT ratio. The stamp and the 3D integration do no FFT, only scatter
adds and lookups, which may scale like the per-atom part instead, so they get a range:
  l40s_ms[0]  two-part scaling as above
  l40s_ms[1]  everything x the per-atom ratio (the smaller speed-up); same as [0] for the FFT methods
Every method starts from the slice's atoms on the host and ends with the elastic potential on the grid:
  stamp    2D lookup table, torch index_add_ of one patch per atom
  fft      2D projection by FFT: one B-spline deposit and one FFT per element, one FFT back
  int2d    2D integration: one radial profile per element, interpolated on every pixel inside the cutoff at the
           atom's exact position, one slice per atom
  int3d    3D integration in real space, as abTEM's projection="finite": for every slice an atom reaches, the
           radial profile of its potential integrated between the slice faces, interpolated on every pixel
           inside the element's cutoff (abTEM's own cutoffs, 3.2 to 5.1 A)
  stamp_metal  the stamp with a hand-written GPU kernel (atomic adds), Apple GPUs only: how much of the stamp's
           time is torch's scatter
The median of --reps slices' times is kept. Each run is appended to projection_cost_<device>.json in the slide
folder; the figure takes the smallest and largest estimate over the runs.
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
from icefwd import physics as ph
from icefwd.potential import BONDING_PRESETS, Grid, SliceBuilder, sync, water_codes
from icefwd.realscene import RealScene

L40S_ENGINE_MS = {4096: 23.95, 1024: 6.04, 512: 5.61}   # V + band-limit absorption, coarse_pixel_mip_timing
CUTOFF = P3.CUTOFF
DZ = 2.5

METAL = """
#include <metal_stdlib>
using namespace metal;
kernel void stamp(device atomic<float>* grid [[buffer(0)]], constant float* table [[buffer(1)]],
                  constant int* row [[buffer(2)]], constant int* base [[buffer(3)]],
                  constant int& P [[buffer(4)]], constant int& m [[buffer(5)]], uint a [[thread_position_in_grid]]) {
    constant float* t = table + row[a] * P * P;
    for (int i = 0; i < P; i++) for (int j = 0; j < P; j++)
        atomic_fetch_add_explicit(&grid[base[a] + i * m + j], t[i * P + j], memory_order_relaxed);
}
"""


class Real3D:
    """abTEM-style finite projection: cumulative z integrals on a radial grid, disk interpolation per atom and slice."""

    def __init__(self, n, dx, elements, dev, dr=0.05, dzt=0.02):
        self.n, self.dx, self.dev, self.dr, self.dzt = n, dx, dev, dr, dzt
        self.rc = {z: CUTOFF.get(z, 5.0) for z in elements}
        self.tab, self.off = {}, {}
        par = ph.kirkland_table()
        for z in elements:
            rc = self.rc[z]
            r = np.maximum(np.arange(0, rc + 2 * dr, dr), dx / 2)
            zz = np.arange(-rc, rc + dzt, dzt)
            p = par[z]
            R = np.hypot(r[None, :], zz[:, None])[..., None]
            a, b, c, d = p[0:6:2], p[1:6:2], p[6:12:2], p[7:12:2]
            V = (2 * math.pi ** 2 * ph.A0_E * a / R * np.exp(-2 * math.pi * R * np.sqrt(b))
                 + 2 * math.pi ** 2.5 * ph.A0_E * c * d ** -1.5 * np.exp(-math.pi ** 2 * R * R / d)).sum(-1)
            cum = np.concatenate([np.zeros((1, r.size)), np.cumsum(0.5 * (V[1:] + V[:-1]) * dzt, 0)])
            self.tab[z] = torch.tensor(cum, dtype=torch.float32, device=dev)
            k = int(math.ceil(rc / dx))
            o = np.arange(-k, k + 2)
            oi, oj = np.meshgrid(o, o, indexing="ij")
            keep = np.hypot(oi - 0.5, oj - 0.5) * dx < rc + dx          # disk, as abTEM's
            self.off[z] = (torch.tensor(oi[keep], dtype=torch.float32, device=dev),
                           torch.tensor(oj[keep], dtype=torch.float32, device=dev))

    def build(self, xy, zr, Z, lo, hi, chunk=8192):
        """Potential between heights lo and hi from atoms at heights zr."""
        n, dx = self.n, self.dx
        g = torch.zeros(n * n, dtype=torch.float32, device=self.dev)
        for z in np.unique(Z):
            rc = self.rc[int(z)]
            s = (Z == z) & (zr > lo - rc) & (zr < hi + rc)
            p, h = xy[s], zr[s]
            T = self.tab[int(z)]
            oi, oj = self.off[int(z)]
            for a in range(0, len(p), chunk):
                u = torch.as_tensor(np.asarray(p[a:a + chunk] / dx, np.float32), device=self.dev)
                hh = torch.as_tensor(np.asarray(h[a:a + chunk], np.float32), device=self.dev)
                ia, ib = (((x - hh + rc) / self.dzt).clamp(0, T.shape[0] - 1.001) for x in (lo, hi))
                prof = [torch.lerp(T[f.to(torch.int64)], T[f.to(torch.int64) + 1], (f % 1)[:, None]) for f in (ia, ib)]
                prof = prof[1] - prof[0]                                  # (N, nr)
                i0 = torch.floor(u)
                px, py = i0[:, 0:1] + oi, i0[:, 1:2] + oj
                r = torch.hypot((px - u[:, 0:1]) * dx, (py - u[:, 1:2]) * dx)
                x = r.clamp_max(rc) / self.dr
                k = x.to(torch.int64)
                v = torch.lerp(prof.gather(1, k), prof.gather(1, k + 1), x - k) * (r < rc)
                idx = (torch.remainder(px, n) * n + torch.remainder(py, n)).to(torch.int64)
                g.index_add_(0, idx.reshape(-1), v.reshape(-1))
        return g.view(n, n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene-root", default=str(PM.SNAP))
    ap.add_argument("--n", type=int, nargs="+", default=[128, 4096, 1024])
    ap.add_argument("--device", default="cuda" if torch.cuda.is_available() else "mps")
    ap.add_argument("--reps", type=int, default=15)
    ap.add_argument("--out", default=str(C.SLIDES))
    args = ap.parse_args()
    dev = args.device
    sc = RealScene("cell1000", 1, root=Path(args.scene_root))
    F = sc.footprint
    z0 = 4000.0
    P, code = next(iter(sc.iter_slabs(z0, z0 + 50.0, 50.0)))[:2]
    P = P.copy()
    P[:, :2] = np.mod(P[:, :2], F)
    el = np.where(code >= 110, np.where(code == 110, 8, 1), code).astype(np.int64)
    zr = P[:, 2].astype(np.float64) - z0
    sl = np.floor(zr / DZ).astype(int)
    elements = tuple(int(z) for z in np.unique(el))
    slices = [5 + k % 10 for k in range(args.reps)]
    near = {s: np.abs(sl - s) <= 3 for s in set(slices)}
    data = {s: (P[sl == s, :2], el[sl == s], code[sl == s]) for s in set(slices)}
    data3 = {s: (P[near[s], :2], zr[near[s]], el[near[s]]) for s in set(slices)}
    atoms = float(np.mean([len(d[1]) for d in data.values()]))
    print(f"{F:g} A cell, {atoms:,.0f} atoms per slice, elements {elements}", flush=True)
    none = BONDING_PRESETS["none"]
    res = dict(device=dev, gpu=torch.cuda.get_device_name(0) if dev == "cuda" else dev, torch=torch.__version__,
               footprint_A=F, slice_A=DZ, atoms_per_slice=atoms, elements=elements, reps=args.reps,
               l40s_engine_ms=L40S_ENGINE_MS, cases=[])
    for n in args.n:
        g = Grid(n, F, device=dev)
        engine = SliceBuilder(g, 300e3, PM.SPECIES, True, None, bonding=none)
        fft = SliceBuilder(g, 300e3, elements, False, None, bonding=none)
        st = P3.Stamp(n, g.dx, elements, g.antialias, dev)
        r2 = P3.Radial2D(n, g.dx, elements, g.antialias, dev)
        r3 = Real3D(n, g.dx, elements, dev)
        m = {"engine": lambda s: engine.spectra(data[s][0], data[s][2]),
             "fft": lambda s: fft.real(fft.spectra(data[s][0], data[s][1].astype(np.uint8))["V"]),
             "stamp": lambda s: st.build(data[s][0], data[s][1]),
             "int2d": lambda s: r2.build(data[s][0], data[s][1]),
             "int3d": lambda s: r3.build(data3[s][0], data3[s][1], data3[s][2], s * DZ, (s + 1) * DZ)}
        if dev == "mps":
            lib = torch.mps.compile_shader(METAL)

            def metal(s):
                row, base = st.locate(data[s][0], data[s][1])
                grid = torch.zeros(st.m * st.m, dtype=torch.float32, device=dev)
                lib.stamp(grid, st.table, row.to(torch.int32), base.to(torch.int32), st.P, st.m, threads=row.numel())
                return st.fold(grid)
            m["stamp_metal"] = metal
            d = (metal(5) - st.build(*data[5][:2])).abs().max().item()
            print(f"n {n}: Metal and torch stamps differ by {d:.1e} V A", flush=True)
        if n > 128:
            a, b = fft.real(fft.spectra(data[5][0], data[5][1].astype(np.uint8))["V"]), st.build(*data[5][:2])
            print(f"n {n}: stamp against fft, rms difference / rms {((a - b).std() / a.std()).item():.2e}, "
                  f"mean {b.mean().item() / a.mean().item():.5f}", flush=True)
        t = {k: [] for k in m}
        for k, f in m.items():
            f(5)                                                        # warm up
        for s in slices:
            for k, f in m.items():
                sync(dev)
                t0 = time.perf_counter()
                f(s)
                sync(dev)
                t[k].append(1e3 * (time.perf_counter() - t0))
        med = {k: float(np.median(v)) for k, v in t.items()}
        if n == 128:
            base = dict(med)                                            # per-atom part, no grid work to speak of
            res["per_atom_ms"] = base
            print("per-atom part:", {k: round(v, 2) for k, v in base.items()}, "ms", flush=True)
            continue
        if n == 4096:
            grid_ratio = (med["engine"] - base["engine"]) / (L40S_ENGINE_MS[4096] - L40S_ENGINE_MS[512])
            atom_ratio = base["engine"] / L40S_ENGINE_MS[512]
            res.update(grid_ratio=grid_ratio, atom_ratio=atom_ratio)
        if dev == "cuda":
            est = {k: [v, v] for k, v in med.items()}
        else:
            est = {k: [base[k] / atom_ratio + max(v - base[k], 0.0) / grid_ratio] * 2 for k, v in med.items()}
            for k in est.keys() & {"stamp", "stamp_metal", "int2d", "int3d"}:
                est[k][1] = med[k] / atom_ratio
        pairs3 = float(np.mean([sum(int(((data3[s][2] == z) & (data3[s][1] > s * DZ - r3.rc[z])
                                         & (data3[s][1] < (s + 1) * DZ + r3.rc[z])).sum()) * len(r3.off[z][0])
                                    for z in elements) for s in set(slices)]))
        pairs2 = float(np.mean([sum(int((data[s][1] == z).sum()) * len(r2.off[z][0]) for z in elements) for s in set(slices)]))
        res["cases"].append(dict(n=n, pixel_A=F / n, patch=st.P, ms=med, raw_ms=t, l40s_ms=est,
                                 adds_per_slice=dict(stamp=atoms * st.P ** 2, fft=atoms * 16, int2d=pairs2, int3d=pairs3)))
        print(f"n {n}:", {k: round(v, 2) for k, v in med.items()}, "ms; L40S",
              {k: [round(x, 1) for x in v] for k, v in est.items()}, f"adds stamp {atoms * st.P ** 2:.2e} int3d {pairs3:.2e}",
              flush=True)
    f = Path(args.out) / f"projection_cost_{dev}.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    runs = old.get("runs", []) if "runs" in old else []
    f.write_text(json.dumps(dict(runs=runs + [res]), indent=1))


if __name__ == "__main__":
    main()
