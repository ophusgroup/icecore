"""Exit waves of the 64 Å stand-in column for several slice thicknesses (CPU, a few minutes).

    cd ~/repos/icecore/forward && ~/repos/tempest/.venv/bin/python ../talk/physics_ladder/slice_waves.py

Same scene and settings as forward/scripts/slice_convergence.py (64 Å column of water with
ubiquitin at the mid-plane, 0.25 Å pixels, multislice with the band-limit absorptive term),
but it keeps the exit-wave Fourier coefficients with |q| <= 0.75 1/Å, in the format of
forward/scripts/pixel_study.py, so fig_convergence_slide.py can form images and measure
errors inside the resolution bands. Writes $ICECORE_DATA/talk/physics_ladder/slice_dz*.npz.
"""
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np

from icefwd.ladder import LadderConfig, run_lamellae
from icefwd.standin import Solute, StandinScene

warnings.filterwarnings("ignore", message="An output with one or more elements was resized")
OUT = Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore")) / "talk/physics_ladder"
OUT.mkdir(parents=True, exist_ok=True)
L, n, Q_KEEP = 64.0, 256, 0.75
TH = (250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0)
k = np.fft.fftfreq(n, d=L / n)
kk = np.sqrt(k[:, None] ** 2 + k[None, :] ** 2)
m = kk <= Q_KEEP
ix, iy = np.nonzero(m)
hx, hy = np.round(k[ix] * L).astype(int), np.round(k[iy] * L).astype(int)
order = np.lexsort((hy, hx))
sc = StandinScene(footprint=L, z_extent=8000.0, water_seed=0,
                  solutes=[Solute("ubiquitin", (L / 2, L / 2, 4000.0))])
for dz in (0.625, 1.25, 2.5, 5.0):
    t0 = time.time()
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=TH, slice_A=dz, inelastic=None,
                       waves=("ms",), species=(1, 6, 7, 8, 16), slab_A=50.0, device="cpu")
    r = run_lamellae(sc, cfg, progress=False)
    out = {}
    for i, t in enumerate(TH):
        psi = r["exit_waves"]["ms"][i].numpy()
        out[f"c_{int(t)}"] = (np.fft.fft2(psi)[m] / n ** 2)[order]
    np.savez(OUT / f"slice_dz{dz:g}.npz", hx=hx[order], hy=hy[order], wall=time.time() - t0,
             meta=json.dumps({"L": L, "n": n, "dz": dz, "thicknesses": TH}), **out)
    print("dz", dz, "wall", round(time.time() - t0, 1), flush=True)
