"""Clean compute cost of rung 4 for one lamella of the cell scene: explicit hydrogens against united
atoms, split by stage.

    python scripts/h_cost.py --scene-root <snapshot> [--thick 1000] [--n 4096]

One lamella of thickness --thick (A) about the mid-plane, all of the scene (macromolecules, lipids
and atomic water), multislice with 2.5 A slices and the band-limit absorptive term, run twice:
  explicit      every hydrogen is an atom (the benchmark's rung 4)
  united atom   no hydrogen atoms (scripts/hydrogen_study.py: water is one scatterer at its oxygen,
                bonded hydrogens add to their heavy atom)
Each slice is timed by stage with device syncs: scene streaming (CPU: reading or making the atoms),
potential (binning + FFT + kernels), transmission, propagation. The first --warm slices of each
pass are not counted. Run it with nothing else on the GPU. Writes runs/h_cost/h_cost_t<A>.json.
"""
from __future__ import annotations

import argparse
import json
import math
import time

import numpy as np
import torch

from icefwd import physics as ph
from icefwd.ladder import LadderConfig
from icefwd.paths import RUNS
from icefwd.potential import BONDED_H, WATER_UA, Grid, SliceBuilder, empty_cache, sync, water_codes
from icefwd.realscene import RealScene
from hydrogen_study import ua_atoms

OUT = RUNS / "h_cost"


def one_pass(sc, mode, t, n, dz, warm, z_mid=4000.0):
    g = Grid(n, sc.footprint)
    dev = g.device
    lam = ph.wavelength(300e3)
    species = sorted(set(LadderConfig.species) | {WATER_UA, BONDED_H} | {BONDED_H + z for z in (6, 7, 8, 15, 16)})
    sb = SliceBuilder(g, 300e3, species, True, None)
    prop = g.tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * dz) * g.antialias(g.q_full), dtype=torch.complex64)
    psi = torch.ones((n, n), dtype=torch.complex64, device=dev)
    z0, z1 = z_mid - t / 2, z_mid + t / 2
    ua = mode == "united atom"
    hkw = dict(hydrogens=False, attached_h=True) if ua else {}
    wat = sc.sc.iter_slabs(z0, z1, dz, solutes=False, water=True, water_seed=sc.water_seed, **hkw)
    sol = sc.sc.iter_slabs(z0, z1, dz, solutes=True, water=False, water_seed=sc.water_seed, **hkw)
    T = dict(streaming=0.0, potential=0.0, transmission=0.0, propagation=0.0)
    atoms, counted, s = 0, 0, 0
    while True:
        ts = time.perf_counter()
        try:
            w, m = next(wat), next(sol)
        except StopIteration:
            break
        if ua:
            xw, cw, _ = ua_atoms(w[2], w[3], w[4], True)
            xs, cs, ws = ua_atoms(m[2], m[3], m[4], False)
            xy = np.concatenate([xw, xs])
            code = np.concatenate([cw, cs])
            wt = np.concatenate([np.ones(len(cw), np.float32), ws])
            nat = len(w[3]) + len(m[3])
        else:
            xy = np.concatenate([w[2][:, :2], m[2][:, :2]])
            code = np.concatenate([water_codes(w[3]), m[3]]).astype(np.int64)
            wt = None
            nat = len(code)
        sync(dev)
        t0 = time.perf_counter()
        spec = sb.spectra(xy, code, weights=wt)
        sync(dev)
        t1 = time.perf_counter()
        tr = sb.transmission(spec)
        sync(dev)
        t2 = time.perf_counter()
        psi = torch.fft.ifft2(torch.fft.fft2(psi * tr) * prop)
        sync(dev)
        t3 = time.perf_counter()
        if s >= warm:
            T["streaming"] += t0 - ts
            T["potential"] += t1 - t0
            T["transmission"] += t2 - t1
            T["propagation"] += t3 - t2
            atoms += nat
            counted += 1
        s += 1
    del sb, prop, psi
    empty_cache(dev)
    per = {k: v / counted for k, v in T.items()}
    return dict(mode=mode, slices=s, counted=counted, atoms_per_slice=atoms / counted,
                per_slice_s=per, total_s_all_slices={k: v * s for k, v in per.items()},
                device=str(dev))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="cell1000")
    ap.add_argument("--scene-root", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--thick", type=float, default=1000.0)
    ap.add_argument("--n", type=int, default=4096)
    ap.add_argument("--dz", type=float, default=2.5)
    ap.add_argument("--warm", type=int, default=4)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sc = RealScene(args.scene, args.seed, water_cache=False, root=args.scene_root)
    rows = []
    for mode in ("explicit", "united atom"):
        r = one_pass(sc, mode, args.thick, args.n, args.dz, args.warm)
        rows.append(r)
        print(json.dumps({k: (({kk: round(vv, 4) for kk, vv in v.items()} if isinstance(v, dict) else v))
                          for k, v in r.items()}), flush=True)
    gpu = {r["mode"]: sum(v for k, v in r["per_slice_s"].items() if k != "streaming") for r in rows}
    out = dict(scene=args.scene, seed=args.seed, thickness_A=args.thick, n=args.n, pixel=sc.footprint / args.n,
               slice_A=args.dz, rows=rows,
               gpu_ratio_explicit_over_ua=gpu["explicit"] / gpu["united atom"])
    f = OUT / f"h_cost_t{int(args.thick)}.json"
    f.write_text(json.dumps(out, indent=1))
    print(f"GPU work per slice: explicit {gpu['explicit']:.4f} s, united atom {gpu['united atom']:.4f} s, "
          f"ratio {out['gpu_ratio_explicit_over_ua']:.3f}; wrote {f}", flush=True)


if __name__ == "__main__":
    main()
