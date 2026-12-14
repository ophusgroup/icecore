"""Time per 2.5 A slice at a given footprint vs pixel size (potential + transmission + one wave step).

    python scripts/slice_cost.py --footprint 1024 --pixels 0.5 0.25 0.125 0.0625
"""
import argparse
import json
import time
import warnings

import numpy as np
import torch

from icefwd import physics as ph
from icefwd.paths import RUNS
from icefwd.potential import Grid, SliceBuilder, device_memory, empty_cache, sync

warnings.filterwarnings("ignore", message="An output with one or more elements was resized")

ap = argparse.ArgumentParser()
ap.add_argument("--footprint", type=float, default=1024.0)
ap.add_argument("--pixels", type=float, nargs="+", default=[0.5, 0.25, 0.125, 0.0625])
ap.add_argument("--reps", type=int, default=10)
args = ap.parse_args()
F = args.footprint
rng = np.random.default_rng(0)
nmol = int(ph.water_number_density(0.94) * F * F * 2.5)
xy = rng.uniform(0, F, size=(3 * nmol, 2)).astype(np.float32)
Z = np.tile(np.array([8, 1, 1], np.uint8), nmol)
rows = []
for dx in args.pixels:
    n = int(round(F / dx))
    g = Grid(n, F)
    sb = SliceBuilder(g, 300e3, species=(1, 8), bandlimit_absorption=True)
    lam = ph.wavelength(300e3)
    prop = g.tensor(np.exp(-1j * np.pi * lam * g.q_full ** 2 * 2.5) * g.antialias(g.q_full), dtype=torch.complex64)
    psi = torch.ones((n, n), dtype=torch.complex64, device=g.device)
    t = {"potential": 0.0, "transmission": 0.0, "wave_step": 0.0}
    for r in range(args.reps + 1):
        sync(g.device); t0 = time.perf_counter()
        spec = sb.spectra(xy, Z)
        sync(g.device); t1 = time.perf_counter()
        tr = sb.transmission(spec)
        sync(g.device); t2 = time.perf_counter()
        psi = torch.fft.ifft2(torch.fft.fft2(psi * tr) * prop)
        sync(g.device); t3 = time.perf_counter()
        if r:
            t["potential"] += (t1 - t0) / args.reps
            t["transmission"] += (t2 - t1) / args.reps
            t["wave_step"] += (t3 - t2) / args.reps
    row = dict(pixel=dx, n=n, atoms_per_slice=len(Z), **{k: v * 1e3 for k, v in t.items()},
               atoms_per_s=len(Z) / t["potential"], device_GB=device_memory(g.device) / 1e9)
    rows.append(row)
    print(json.dumps({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()}), flush=True)
    del sb, prop, psi, spec, tr
    empty_cache(g.device)
(RUNS / f"slice_cost_F{int(F)}.json").write_text(json.dumps(rows, indent=1))
