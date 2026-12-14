"""What sets the time to build the potential of one molecule: the atom deposits or the FFTs.

    python timing_split.py [--target proteasome_20S --box 256 --n 1024 --repeat 3 --device cpu]

For each representation (all atoms with H, united atoms, residue beads) the slice spectra V and A of
every 2.5 A slice through the molecule alone are built twice, with the same icefwd SliceBuilder as
box_study.py:
  full   all deposits of the slice (what box_study.py times)
  ffts   one deposit per species present in the slice, so the same number of FFTs and almost no deposit
The difference is the cost of depositing the atoms. Best of --repeat runs. Writes timing_<target>.json.
"""
from __future__ import annotations

import argparse
import json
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="proteasome_20S")
    ap.add_argument("--box", type=float, default=256.0)
    ap.add_argument("--n", type=int, default=1024)
    ap.add_argument("--dz", type=float, default=2.5)
    ap.add_argument("--repeat", type=int, default=3)
    ap.add_argument("--device", default=C.DEVICE)
    ap.add_argument("--root", default=None)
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
    print("load average", out["load_avg"])
    f = C.OUT / f"timing_{args.target}.json"
    f.write_text(json.dumps(out, indent=1))
    print("wrote", f)


if __name__ == "__main__":
    main()
