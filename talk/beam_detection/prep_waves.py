"""Crop saved exit waves to the objective aperture region, referenced to the lamella mid-plane.

    python prep_waves.py --run <forward run seed folder> --index 0 1 2 [--crop 2048]

Reads `exit_waves.npz` of one forward run (keys ms_<i>, ms_in_<i>, n x n, unit incident wave, stored at
the bottom face of lamella i), propagates each wave back by t/2 to the mid-plane as icefwd.ladder.images
does, and keeps the centred crop x crop of its spectrum. With crop = n/2 the crop holds every frequency
up to 2 x 10 mrad, so the intensity of an aperture-limited wave is exact on the crop grid (no aliasing).

Writes, per thickness, `<out>/<tag>_t<thickness>.npz` with
    spec    complex64 crop x crop spectrum of the rung 5 (absorptive multislice) wave (numpy fft order, scaled so that
            ifft2 on the crop grid gives the wave itself)
    extent, thickness, lam, dx_crop
    I_total_ms, I_ap_ms, I_total_ms_in, I_ap_ms_in   mean intensity of rung 4 and rung 5, all and
            inside the 10 mrad aperture
CPU only (numpy/scipy). A 4096^2 wave takes a few seconds.
"""
from __future__ import annotations

import argparse
import json
import math
import time
import zipfile
from pathlib import Path

import numpy as np
import scipy.fft as sfft

from common import CACHE, FORWARD_RUNS, APERTURE_MRAD, wavelength


def load_member(npz_path: Path, key: str) -> np.ndarray:
    with zipfile.ZipFile(npz_path) as z, z.open(key + ".npy") as f:
        return np.lib.format.read_array(f)


def crop_index(n: int, m: int) -> np.ndarray:
    return np.r_[0:m // 2, n - m // 2:n]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, default=FORWARD_RUNS / "cell1000s_rowc" / "seed1")
    ap.add_argument("--index", type=int, nargs="+", default=[2, 4])
    ap.add_argument("--crop", type=int, default=2048)
    ap.add_argument("--out", type=Path, default=CACHE / "waves")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)

    summ = json.loads((a.run / "summary.json").read_text())
    n, extent = summ["n"], summ["extent"]
    energy = summ.get("cfg", {}).get("energy_ev", 300e3) or 300e3
    lam = wavelength(energy)
    q = sfft.fftfreq(n, d=extent / n)
    q2 = q[:, None] ** 2 + q[None, :] ** 2
    q_ap = APERTURE_MRAD * 1e-3 / lam
    inside = q2 < q_ap ** 2
    ci = crop_index(n, a.crop)
    tag = a.run.parent.name + "_" + a.run.name
    for i in a.index:
        t = summ["thicknesses"][i]
        t0 = time.perf_counter()
        stats = {}
        for key in ("ms", "ms_in"):
            psi = load_member(a.run / "exit_waves.npz", f"{key}_{i}")
            F = sfft.fft2(psi, workers=a.workers)
            del psi
            p = np.abs(F) ** 2 / float(n) ** 4          # Parseval: mean |psi|^2 = sum |F|^2 / n^4
            stats[f"I_total_{key}"] = float(p.sum())
            stats[f"I_ap_{key}"] = float(p[inside].sum())
            if key == "ms_in":
                back = np.exp(1j * math.pi * lam * q2 * (t / 2.0))   # exit face -> mid-plane
                spec = (F[np.ix_(ci, ci)] * back[np.ix_(ci, ci)]).astype(np.complex64)
                spec *= (a.crop / n) ** 2
            del F, p
        out = a.out / f"{tag}_t{int(t)}.npz"
        np.savez(out, spec=spec, extent=extent, thickness=t, lam=lam, dx_crop=extent / a.crop,
                 source=str(a.run), **stats)
        print(f"t={t:.0f} A  {time.perf_counter() - t0:.1f} s  " +
              "  ".join(f"{k}={v:.4f}" for k, v in stats.items()), flush=True)


if __name__ == "__main__":
    main()
