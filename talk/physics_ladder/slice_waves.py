"""Exit waves of the 64 Å stand-in column for several slice thicknesses (GPU: a few minutes; CPU: about 10).

    # on mallard, corrected water (queue ticket 8):
    ICE_CWD=$B/repo_mip/forward ICE_TICKET=8 $B/submit.sh slice_thick_mip bash -c \
      "export ICEFWD_BONDING=all PYTHONPATH=$B/repo_mip/forward:\$PYTHONPATH; \
       python -W ignore $B/repo/talk/physics_ladder/slice_waves.py --tag mip"

Same scene and settings as forward/scripts/slice_convergence.py (64 Å column of water with
ubiquitin at the mid-plane, 0.25 Å pixels, multislice with the band-limit absorptive term),
but it keeps the exit-wave Fourier coefficients with |q| <= 0.75 1/Å, in the format of
forward/scripts/pixel_study.py, so fig_convergence_slide.py can form images and measure
errors inside the resolution bands. Writes $ICECORE_DATA/talk/physics_ladder/slice_<tag>_dz*.npz.

Every half-thickness and the slab must be a whole number of slices, so with slices up to 160 Å the
lamellae are 32, 64, 96, 192, 384 and 800 nm (multiples of 320 Å) and the slab is 160 Å. Slices go
past 40 Å because 40 Å slices still stay well under 10% of the shot noise of one tilt.
The meta field records the thicknesses, the bonding mode (ICEFWD_BONDING) and the icefwd path.
The older files slice_dz*.npz (CPU, isolated-atom water, 25 to 800 nm, slices up to 5 Å) are kept.
"""
import argparse
import json
import os
import time
import warnings
from pathlib import Path

import numpy as np

import icefwd
from icefwd import potential
from icefwd.ladder import LadderConfig, run_lamellae
from icefwd.standin import Solute, StandinScene

warnings.filterwarnings("ignore", message="An output with one or more elements was resized")
ap = argparse.ArgumentParser()
ap.add_argument("--dz", type=float, nargs="+", default=[0.625, 1.25, 2.5, 5.0, 10.0, 20.0, 40.0, 80.0, 160.0])
ap.add_argument("--tag", default="mip")
ap.add_argument("--device", default=None, help="default: $ICEFWD_DEVICE or the icefwd default")
args = ap.parse_args()

OUT = Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore")) / "talk/physics_ladder"
OUT.mkdir(parents=True, exist_ok=True)
L, n, Q_KEEP = 64.0, 256, 0.75
TH = (320.0, 640.0, 960.0, 1920.0, 3840.0, 8000.0)
SLAB = 160.0
k = np.fft.fftfreq(n, d=L / n)
kk = np.sqrt(k[:, None] ** 2 + k[None, :] ** 2)
m = kk <= Q_KEEP
ix, iy = np.nonzero(m)
hx, hy = np.round(k[ix] * L).astype(int), np.round(k[iy] * L).astype(int)
order = np.lexsort((hy, hx))
sc = StandinScene(footprint=L, z_extent=8000.0, water_seed=0,
                  solutes=[Solute("ubiquitin", (L / 2, L / 2, 4000.0))])
print("icefwd", list(icefwd.__path__), "bonding", potential.BONDING_MODE, flush=True)
for dz in args.dz:
    t0 = time.time()
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=TH, slice_A=dz, inelastic=None, waves=("ms",),
                       species=(1, 6, 7, 8, 16), slab_A=SLAB, **({"device": args.device} if args.device else {}))
    r = run_lamellae(sc, cfg, progress=False)
    out = {}
    for i, t in enumerate(TH):
        psi = r["exit_waves"]["ms"][i].numpy()
        out[f"c_{int(t)}"] = (np.fft.fft2(psi)[m] / n ** 2)[order]
    meta = {"L": L, "n": n, "dz": dz, "thicknesses": TH, "slab": SLAB, "bonding": potential.BONDING_MODE,
            "icefwd": list(icefwd.__path__)}
    np.savez(OUT / f"slice_{args.tag}_dz{dz:g}.npz", hx=hx[order], hy=hy[order], wall=time.time() - t0,
             meta=json.dumps(meta), **out)
    print("dz", dz, "wall", round(time.time() - t0, 1), flush=True)
