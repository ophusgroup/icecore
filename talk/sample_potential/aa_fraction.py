"""Anti-aliasing fraction test: keep f = 2/3 or f = 0.95 of the Nyquist frequency at the same theta_max.

    python aa_fraction.py --scene-root <snapshot> --ref cell1000mip_rowc --n 2880 --f 0.948 --out <folder>

theta_max = f lambda / (2 dx), so at a fixed theta_max a larger f allows larger pixels (dx = f L / n)
and fewer of them. The price is aliasing: the transmission function times the wave holds frequencies
up to 2 f of Nyquist, and with f > 2/3 part of that folds back into the kept band.

One process per (n, f). Same lamellae and stages as the ladder's rung 4 (cell1000, seed 1, multislice,
2.5 A slices, band-limit absorptive term at the grid's own cutoff, no add-back), thicknesses 25 to
200 nm. Rung-4 contrast is compared with the reference rung 4 (0.244 A, f = 2/3; Fourier-cropped to
n) in the resolution bands of icefwd.metrics. Writes <out>/aa_<n>_f<f>.json with the band error
power, the reference mean zero-loss intensity (for the shot noise of one tilt) and GPU stage times.
The anti-aliasing cutoff is set by patching icefwd.potential.Grid in this process only.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import time
from pathlib import Path

import numpy as np

import icefwd.potential as P
from icefwd import metrics as M
from icefwd.ladder import LadderConfig, images, run_lamellae
from icefwd.optics import Optics
from icefwd.paths import RUNS
from icefwd.potential import BONDING_MODE, default_device, sync
from icefwd.realscene import RealScene

FRAC = 2.0 / 3.0
_post = P.Grid.__post_init__


def _post_f(self):
    _post(self)
    self.aa_cutoff = FRAC / (2.0 * self.dx)


P.Grid.__post_init__ = _post_f


def fourier_crop(img, m):
    n = img.shape[0]
    F = np.fft.fftshift(np.fft.fft2(img))
    c = n // 2
    Fc = F[c - m // 2:c + m // 2, c - m // 2:c + m // 2]
    return np.real(np.fft.ifft2(np.fft.ifftshift(Fc))) * (m * m) / (n * n)


def main():
    global FRAC
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="cell1000")
    ap.add_argument("--scene-root", required=True)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--ref", required=True)
    ap.add_argument("--n", type=int, required=True)
    ap.add_argument("--f", type=float, required=True, help="fraction of Nyquist kept")
    ap.add_argument("--thick-nm", type=float, nargs="+", default=[25, 50, 100, 200])
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    FRAC = args.f
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    dev = default_device()
    ref_root = RUNS / args.ref
    A = dict(np.load(ref_root / "analysis.npz"))
    th = [10.0 * t for t in args.thick_nm]

    sc = RealScene(args.scene, args.seed, root=args.scene_root)
    cfg = LadderConfig(n=args.n, extent=sc.footprint, bandlimit_absorption=True, inelastic=None, waves=("ms",),
                       projections=False, thicknesses_A=tuple(th))
    res = run_lamellae(sc, cfg, progress=False)
    tm = {k: float(v) for k, v in res["timings"].items()}
    t1 = time.perf_counter()
    im = images(res, Optics(), device=dev, rungs=(4,))
    sync(dev)
    images_s = time.perf_counter() - t1
    n, dx = args.n, sc.footprint / args.n
    g = P.Grid(n, sc.footprint, device="cpu")
    idx, qc, _ = M.ring_bins(n, dx, nbins=250, q_max=min(0.5 / dx, 1 / 2.4 * 1.05))
    nb = len(qc)
    rows = dict(mean_ratio=[], mean_I4_ref=[], mean_I5_ref=[], band={b: [] for b in M.BANDS},
                band_ref_signal={b: [] for b in M.BANDS})
    for t in th:
        I = im[(4, t)].cpu().numpy()
        c = I / I.mean() - 1
        ref = fourier_crop(np.load(ref_root / "images" / f"r4_t{int(t)}.npy"), n)
        psd = M.radial_psd(c - ref, dx, idx, nb)
        psd_ref = M.radial_psd(ref, dx, idx, nb)
        rows["mean_ratio"].append(float(I.mean() / float(A[f"mean_I4_{int(t)}"])))
        rows["mean_I4_ref"].append(float(A[f"mean_I4_{int(t)}"]))
        rows["mean_I5_ref"].append(float(A[f"mean_I5_{int(t)}"]))
        for b, (lo, hi) in M.BANDS.items():
            rows["band"][b].append(float(M.band_mean(psd, qc, lo, hi)))
            rows["band_ref_signal"][b].append(float(M.band_mean(psd_ref, qc, lo, hi)))
    forward_s = sum(v for k, v in tm.items() if k != "scene_bin")
    try:
        apps = subprocess.run(["nvidia-smi", "--query-compute-apps=pid,used_memory", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=20).stdout.strip().splitlines()
    except Exception as e:                                  # noqa: BLE001
        apps = [str(e)]
    rec = dict(n=n, f=args.f, dx=dx, aa_cutoff=g.aa_cutoff, q_cut=float(g.aa_cutoff - 0.5 * g.aa_taper),
               theta_max_mrad=1e3 * 0.019687 * g.aa_cutoff, thickness_nm=args.thick_nm, ref=args.ref,
               bonding=BONDING_MODE, stages_s=tm, forward_s=forward_s, images_s=images_s,
               peak_device_GB=res["peak_device_bytes"] / 1e9, device=str(dev), gpu_apps_after=apps,
               when=time.strftime("%Y-%m-%d %H:%M:%S"), **rows)
    name = f"aa_{n}_f{args.f:.3f}.json"
    (out / name).write_text(json.dumps(rec, indent=1))
    print(f"n = {n} f = {args.f:.3f} dx {dx:.3f} A theta_max {rec['theta_max_mrad']:.1f} mrad: "
          f"forward {forward_s:.1f} s; 20/7/3 A error at {args.thick_nm[-1]:.0f} nm: "
          + ", ".join(f"{rows['band'][b][-1]:.3g}" for b in M.BANDS), flush=True)


if __name__ == "__main__":
    main()
