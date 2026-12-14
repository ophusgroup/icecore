"""Stamp test over many orientations of one reference target (the box study of fig_stamp, repeated).

    python orient_sweep.py --target proteasome_20S --box 256 --n 1024 --n-orient 200 --zlp 0.699
    python orient_sweep.py --target ribosome_80S --box 512 --n 1024 --n-orient 100 --zlp 0.699

Orientation 0 is the scene orientation; orientation i > 0 adds a rotation drawn uniformly from SO(3)
(seed + i). For each orientation: all-atom multislice (2.5 A slices) and K stamps at the potential-weighted
depth of each slab, as box_study.py; then the error in the target window over the counting noise of one tilt,
band means in the 20, 7 and 3 A bands (common.BANDS) and the windowed error spectrum over the shot noise of
one tilt for every orientation and K, so other bands can be taken later. No exit waves are kept.

--zlp: mean zero-loss intensity of the lamella for the counting noise. Pass the value of benchmark row (c)
(0.699 at 100 nm) on a machine that does not hold that run; without it the run's own analysis is read, else
exp(-t / 395 nm). Output: $ICECORE_DATA/talk/protein/orient_<target>_n<n>_L<box>.npz (and a .json summary),
written after every orientation so a stopped job keeps what it has.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np
import torch

import common as C


def random_rotation(rng):
    q = rng.normal(size=4)
    q /= np.linalg.norm(q)
    a, b, c, d = q
    return np.array([[a * a + b * b - c * c - d * d, 2 * (b * c - a * d), 2 * (b * d + a * c)],
                     [2 * (b * c + a * d), a * a - b * b + c * c - d * d, 2 * (c * d - a * b)],
                     [2 * (b * d - a * c), 2 * (c * d + a * b), a * a - b * b - c * c + d * d]])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="proteasome_20S")
    ap.add_argument("--box", type=float, default=256.0)
    ap.add_argument("--n", type=int, default=1024)
    ap.add_argument("--dz", type=float, default=2.5)
    ap.add_argument("--n-orient", type=int, default=20)
    ap.add_argument("--seed", type=int, default=1000)
    ap.add_argument("--stamps", type=int, nargs="*", default=[1, 2, 3, 4, 5, 6, 8, 10, 12, 16, 24, 32])
    ap.add_argument("--t", type=float, default=1000.0, help="lamella thickness for the counting noise (A)")
    ap.add_argument("--zlp", type=float, default=None, help="mean zero-loss intensity at --t")
    ap.add_argument("--device", default=C.DEVICE)
    ap.add_argument("--root", default=None)
    args = ap.parse_args()
    C.OUT.mkdir(parents=True, exist_ok=True)
    if args.zlp is None:
        from lamella_errors import mean_zlp

        src, z = mean_zlp()
        I = z[float(args.t)] if z and float(args.t) in z else C.zlp_mean(args.t)
    else:
        I, src = args.zlp, "argument"
    P_count = 1.0 / (C.DOSE * I)

    t0 = time.time()
    T0 = C.Target(args.target, args.root, args.box, beads=False)
    g, sb = C.builder(args.n, args.box, args.device)
    n, box, dx = args.n, args.box, g.dx
    idx, q = C.ring(n, dx, q_max=0.5)
    nb = len(q)
    w = C.window(n, dx, box / 2, box / 2, T0.radius)
    rng = np.random.default_rng(args.seed)
    name = f"orient_{T0.name}_n{n}_L{box:g}"
    res = dict(R=[], thick=[], rel4=[], seconds=[], img=[], **{f"band{b}": [] for b in C.BANDS})
    print(f"{T0.name}: {args.n_orient} orientations, grid {n}^2 of {dx:.4f} A, device {args.device}, "
          f"P_count {P_count:.3f} A^2 (<I_zlp> {I:.3f}, {src})", flush=True)
    for i in range(args.n_orient):
        ti = time.time()
        R = np.eye(3) if i == 0 else random_rotation(rng)
        T = T0.rotated(R)
        z0, z1 = T.z_range(args.dz)
        pos, code, wts = T.lists("all")
        V, A, _ = C.slice_spectra(sb, pos, code, wts, z0, z1, args.dz)
        ref = C.multislice(sb, V, A, args.dz).cpu().numpy()
        c_ref = C.image(ref, n, box, z1)
        sig_wave = C.psd(ref - ref.mean(), dx, idx, nb)
        bands, r4, imgs = {b: [] for b in C.BANDS}, [], []
        for K in args.stamps:
            wK = C.stamps(sb, V, A, args.dz, K).cpu().numpy()
            img = C.window_psd(C.image(wK, n, box, z1) - c_ref, w, dx, idx, nb)
            imgs.append(img / P_count)                      # error spectrum / shot noise, any band later
            for b in C.BANDS:
                bands[b].append(C.band_mean(img, q, b) / P_count)
            with np.errstate(invalid="ignore", divide="ignore"):
                r4.append(float(np.interp(0.25, q, C.psd(wK - ref, dx, idx, nb) / sig_wave)))
        del V, A
        res["R"].append(R.tolist())
        res["thick"].append(z1 - z0)
        for b in C.BANDS:
            res[f"band{b}"].append(bands[b])
        res["img"].append(imgs)
        res["rel4"].append(r4)
        res["seconds"].append(time.time() - ti)
        print(f"  {i:4d}  thickness {(z1 - z0) / 10:5.1f} nm  one stamp, error / shot noise: "
              + "  ".join(f"{b} {bands[b][0]:.2e}" for b in C.BANDS) + f"  {time.time() - ti:.1f} s", flush=True)
        np.savez(C.OUT / f"{name}.npz", stamps=np.array(args.stamps), P_count=P_count, zlp=I, q=q,
                 **{k: np.array(v) for k, v in res.items()})
    summ = dict(target=T0.name, n=n, box=box, dx=dx, n_orient=len(res["thick"]), P_count=P_count, zlp=I,
                zlp_source=src, device=str(args.device), wall_s=time.time() - t0, stamps=args.stamps,
                gpu_peak_GB=(torch.cuda.max_memory_allocated() / 1e9 if str(args.device).startswith("cuda") else None),
                thickness_nm=dict(min=float(np.min(res["thick"])) / 10, max=float(np.max(res["thick"])) / 10))
    (C.OUT / f"{name}.json").write_text(json.dumps(summ, indent=1))
    print(json.dumps(summ, indent=1), flush=True)


if __name__ == "__main__":
    main()
