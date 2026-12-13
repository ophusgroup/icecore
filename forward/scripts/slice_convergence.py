"""Multislice slice-thickness convergence on the 64 A stand-in column (0.25 A pixels).

    python scripts/slice_convergence.py

Runs the nested lamellae with slices of 0.625, 1.25, 2.5 and 5 A and reports, per
thickness, the relative error of the multislice contrast image (10 mrad, 3 um underfocus)
against the 0.625 A run, and the change of the intensity inside the aperture.
"""
import json
import warnings

import numpy as np

from icefwd.ladder import LadderConfig, images, run_lamellae
from icefwd.optics import Optics
from icefwd.paths import RUNS
from icefwd.standin import Solute, StandinScene

warnings.filterwarnings("ignore", message="An output with one or more elements was resized")
L, n = 64.0, 256
TH = (250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0)
sc = StandinScene(footprint=L, z_extent=8000.0, water_seed=0,
                  solutes=[Solute("ubiquitin", (L / 2, L / 2, 4000.0))])
res = {}
for dz in (0.625, 1.25, 2.5, 5.0):
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=TH, slice_A=dz, inelastic=None,
                       waves=("ms",), species=(1, 6, 7, 8, 16), slab_A=50.0)
    r = run_lamellae(sc, cfg, progress=False)
    im = images(r, Optics(), rungs=(4,))
    res[dz] = {t: im[(4, t)].numpy() for t in TH}
    print("dz", dz, "wall", round(r["wall"], 1), flush=True)
out = {}
ref = res[0.625]
for dz in (1.25, 2.5, 5.0):
    e, dI = [], []
    for t in TH:
        a, b = res[dz][t], ref[t]
        ca, cb = a / a.mean() - 1, b / b.mean() - 1
        e.append(100 * np.linalg.norm(ca - cb) / np.linalg.norm(cb))
        dI.append(100 * (a.mean() / b.mean() - 1))
    out[dz] = dict(image_err_pct=e, mean_change_pct=dI)
    print(f"dz {dz}: image err % {np.round(e, 2)}  mean change % {np.round(dI, 3)}")
(RUNS / "slice_convergence.json").write_text(json.dumps({str(k): v for k, v in out.items()}, indent=1, default=float))
