"""Noise terms of one tilt image against lamella thickness, from saved ladder runs.

    python noise_terms.py <tag> [--seeds seed1 seed2] [--target target_seed1] [--rung 5]

Reads $ICECORE_DATA/forward/runs/<tag>/ (exit waves of two water seeds and a target-only run)
and writes $ICECORE_DATA/talk/noise/<tag>_terms.npz. No simulation is rerun.

All terms are power spectral densities (A^2) of contrast images c = I/<I> - 1 of the
energy-filtered image (rung 5, absorptive multislice: multislice plus an absorptive potential), so they compare
directly with each other and with the error spectra of the forward ladder:
  counting  1 / (D <I_zlp>)                 white, analytic, any dose D
  solvent   PSD((c_seedA - c_seedB) / sqrt2)  same solutes, new water
  cell      PSD(c_full - c_target_only)      rest of the cell (same water seed, so water cancels)
  target    signal of the reference target inside its window, from a cross spectrum
            (target-only seed A) x (target-only seed A + full seed B - full seed A), which
            removes the water and the rest of the cell in expectation
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "forward"))
from icefwd import metrics as M          # noqa: E402
from icefwd import physics as ph         # noqa: E402
from icefwd.optics import Optics         # noqa: E402

DATA = Path(os.environ.get("ICECORE_DATA", "~/data/icecore")).expanduser()
RUNS = DATA / "forward" / "runs"
OUT = DATA / "talk" / "noise"
TALK_DIR = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/noise")
BANDS = M.BANDS                           # 20A: 16-25 A, 4A: 3.2-5 A


def image(run: Path, k: int, t: float, optics: Optics, rung: int, n: int, dx: float):
    key = {4: "ms", 5: "ms_in"}[rung]
    with np.load(run / "exit_waves.npz") as ew:
        psi = ew[f"{key}_{k}"].astype(np.complex64)
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    lam = ph.wavelength(optics.energy_ev)
    back = np.exp(-1j * math.pi * lam * qq ** 2 * (-t / 2.0))      # defocus is at the mid-plane
    H = optics.transfer(qq, 1.0 / (n * dx))
    return np.abs(np.fft.ifft2(np.fft.fft2(psi) * back * H)) ** 2


def window(n, dx, x0, y0, r, edge=20.0):
    x = np.arange(n) * dx
    L = n * dx
    ddx = (x - x0 + L / 2) % L - L / 2
    ddy = (x - y0 + L / 2) % L - L / 2
    rr = np.sqrt(ddx[:, None] ** 2 + ddy[None, :] ** 2)
    return 0.5 * (1 + np.cos(np.pi * np.clip((rr - r) / edge, 0, 1)))


def window_cross(a, b, w, dx, idx, nb):
    """Cross spectrum per unit window area (A^2), ring averaged."""
    A = np.fft.fft2(w * (a - np.sum(w * a) / w.sum()))
    B = np.fft.fft2(w * (b - np.sum(w * b) / w.sum()))
    p = (A * np.conj(B)).real * dx * dx / np.sum(w ** 2)
    return M._ring_mean(p, idx, nb)[0]


def target_from_summary(s):
    man = s.get("manifest")
    if isinstance(man, str):
        import ast
        man = ast.literal_eval(man)
    pick = next((m for m in man if m.get("target")), None) or \
        next((m for m in man if m.get("role") == "reference"), man[0])
    c = pick["center"]
    return float(c[0]), float(c[1]), float(pick.get("radius", 120.0)), pick.get("name", "target")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--seeds", nargs=2, default=None)
    ap.add_argument("--target", default=None, help="target-only run folder (default target_<first seed>)")
    ap.add_argument("--rung", type=int, default=5)
    ap.add_argument("--radius", type=float, default=None, help="target window radius (A)")
    args = ap.parse_args()
    root = RUNS / args.tag
    seeds = args.seeds or sorted(p.name for p in root.glob("seed*"))[:2]
    sA, sB = (root / s for s in seeds)
    tgt = root / (args.target or f"target_{seeds[0]}")
    s = json.loads((sA / "summary.json").read_text())
    n, dx, th = s["n"], s["dx"], s["thicknesses"]
    optics = Optics()
    x0, y0, r, name = target_from_summary(s)
    if args.radius:
        r = args.radius
    w = window(n, dx, x0, y0, r)
    q_ap = optics.q_aperture
    # same rings as forward/scripts/analyze_ladder.py, so band means agree across the talk
    idx, qc, _ = M.ring_bins(n, dx, nbins=200, q_max=min(0.5 / dx, 1.2 * q_ap))
    nb = len(qc)
    out = dict(q=qc, thicknesses=np.array(th), n=n, dx=dx, target=np.array([x0, y0, r]),
               target_name=name, rung=args.rung, seeds=np.array(seeds), mean_I=np.zeros(len(th)))
    for key in ("solvent", "cell", "cell_win", "target", "target_sub", "full"):
        out[f"psd_{key}"] = np.zeros((len(th), nb))
    for k, t in enumerate(th):
        IA = image(sA, k, t, optics, args.rung, n, dx)
        IB = image(sB, k, t, optics, args.rung, n, dx)
        cA, cB = M.contrast(IA), M.contrast(IB)
        out["mean_I"][k] = IA.mean()
        out["psd_full"][k] = M.radial_psd(cA, dx, idx, nb)
        out["psd_solvent"][k] = M.radial_psd((cA - cB) / np.sqrt(2), dx, idx, nb)
        if (tgt / "exit_waves.npz").exists():
            cT = M.contrast(image(tgt, k, t, optics, args.rung, n, dx))
            out["psd_cell"][k] = M.radial_psd(cA - cT, dx, idx, nb)
            out["psd_cell_win"][k] = window_cross(cA - cT, cA - cT, w, dx, idx, nb)
            out["psd_target"][k] = window_cross(cT, cT + cB - cA, w, dx, idx, nb)
            out["psd_target_sub"][k] = window_cross(cT, cT, w, dx, idx, nb) - out["psd_solvent"][k]
        print(f"t = {t / 10:5.0f} nm  <I> = {IA.mean():.3f}", flush=True)
    for b, (lo, hi) in BANDS.items():
        for key in ("solvent", "cell", "cell_win", "target", "target_sub", "full"):
            out[f"band{b}_{key}"] = np.array([M.band_mean(out[f"psd_{key}"][k], qc, lo, hi) for k in range(len(th))])
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(OUT / f"{args.tag}_terms.npz", **out)
    print("wrote", OUT / f"{args.tag}_terms.npz")


if __name__ == "__main__":
    main()
