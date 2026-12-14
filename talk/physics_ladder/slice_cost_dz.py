"""Time per slice against slice thickness, 1024 Å field at 0.25 Å pixels (4096²), water at 0.94 g/cm³.

    python slice_cost_dz.py [--footprint 1024] [--pixel 0.25] [--dz 0.625 ... 40] [--pixels 1 0.5 ... 0.0625]

As forward/scripts/slice_cost.py (potential + transmission + one wave step, averaged over --reps),
but the slice thickness varies: a slice of thickness dz holds water_number_density × F² × dz molecules,
so the potential cost grows with dz while transmission and the wave step do not. The cost of an
800 nm lamella is (8000 / dz) × (time per slice). Then the same at 2.5 Å slices for each of --pixels,
so both panels of the convergence slide quote one GPU. Run it on a GPU no one else is using; the slide
quotes these times. Writes $ICECORE_DATA/talk/physics_ladder/slice_cost_dz_F<F>.json after every row
(rows have kind "dz" or "pixel").
"""
import argparse
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np
import torch

from icefwd import physics as ph
from icefwd import potential
from icefwd.potential import Grid, SliceBuilder, device_memory, empty_cache, sync

warnings.filterwarnings("ignore", message="An output with one or more elements was resized")
ap = argparse.ArgumentParser()
ap.add_argument("--footprint", type=float, default=1024.0)
ap.add_argument("--pixel", type=float, default=0.25)
ap.add_argument("--dz", type=float, nargs="+", default=[0.625, 1.25, 2.5, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0])
ap.add_argument("--pixels", type=float, nargs="+", default=[1.0, 0.5, 0.25, 0.125, 0.0625])
ap.add_argument("--reps", type=int, default=10)
args = ap.parse_args()
OUT = Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore")) / "talk/physics_ladder"
F = args.footprint
lam = ph.wavelength(300e3)
rows = []
OUT.mkdir(parents=True, exist_ok=True)


def time_slice(dx, dz, kind):
    n = int(round(F / dx))
    g = Grid(n, F)
    sb = SliceBuilder(g, 300e3, species=(1, 8), bandlimit_absorption=True)
    rng = np.random.default_rng(0)
    nmol = int(ph.water_number_density(0.94) * F * F * dz)
    xy = rng.uniform(0, F, size=(3 * nmol, 2)).astype(np.float32)
    Z = np.tile(np.array([8, 1, 1], np.uint8), nmol)
    prop = g.tensor(np.exp(-1j * np.pi * lam * g.q_full ** 2 * dz) * g.antialias(g.q_full), dtype=torch.complex64)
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
    per = sum(t.values())
    row = dict(kind=kind, dz=dz, pixel=dx, n=n, atoms_per_slice=len(Z), **{k: v * 1e3 for k, v in t.items()},
               ms_per_slice=per * 1e3, s_800nm=per * 8000 / dz, device=str(g.device),
               gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else "",
               device_GB=device_memory(g.device) / 1e9, bonding=potential.BONDING_MODE)
    rows.append(row)
    print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()}), flush=True)
    (OUT / f"slice_cost_dz_F{int(F)}.json").write_text(json.dumps(rows, indent=1))
    del sb, prop, psi, spec, tr
    empty_cache(g.device)


for kind, dx, dz in [("dz", args.pixel, z) for z in args.dz] + [("pixel", x, 2.5) for x in args.pixels]:
    try:
        time_slice(dx, dz, kind)
    except Exception as e:   # e.g. out of device memory: keep the other rows
        print(json.dumps({"kind": kind, "dz": dz, "pixel": dx, "error": repr(e)[:200]}), flush=True)
        empty_cache("cuda" if torch.cuda.is_available() else "cpu")
