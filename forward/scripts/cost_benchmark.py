"""Wall time and memory of each rung run on its own, per lamella thickness.

    python scripts/cost_benchmark.py --scene standin --footprint 256 --pixel 0.25

The lamella's atoms are first read into memory (sorted by z) so that scene generation is
timed separately ("scene streaming"). Each rung is then timed alone, with device syncs:
  rung 1  projected potential of all atoms (one deposition + one FFT per species), linear CTF
  rung 2  same projection, exp(i sigma V - A/2), CTF
  rung 3  slabs of --slab3 A (default 50), CTF per slab, linear
  rung 4  multislice, 2.5 A slices, band-limit absorption
  rung 5  multislice with inelastic zero-loss absorption
Writes runs/<tag>/cost_table.json and prints a table.
"""
from __future__ import annotations

import argparse
import json
import math
import time
import warnings

import numpy as np
import torch

from icefwd import physics as ph
from icefwd.ladder import LadderConfig, run_lamellae
from icefwd.optics import Optics
from icefwd.paths import RUNS
from icefwd.potential import Grid, InelasticModel, SliceBuilder, device_memory, empty_cache, reset_peak_memory, sync
from icefwd.standin import ArrayScene

warnings.filterwarnings("ignore", message="An output with one or more elements was resized")
SPECIES = LadderConfig.species


def materialize(scene, z0, z1, slab=200.0):
    pos, Z = [], []
    for p, z in scene.iter_slabs(z0, z1, slab):
        pos.append(p)
        Z.append(z)
    return np.concatenate(pos), np.concatenate(Z)


def mem_gb(dev):
    return device_memory(dev) / 1e9 if str(dev) != "cpu" else float("nan")


def timed(dev, fn):
    empty_cache(dev)
    reset_peak_memory(dev)
    sync(dev)
    t0 = time.perf_counter()
    out = fn()
    sync(dev)
    return out, time.perf_counter() - t0, mem_gb(dev)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="standin")
    ap.add_argument("--footprint", type=float, default=256.0)
    ap.add_argument("--pixel", type=float, default=0.25)
    ap.add_argument("--n", type=int, default=None, help="grid size (overrides footprint/pixel)")
    ap.add_argument("--seed", type=int, default=0, help="water seed")
    ap.add_argument("--scene-root", default=None, help="scene snapshot folder (scripts/snapshot_scene.py)")
    ap.add_argument("--slab3", type=float, default=50.0)
    ap.add_argument("--thicknesses", type=float, nargs="+",
                    default=[250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0])
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()
    from run_ladder import real_scene, standin_scene  # noqa: E402

    if args.scene == "standin":
        sc = standin_scene(args.footprint, args.seed)
    else:
        sc = real_scene(args.scene, args.seed, root=args.scene_root)
        args.footprint = sc.footprint
    F = args.footprint
    n = args.n or int(round(F / args.pixel))
    tag = args.tag or f"{args.scene}_F{int(F)}_px{F / n:.3g}_dz2.5"
    tmax = max(args.thicknesses)
    t0 = time.perf_counter()
    pos, Z = materialize(sc, 4000 - tmax / 2, 4000 + tmax / 2)
    t_scene = time.perf_counter() - t0
    arr = ArrayScene(pos, Z, F)
    del pos, Z
    zs = arr._p[:, 2]
    print(f"scene streaming: {len(zs):,} atoms in {t_scene:.1f} s", flush=True)

    grid = Grid(n, F)
    dev = grid.device
    optics = Optics()
    lam = ph.wavelength(optics.energy_ev)
    sb = SliceBuilder(grid, 300e3, SPECIES, True, None)
    sigma = sb.sigma
    Hh = torch.as_tensor(optics.transfer(grid.q_half, 1 / F), dtype=torch.complex64, device=dev)
    H = torch.as_tensor(optics.transfer(grid.q_full, 1 / F), dtype=torch.complex64, device=dev)
    chi = torch.as_tensor(optics.chi(grid.q_half), dtype=torch.float32, device=dev)
    qh = grid.tensor(grid.q_half)
    rows = []
    for t in sorted(args.thicknesses):
        a, b = np.searchsorted(zs, [4000 - t / 2, 4000 + t / 2])
        xy, Zt = arr._p[a:b, :2], arr._Z[a:b]
        row = dict(thickness_nm=t / 10, atoms=int(b - a))

        def rung1():
            V = sb.spectra(xy, Zt)["V"]
            return torch.fft.irfft2(2 * sigma * V * Hh.abs() * torch.sin(chi), s=(n, n)) + 1

        def rung2():
            sp = sb.spectra(xy, Zt)
            tr = sb.transmission(sp)
            return torch.fft.ifft2(torch.fft.fft2(tr) * H).abs() ** 2

        def rung3():
            C = torch.zeros((n, n // 2 + 1), dtype=torch.complex64, device=dev)
            S = torch.zeros_like(C)
            nsl = int(math.ceil(t / args.slab3))
            for k in range(nsl):
                z0 = 4000 - t / 2 + k * args.slab3
                z1 = min(z0 + args.slab3, 4000 + t / 2)
                i, j = np.searchsorted(zs, [z0, z1])
                V = sb.spectra(arr._p[i:j, :2], arr._Z[i:j])["V"]
                phf = math.pi * lam * (4000 - 0.5 * (z0 + z1)) * qh * qh
                C += V * torch.cos(phf)
                S += V * torch.sin(phf)
            spec = 2 * sigma * Hh.abs() * (torch.sin(chi) * C + torch.cos(chi) * S)
            return torch.fft.irfft2(spec, s=(n, n)) + 1

        def ms(inelastic):
            cfg = LadderConfig(n=n, extent=F, thicknesses_A=(t,), slice_A=2.5,
                               inelastic=InelasticModel() if inelastic else None,
                               waves=("ms_in",) if inelastic else ("ms",), projections=False,
                               species=SPECIES, slab_A=50.0)
            return run_lamellae(arr, cfg, progress=False)

        # warm-up: kernels and caches are built once per grid and are not part of a run
        if t == min(args.thicknesses):
            ms(False), ms(True)
        for name, fn in (("rung1_s", rung1), ("rung2_s", rung2), ("rung3_s", rung3),
                         ("rung4_s", lambda: ms(False)), ("rung5_s", lambda: ms(True))):
            _, dt, m = timed(dev, fn)
            row[name] = dt
            row[name.replace("_s", "_device_GB")] = m
        rows.append(row)
        print(json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()}), flush=True)
    out = dict(tag=tag, n=n, pixel=F / n, footprint=F, slab3=args.slab3, device=str(dev),
               scene_streaming_s=t_scene, scene_atoms=int(len(zs)), rows=rows)
    (RUNS / tag).mkdir(parents=True, exist_ok=True)
    (RUNS / tag / "cost_table.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
