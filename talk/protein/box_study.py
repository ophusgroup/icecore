"""One reference target alone in a small box: sample representations and precomputed stamps.

    python box_study.py --target proteasome_20S --box 256 --n 1024 --device cpu
    python box_study.py --target ribosome_80S --box 512 --n 1024 --device cpu --no-reps

Representations, each run through multislice (2.5 A slices, band-limit absorptive term, 300 kV):
  all       every atom, hydrogens explicit (reference)
  ua        heavy atoms, bonded hydrogens folded in (as forward/scripts/hydrogen_study.py)
  beads     one bead per residue or nucleotide, bead potentials of row (a) (icefwd BeadScene)
  map<d>    the all-atom potential blurred by a 3D Gaussian that halves the amplitude at 1/d
Stamps: the all-atom slices split into K slabs of equal thickness; each slab is projected into one
transmission exp(i sigma V - A/2) at its potential-weighted mean depth (--place middle: at the slab
middle), with free-space propagation between the stamps.

The target keeps its scene orientation and sits alone in vacuum. Output (exit waves and timings):
$ICECORE_DATA/talk/protein/box_<target>_n<n>_L<box>.npz. Nothing in scene/ or forward/ is changed.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import torch

import common as C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="proteasome_20S")
    ap.add_argument("--box", type=float, default=256.0)
    ap.add_argument("--n", type=int, default=1024)
    ap.add_argument("--dz", type=float, default=2.5)
    ap.add_argument("--device", default=C.DEVICE, help="torch device (default $ICEFWD_DEVICE, else cpu)")
    ap.add_argument("--root", default=None, help="scene snapshot (default: the benchmark snapshot)")
    ap.add_argument("--maps", type=float, nargs="*", default=[3.0, 7.0, 20.0])
    ap.add_argument("--stamps", type=int, nargs="*", default=[1, 2, 3, 4, 6, 8, 12])
    ap.add_argument("--no-reps", action="store_true", help="stamps only (no ua, beads, maps)")
    ap.add_argument("--threads", type=int, default=0)
    ap.add_argument("--place", default="centroid", choices=["centroid", "middle"], help="stamp depth in its slab")
    ap.add_argument("--tag", default="", help="suffix of the output file")
    args = ap.parse_args()
    if args.threads:
        torch.set_num_threads(args.threads)
    C.OUT.mkdir(parents=True, exist_ok=True)

    t_start = time.time()
    T = C.Target(args.target, args.root, args.box, beads=not args.no_reps)
    g, sb = C.builder(args.n, args.box, args.device, T.extra_species)
    z0, z1 = T.z_range(args.dz)
    from icefwd.potential import BONDING_MODE                          # $ICEFWD_BONDING: none, water or all
    info = dict(target=T.name, box=args.box, n=args.n, dx=g.dx, dz=args.dz, z0=z0, z1=z1, bonding=BONDING_MODE,
                radius=T.radius, mass_kDa=T.mass_kDa, centre=[args.box / 2, args.box / 2],
                device=str(args.device), threads=torch.get_num_threads(), t_scene_load=T.t_load)
    print(f"{T.name}: z {z0:.1f} to {z1:.1f} A ({(z1 - z0) / args.dz:.0f} slices), {T.mass_kDa:.0f} kDa, "
          f"grid {args.n}^2 of {g.dx:.4f} A", flush=True)

    waves, t_pot, t_ms = {}, {}, {}
    reps = ["all"] if args.no_reps else ["all", "ua", "beads"]
    for rep in reps:
        pos, code, w = T.lists(rep)
        V, A, tp = C.slice_spectra(sb, pos, code, w, z0, z1, args.dz)
        t0 = time.perf_counter()
        waves[rep] = C.multislice(sb, V, A, args.dz).cpu().numpy()
        t_ms[rep] = time.perf_counter() - t0
        t_pot[rep] = tp
        print(f"  {rep:6s} {len(code):>8,d} deposits  potential {tp:6.1f} s  multislice {t_ms[rep]:5.1f} s", flush=True)
        if rep == "all":
            V_all, A_all = V, A
        else:
            del V, A

    if not args.no_reps:
        # maps: in-plane Gaussian on every slice spectrum, then the same Gaussian along z
        for d in args.maps:
            Tq = torch.as_tensor(C.map_transfer(g.q_half, d), dtype=torch.complex64, device=V_all.device)
            s = C.map_sigma(d) / args.dz
            r = max(1, int(np.ceil(4 * s)))
            k = np.exp(-0.5 * (np.arange(-r, r + 1) / max(s, 1e-6)) ** 2)
            k /= k.sum()
            Vm, Am = torch.zeros_like(V_all), torch.zeros_like(A_all)
            n_s = V_all.shape[0]
            for j, kj in zip(range(-r, r + 1), k):
                lo, hi = max(0, -j), min(n_s, n_s - j)
                Vm[lo:hi] += float(kj) * V_all[lo + j:hi + j]
                Am[lo:hi] += float(kj) * A_all[lo + j:hi + j]
            Vm *= Tq
            Am *= Tq
            waves[f"map{d:g}"] = C.multislice(sb, Vm, Am, args.dz).cpu().numpy()
            del Vm, Am
            print(f"  map {d:g} A done", flush=True)

    for K in args.stamps:
        t0 = time.perf_counter()
        waves[f"stamp{K}"] = C.stamps(sb, V_all, A_all, args.dz, K, args.place).cpu().numpy()
        print(f"  stamp K={K:<3d} {time.perf_counter() - t0:5.2f} s", flush=True)

    info.update(counts=T.counts() if not args.no_reps else {"all": int(len(T.Z))},
                t_potential=t_pot, t_multislice=t_ms, wall_s=time.time() - t_start,
                gpu_peak_GB=(torch.cuda.max_memory_allocated() / 1e9 if str(args.device).startswith("cuda") else None),
                n_slices=int(V_all.shape[0]), stamps=args.stamps, maps=args.maps, place=args.place,
                z_centroid=float(np.sum(V_all[:, 0, 0].real.cpu().numpy() * (z0 + np.arange(V_all.shape[0]) * args.dz))
                                 / np.sum(V_all[:, 0, 0].real.cpu().numpy())))
    f = C.OUT / f"box_{T.name}_n{args.n}_L{args.box:g}{args.tag}.npz"
    np.savez(f, info=json.dumps(info), **{k: v.astype(np.complex64) for k, v in waves.items()})
    print(f"wrote {f}  ({time.time() - t_start:.0f} s)", flush=True)


if __name__ == "__main__":
    main()
