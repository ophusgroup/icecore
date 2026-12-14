"""Check the 3 x 3 Gauss-Hermite sum over illumination angles against finer node grids, on the saved 200 nm wave.

    python check_spatial_nodes.py [--alphas 0.002 0.02 0.05] [--nodes 3 5 7]

Same imaging as effects.py (Imager, spatial_exact): reports the error power over the shot noise power of one tilt
in the 20, 7 and 3 A bands for each node count, so a value that moves with the node count is not converged.
"""
from __future__ import annotations

import argparse
import time

import numpy as np

import common as cm
from effects import Imager, gauss_hermite


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=int, default=2000)
    ap.add_argument("--alphas", type=float, nargs="+", default=[0.002, 0.02, 0.05])
    ap.add_argument("--nodes", type=int, nargs="+", default=[3, 5, 7])
    a = ap.parse_args()
    f = np.load(cm.CACHE / "waves" / f"cell1000s_rowc_seed1_t{a.t}.npz")
    im = Imager(f["spec"], float(f["extent"]), float(f["lam"]))
    I0 = im.intensity(im.H())
    C0 = im.contrast_spec(I0)
    pc = 1.0 / (cm.DOSE_PER_TILT * I0.mean())
    for alpha in a.alphas:
        for n in a.nodes:
            t0 = time.perf_counter()
            x, w = gauss_hermite(n)
            a_rad = alpha * 1e-3
            I = np.zeros_like(I0)
            for xi, wi in zip(x, w):
                for yj, wj in zip(x, w):
                    I += wi * wj * im.intensity(im.H(kx=a_rad * xi / im.lam, ky=a_rad * yj / im.lam))
            pe = im.psd(im.contrast_spec(I) - C0)
            print(f"alpha {alpha * 1e3:5.0f} urad  {n}x{n}  " +
                  "  ".join(f"{b} {im.band(pe, b) / pc:.3g}" for b in cm.BANDS) +
                  f"  ({time.perf_counter() - t0:.1f} s)", flush=True)


if __name__ == "__main__":
    main()
