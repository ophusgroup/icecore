"""How much the water bonding correction (mean inner potential 4.22 V instead of 4.59 V at
0.94 g/cm3) moves the benchmark numbers, on thin lamellae of the cell scene.

    python scripts/mip_effect.py --scene-root <snapshot> [--thick 250 500 1000] [--n 4096]

Row (c) (atomic proteins in atomic water), one water seed, all five rungs, run twice on the same
atoms: water at isolated atoms (bonding off) and with the default correction (potential.BONDING).
For each thickness it reports
  transmission   mean intensity of rungs 4 and 5, and its change
  signal         power of the rung-5 contrast image in each band (solute contrast against the
                 water, the solvent noise, the rest of the cell), on / off
  change         power of the difference of the rung-5 contrast images, on minus off, over the
                 shot noise power of one tilt (3 e/A^2 by default)
  ladder         error power of rungs 1 to 4 against rung 5 in each band, on / off
Writes runs/mip_effect/mip_effect.json.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np

from icefwd import metrics as M
from icefwd.ladder import LadderConfig, images, run_lamellae
from icefwd.optics import Optics
from icefwd.paths import RUNS
from icefwd.potential import InelasticModel, default_device
from icefwd.realscene import RealScene

OUT = RUNS / "mip_effect"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="cell1000")
    ap.add_argument("--scene-root", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--thick", type=float, nargs="+", default=[250.0, 500.0, 1000.0])
    ap.add_argument("--n", type=int, default=4096)
    ap.add_argument("--dose", type=float, default=3.0)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    sc = RealScene(args.scene, args.seed, root=args.scene_root)
    F = sc.footprint
    th = sorted(args.thick)
    optics = Optics()
    ims, wall = {}, {}
    for name, bonding in (("off", {}), ("on", None)):
        cfg = LadderConfig(n=args.n, extent=F, thicknesses_A=tuple(th), inelastic=InelasticModel(), bonding=bonding)
        t0 = time.time()
        res = run_lamellae(sc, cfg, progress=False)
        im = images(res, optics, device=default_device())
        ims[name] = {k: v.cpu().numpy().astype(np.float64) for k, v in im.items()}
        wall[name] = time.time() - t0
        del res, im
        print(f"bonding {name}: {wall[name]:.0f} s", flush=True)
    dx = F / args.n
    idx, qc, _ = M.ring_bins(args.n, dx, nbins=300, q_max=max(hi for _, hi in M.BANDS.values()) * 1.05)
    nb = len(qc)

    def band_powers(c):
        p = M.radial_psd(c, dx, idx, nb)
        return {b: float(M.band_mean(p, qc, lo, hi)) for b, (lo, hi) in M.BANDS.items()}

    rows = []
    for t in th:
        con = {k: {r: ims[k][(r, t)] / ims[k][(r, t)].mean() - 1 for r in range(1, 6)} for k in ims}
        I5 = float(ims["on"][(5, t)].mean())
        shot = 1.0 / (args.dose * I5)
        row = dict(thickness_nm=t / 10,
                   mean_I4={k: float(ims[k][(4, t)].mean()) for k in ims},
                   mean_I5={k: float(ims[k][(5, t)].mean()) for k in ims},
                   shot_noise_power=shot,
                   signal_r5={k: band_powers(con[k][5]) for k in ims},
                   change_r5_over_shot={b: v / shot for b, v in band_powers(con["on"][5] - con["off"][5]).items()},
                   ladder_error={k: {r: band_powers(con[k][r] - con[k][5]) for r in range(1, 5)} for k in ims})
        rows.append(row)
    out = dict(scene=args.scene, seed=args.seed, n=args.n, pixel=dx, dose=args.dose, bands=M.BANDS,
               bonding_on="potential.BONDING (water 0.079, 0.42/A)", wall_s=wall, rows=rows)
    (OUT / "mip_effect.json").write_text(json.dumps(out, indent=1))
    for r in rows:
        d4 = 100 * (r["mean_I4"]["on"] / r["mean_I4"]["off"] - 1)
        d5 = 100 * (r["mean_I5"]["on"] / r["mean_I5"]["off"] - 1)
        sig = {b: round(r["signal_r5"]["on"][b] / r["signal_r5"]["off"][b], 3) for b in M.BANDS}
        ch = {b: float(f"{v:.2g}") for b, v in r["change_r5_over_shot"].items()}
        lad = {rr: {b: round(r["ladder_error"]["on"][rr][b] / r["ladder_error"]["off"][rr][b], 3) for b in M.BANDS}
               for rr in range(1, 5)}
        print(f"{r['thickness_nm']:g} nm: transmission r4 {d4:+.2f}%, r5 {d5:+.2f}%; signal power on/off {sig}; "
              f"change / shot {ch}; ladder error on/off {lad}", flush=True)


if __name__ == "__main__":
    main()
