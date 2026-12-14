"""Sum over illumination angles with enough nodes for 20 to 100 urad, on one saved exit wave.

    python spatial_sum.py --t 2000 --alpha 0.05 [--nodes 15]

effects.py sums 3 x 3 Gauss-Hermite nodes, which is converged at the measured 2 urad but not at 3 A for the angles
simulators use: at 100 urad the 3 A error is 0.15 with 3 x 3 and 0.53 with 15 x 15 or 19 x 19 (check_spatial_nodes.py).
This script repeats spatial_exact (same Imager, same optics) with n x n nodes and adds the result to
spatial_t<t>.json in $ICECORE_DATA/talk/beam_detection/effects: band values (error power / shot noise power of one
tilt) and the ring-averaged error spectrum. One (t, alpha) per call keeps each run under a minute.
"""
from __future__ import annotations

import argparse
import json
import time

import numpy as np

import common as cm
from effects import Imager, gauss_hermite


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=int, required=True)
    ap.add_argument("--alpha", type=float, required=True, help="illumination semi-angle, mrad (1/e)")
    ap.add_argument("--nodes", type=int, default=15)
    a = ap.parse_args()
    t0 = time.perf_counter()
    f = np.load(cm.CACHE / "waves" / f"cell1000s_rowc_seed1_t{a.t}.npz")
    im = Imager(f["spec"], float(f["extent"]), float(f["lam"]))
    I0 = im.intensity(im.H())
    C0 = im.contrast_spec(I0)
    pc = 1.0 / (cm.DOSE_PER_TILT * I0.mean())
    x, w = gauss_hermite(a.nodes)
    a_rad = a.alpha * 1e-3
    I = np.zeros_like(I0)
    for xi, wi in zip(x, w):
        for yj, wj in zip(x, w):
            I += wi * wj * im.intensity(im.H(kx=a_rad * xi / im.lam, ky=a_rad * yj / im.lam))
    pe = im.psd(im.contrast_spec(I) - C0)
    out = cm.CACHE / "effects" / f"spatial_t{a.t}.json"
    res = json.loads(out.read_text()) if out.exists() else {"thickness_A": a.t, "P_count": pc,
                                                            "q": im.centers.tolist(), "runs": {}}
    res["runs"][f"{a.alpha:g}"] = {"nodes": f"{a.nodes}x{a.nodes}", "err": {b: im.band(pe, b) for b in cm.BANDS},
                                   "radial_err": pe.tolist()}
    out.write_text(json.dumps(res))
    print(f"t={a.t} alpha {a.alpha * 1e3:g} urad {a.nodes}x{a.nodes}: " +
          "  ".join(f"{b} {im.band(pe, b) / pc:.3g}" for b in cm.BANDS) + f"  ({time.perf_counter() - t0:.1f} s)")


if __name__ == "__main__":
    main()
