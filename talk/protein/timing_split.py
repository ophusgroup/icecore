"""What sets the time to build the potential of one molecule: the atom deposits or the FFTs.

    python timing_split.py [--target proteasome_20S --box 256 --n 1024 --repeat 3 --device cpu]

For each representation (all atoms with H, united atoms, residue beads) the slice spectra V and A of
every 2.5 A slice through the molecule alone are built twice, with the same icefwd SliceBuilder as
box_study.py:
  full   all deposits of the slice (what box_study.py times)
  ffts   one deposit per species present in the slice, so the same number of FFTs and almost no deposit
The difference is the cost of depositing the atoms. Best of --repeat runs.

Maps at d (20, 7, 3 A), as one would make them from an atomic model and then use them:
  make    atoms of each element spread (trilinear) onto a voxel grid of about d/2, one 3D FFT per element,
          times the element's potential (icefwd Kirkland) and the map blur T_d(q), summed, inverse FFT
  build   map to the slice spectra of the simulation grid: for each 2.5 A slice, the map plane at the slice
          centre (linear in z) times the slice thickness, one small 2D FFT, placed in the 1024^2 spectrum
Stamps (K per molecule), in the regime of a lamella where the FFTs of a slice are shared by every molecule:
  make    all-atom slice spectra of the molecule, summed over each of K slabs, to real space
  copy    one copy of the molecule in the lamella: each stamp shifted by a sub-pixel offset (bilinear) and
          added into a 4096^2 slice, against spreading the molecule's atoms into its slices (deposits only)
Writes timing_<target>.json.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import time

import numpy as np
import torch

import common as C


def build(sb, pos, code, w, z0, z1, dz, minimal):
    from icefwd.potential import sync

    n_s = int(round((z1 - z0) / dz))
    k = np.clip(np.floor((pos[:, 2] - z0) / dz).astype(np.int64), 0, n_s - 1)
    order = np.argsort(k, kind="stable")
    bounds = np.searchsorted(k[order], np.arange(n_s + 1))
    chans, deps = 0, 0
    sync(sb.grid.device)
    t0 = time.perf_counter()
    for s in range(n_s):
        sel = order[bounds[s]:bounds[s + 1]]
        if minimal:
            _, first = np.unique(code[sel], return_index=True)
            sel = sel[first]
        chans += len(np.unique(code[sel]))
        deps += len(sel)
        sb.spectra(pos[sel, :2], code[sel], weights=None if w is None else w[sel])
    sync(sb.grid.device)
    return time.perf_counter() - t0, chans / n_s, deps


def deposits_only(sb, pos, code, z0, z1, dz):
    """Time of spreading the atoms into their slices, minus the same with one atom per species."""
    n_s = int(round((z1 - z0) / dz))
    k = np.clip(np.floor((pos[:, 2] - z0) / dz).astype(np.int64), 0, n_s - 1)
    order = np.argsort(k, kind="stable")
    bounds = np.searchsorted(k[order], np.arange(n_s + 1))
    t = {}
    for minimal in (False, True):
        t0 = time.perf_counter()
        for s in range(n_s):
            sel = order[bounds[s]:bounds[s + 1]]
            if minimal:
                _, first = np.unique(code[sel], return_index=True)
                sel = sel[first]
            if len(sel):
                sb.deposit(pos[sel, :2], code[sel])
        t[minimal] = time.perf_counter() - t0
    return t[False] - t[True]


def make_map(T, box, d, z0, z1):
    """Atomic model -> map at resolution d on a grid of about d/2 (see the module docstring)."""
    from icefwd import physics as ph

    m = int(math.ceil(box / (d / 2)))
    h = box / m
    zc0 = z0 - h
    nz = int(math.ceil((z1 - z0) / h)) + 3
    f = np.stack(np.meshgrid(np.fft.fftfreq(nz, h), np.fft.fftfreq(m, h), np.fft.rfftfreq(m, h), indexing="ij"))
    q = np.sqrt((f ** 2).sum(0))
    blur = C.map_transfer(q, d)
    p = (T.pos.astype(np.float64) - np.array([0.0, 0.0, zc0]))[:, ::-1] / h          # (z, y, x) in voxels
    i0 = np.floor(p).astype(np.int64)
    fr = p - i0
    acc = np.zeros((nz, m, m // 2 + 1), np.complex128)
    for Z in np.unique(T.Z):
        sel = T.Z == Z
        grid = np.zeros(nz * m * m)
        for c in range(8):
            o = np.array([(c >> 2) & 1, (c >> 1) & 1, c & 1])
            w = np.prod(np.where(o, fr[sel], 1 - fr[sel]), axis=1)
            j = i0[sel] + o
            flat = (j[:, 0] % nz) * m * m + (j[:, 1] % m) * m + (j[:, 2] % m)
            grid += np.bincount(flat, weights=w, minlength=nz * m * m)
        acc += np.fft.rfftn(grid.reshape(nz, m, m)) * ph.projected_potential_ft(int(Z), q)
    M = np.fft.irfftn(acc * blur, s=(nz, m, m), axes=(0, 1, 2)) / h ** 3
    return M, h, zc0


def map_to_slices(M, h, zc0, z0, n_slices, dz, n_big):
    """Map -> slice spectra on the n_big^2 simulation grid (see the module docstring)."""
    nz, m, _ = M.shape
    fi = np.arange(m)
    rows = np.where(fi < (m + 1) // 2, fi, n_big - (m - fi))
    cols = np.arange(m // 2 + 1)
    out = torch.zeros((n_slices, n_big, n_big // 2 + 1), dtype=torch.complex64)
    for s in range(n_slices):
        k = (z0 + (s + 0.5) * dz - zc0) / h
        k0 = int(np.floor(k))
        fz = k - k0
        plane = ((1 - fz) * M[k0] + fz * M[min(k0 + 1, nz - 1)]) * dz
        F = torch.as_tensor(np.fft.rfft2(plane) * h * h, dtype=torch.complex64)
        out[s][torch.as_tensor(rows)[:, None], torch.as_tensor(cols)[None, :]] = F
    return out


def stamp_timing(sb, pos, code, z0, z1, dz, Ks, n_canvas=4096, repeat=3):
    """Make K stamps from the all-atom slice spectra; time one copy (shift and add) into a lamella slice."""
    import torch.nn.functional as Fnn

    V, _, t_atoms = C.slice_spectra(sb, pos, code, None, z0, z1, dz)
    n = sb.grid.n
    canvas = torch.zeros((n_canvas, n_canvas))
    lin = torch.linspace(-1, 1, n)
    base = torch.stack(torch.meshgrid(lin, lin, indexing="xy"), -1)[None]
    res = {"atoms_s": t_atoms}
    rng = np.random.default_rng(0)
    for K in Ks:
        t0 = time.perf_counter()
        slabs = np.array_split(np.arange(V.shape[0]), K)
        stamps = [sb.real(V[sl].sum(0)).float() for sl in slabs]
        t_make = time.perf_counter() - t0 + t_atoms
        best = 1e9
        for _ in range(repeat):
            t0 = time.perf_counter()
            for st in stamps:
                sx, sy = rng.uniform(-1, 1, 2) * 2 / n                    # sub-pixel shift, in grid_sample units
                x0, y0 = rng.integers(0, n_canvas - n, 2)
                moved = Fnn.grid_sample(st[None, None], base + torch.tensor([sx, sy], dtype=torch.float32), mode="bilinear",
                                        padding_mode="zeros", align_corners=True)[0, 0]
                canvas[y0:y0 + n, x0:x0 + n] += moved
            best = min(best, time.perf_counter() - t0)
        res[f"K{K}"] = dict(make_s=t_make, copy_s=best)
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="proteasome_20S")
    ap.add_argument("--box", type=float, default=256.0)
    ap.add_argument("--n", type=int, default=1024)
    ap.add_argument("--dz", type=float, default=2.5)
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--device", default=C.DEVICE)
    ap.add_argument("--root", default=None)
    ap.add_argument("--maps", type=float, nargs="*", default=[20.0, 7.0, 3.0])
    ap.add_argument("--stamps", type=int, nargs="*", default=[1, 2, 8])
    args = ap.parse_args()
    T = C.Target(args.target, args.root, args.box, beads=True)
    g, sb = C.builder(args.n, args.box, args.device, T.extra_species)
    z0, z1 = T.z_range(args.dz)
    out = dict(target=T.name, box=args.box, n=args.n, dz=args.dz, n_slices=int(round((z1 - z0) / args.dz)),
               device=str(args.device), threads=torch.get_num_threads(), load_avg=os.getloadavg(), reps={})
    for rep in ("all", "ua", "beads"):
        pos, code, w = T.lists(rep)
        r = {}
        for mode in ("full", "ffts"):
            ts = []
            for _ in range(args.repeat):
                t, ch, dep = build(sb, pos, code, w, z0, z1, args.dz, mode == "ffts")
                ts.append(t)
            r[mode] = min(ts)
            if mode == "full":
                r["channels_per_slice"], r["deposits"] = ch, dep
        r["deposit_s"] = r["full"] - r["ffts"]
        out["reps"][rep] = r
        print(f"{rep:6s} {r['deposits']:>8,d} deposits  {r['channels_per_slice']:4.1f} species per slice  "
              f"full {r['full']:5.2f} s  ffts only {r['ffts']:5.2f} s  deposits {r['deposit_s']:5.2f} s", flush=True)
    a = out["reps"]["all"]["full"]
    for rep in ("ua", "beads"):
        print(f"{rep}: time relative to all atoms {out['reps'][rep]['full'] / a:.2f}")
    # maps: make from the model, then build the slice potentials
    out["maps"] = {}
    for d in args.maps:
        tm, tb = [], []
        for _ in range(args.repeat):
            t0 = time.perf_counter()
            M, h, zc0 = make_map(T, args.box, d, z0, z1)
            tm.append(time.perf_counter() - t0)
            t0 = time.perf_counter()
            map_to_slices(M, h, zc0, z0, out["n_slices"], args.dz, args.n)
            tb.append(time.perf_counter() - t0)
        out["maps"][f"{d:g}"] = dict(voxel_A=h, voxels=int(M.size), make_s=min(tm), build_s=min(tb))
        print(f"map {d:g} A: {M.shape} voxels of {h:.2f} A  make {min(tm):.3f} s ({min(tm) / a:.3f} of atoms)  "
              f"build {min(tb):.3f} s ({min(tb) / a:.3f})", flush=True)
    # stamps
    pos, code, _ = T.lists("all")
    dep = min(deposits_only(sb, pos, code, z0, z1, args.dz) for _ in range(args.repeat))
    out["stamps"] = stamp_timing(sb, pos, code, z0, z1, args.dz, args.stamps, repeat=args.repeat)
    out["stamps"]["atoms_deposit_s"] = dep
    for K in args.stamps:
        r = out["stamps"][f"K{K}"]
        print(f"stamps K={K}: make {r['make_s']:.2f} s once per orientation; one copy {1e3 * r['copy_s']:.1f} ms "
              f"against {1e3 * dep:.0f} ms to spread its atoms", flush=True)
    print("load average", out["load_avg"])
    f = C.OUT / f"timing_{args.target}.json"
    f.write_text(json.dumps(out, indent=1))
    print("wrote", f)


if __name__ == "__main__":
    main()
