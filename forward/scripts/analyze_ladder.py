"""Images, model error, noise and cost for a ladder run (two or more water seeds).

    python scripts/analyze_ladder.py <tag> [--dose 3] [--defocus 30000]

Reads $ICECORE_DATA/forward/ (default ~/data/icecore/forward/)runs/<tag>/seed*/, writes
    runs/<tag>/analysis.npz       radial spectra and band ratios
    runs/<tag>/images/*.npy       contrast images (seed 0, float32)
    forward/figs/<tag>/*.png      figures

Contrast images c = I/<I> - 1. Model error of rung r at thickness t: PSD(c_r - c_ref) with
the multislice image (rung 4) of the same scene as reference, and FRC(c_r, c_ref).
Noise, all as PSD of contrast images in A^2:
  shot:    1 / (D <I_zlp>), D = dose per tilt, <I_zlp> mean zero-loss intensity (rung 5)
  solvent: PSD((c_seed0 - c_seed1) / sqrt 2) of rung 4 images (same solutes, new water)
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from icefwd import metrics as M
from icefwd.ladder import images
from icefwd.optics import Optics

from icefwd.paths import RUNS
from icefwd.potential import default_device
FIGS = Path(__file__).resolve().parents[1] / "figs"
BANDS = M.ALL_BANDS              # new bands, plus the 4 A band for older readers


def load_seed(d: Path):
    s = json.loads((d / "summary.json").read_text())
    lam = np.load(d / "lamella.npz")
    ew = np.load(d / "exit_waves.npz")
    K = len(s["thicknesses"])
    lamella = {}
    for key in ("V", "C", "S", "A", "Ain"):
        if f"{key}_0" in lam.files:
            lamella[key] = torch.stack([torch.from_numpy(lam[f"{key}_{i}"]) for i in range(K)])
    exit_waves = {}
    for v in ("ms", "ms_in"):
        exit_waves[v] = [torch.from_numpy(ew[f"{v}_{i}"]) if f"{v}_{i}" in ew.files else None for i in range(K)]
    res = dict(grid=dict(n=s["n"], extent=s["extent"], dx=s["dx"]), thicknesses=s["thicknesses"],
               sigma=s["sigma"], lamella=lamella, exit_waves=exit_waves)
    return res, s


def default_target(summary):
    """Reference target from the manifest: first 'reference' role, else instance 0."""
    man = summary.get("manifest")
    if not man:
        return None
    pick = next((m for m in man if m.get("target")), None) or next((m for m in man if m.get("role") == "reference"), man[0])
    c = pick.get("center")
    r = pick.get("radius", 120.0)
    return (float(c[0]), float(c[1]), float(r)) if c is not None else None


def window(n, dx, x0, y0, r, edge=20.0):
    """Soft circular window (periodic distance), cosine edge."""
    x = np.arange(n) * dx
    L = n * dx
    ddx = (x - x0 + L / 2) % L - L / 2
    ddy = (x - y0 + L / 2) % L - L / 2
    rr = np.sqrt(ddx[:, None] ** 2 + ddy[None, :] ** 2)
    return np.clip(0.5 * (1 + np.cos(np.pi * np.clip((rr - r) / edge, 0, 1))), 0, 1)


def window_power(img, win, dx, lo, hi):
    """Mean power inside the window of img band-passed to lo <= q < hi (contrast^2)."""
    n = img.shape[0]
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    bp = np.fft.ifft2(np.fft.fft2(img) * ((qq >= lo) & (qq < hi))).real
    return float(np.sum(win * bp ** 2) / np.sum(win))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--defocus", type=float, default=30000.0)
    ap.add_argument("--aperture", type=float, default=10.0)
    ap.add_argument("--dqe", type=float, default=1.0, help="detector DQE, constant (1 = ideal)")
    ap.add_argument("--target", type=float, nargs=3, default=None, metavar=("X", "Y", "R"),
                    help="target window centre and radius (A); default from the scene manifest")
    ap.add_argument("--device", default=default_device())
    args = ap.parse_args()
    root = RUNS / args.tag
    seeds = sorted(root.glob("seed*"))
    # target-only run on the same water seed as the first full run (rest-of-cell noise)
    target_dirs = [d for d in [root / f"target_{seeds[0].name}"] if (d / "summary.json").exists()] if seeds else []
    optics = Optics(defocus_A=args.defocus, aperture_mrad=args.aperture)
    (root / "images").mkdir(exist_ok=True)

    per_seed = []
    for d in seeds:
        res, s = load_seed(d)
        im = images(res, optics, device=args.device)
        per_seed.append(({k: v.cpu().numpy() for k, v in im.items()}, s))
        del res
    ims0, s0 = per_seed[0]
    ims_target = None
    if target_dirs:
        res, _ = load_seed(target_dirs[0])
        ims_target = {k: v.cpu().numpy() for k, v in images(res, optics, device=args.device, rungs=(4,)).items()}
        del res
    th = s0["thicknesses"]
    n, dx = s0["n"], s0["dx"]
    q_ap = optics.q_aperture
    idx, qc, _ = M.ring_bins(n, dx, nbins=200, q_max=min(0.5 / dx, 1.2 * q_ap))
    nb = len(qc)
    rungs = sorted({k[0] for k in ims0})
    out = dict(q=qc, thicknesses=np.array(th), rungs=np.array(rungs), dose=args.dose,
               q_aperture=q_ap, dqe=args.dqe)
    target = args.target or default_target(s0)
    if target is not None:
        win = window(n, dx, *target)
        out["target"] = np.array(target)
    for t in th:
        ref = M.contrast(ims0[(4, t)])
        out[f"psd_ref_{int(t)}"] = M.radial_psd(ref, dx, idx, nb)
        I5 = ims0[(5, t)].mean() if (5, t) in ims0 else ims0[(4, t)].mean()
        out[f"mean_I4_{int(t)}"] = ims0[(4, t)].mean()
        out[f"mean_I5_{int(t)}"] = I5
        out[f"shot_{int(t)}"] = M.shot_noise_psd(args.dose, I5, args.dqe)
        for r in rungs:
            c = M.contrast(ims0[(r, t)])
            np.save(root / "images" / f"r{r}_t{int(t)}.npy", c.astype(np.float32))
            if r != 4:
                out[f"psd_err_r{r}_{int(t)}"] = M.radial_psd(c - ref, dx, idx, nb)
                out[f"frc_r{r}_{int(t)}"] = M.frc(c, ref, idx, nb)
        if target is not None:
            for name, (lo, hi) in BANDS.items():
                key = name
                band_area = np.pi * (hi ** 2 - lo ** 2)
                out[f"win_{key}_shot_{int(t)}"] = out[f"shot_{int(t)}"] * band_area
                out[f"win_{key}_ref_{int(t)}"] = window_power(ref, win, dx, lo, hi)
                for r in rungs:
                    if r != 4:
                        c = M.contrast(ims0[(r, t)])
                        out[f"win_{key}_err_r{r}_{int(t)}"] = window_power(c - ref, win, dx, lo, hi)
                if len(per_seed) > 1:
                    c1 = M.contrast(per_seed[1][0][(4, t)])
                    out[f"win_{key}_solvent_{int(t)}"] = window_power((ref - c1) / np.sqrt(2), win, dx, lo, hi)
        if ims_target is not None:
            ct = M.contrast(ims_target[(4, t)])
            out[f"psd_cell_{int(t)}"] = M.radial_psd(ref - ct, dx, idx, nb)
            if target is not None:
                for name, (lo, hi) in BANDS.items():
                    key = name
                    out[f"win_{key}_cell_{int(t)}"] = window_power(ref - ct, win, dx, lo, hi)
        if len(per_seed) > 1:
            ims1 = per_seed[1][0]
            c0, c1 = ref, M.contrast(ims1[(4, t)])
            sig, sol = M.solvent_split(c0, c1, dx, idx, nb)
            out[f"psd_signal_{int(t)}"] = sig
            out[f"psd_solvent_{int(t)}"] = sol
    # band averages
    for name, (lo, hi) in BANDS.items():
        key = name
        for r in rungs:
            if r == 4:
                continue
            out[f"band_{key}_err_r{r}"] = np.array([M.band_mean(out[f"psd_err_r{r}_{int(t)}"], qc, lo, hi) for t in th])
        out[f"band_{key}_ref"] = np.array([M.band_mean(out[f"psd_ref_{int(t)}"], qc, lo, hi) for t in th])
        out[f"band_{key}_shot"] = np.array([out[f"shot_{int(t)}"] for t in th])
        if len(per_seed) > 1:
            out[f"band_{key}_solvent"] = np.array([M.band_mean(out[f"psd_solvent_{int(t)}"], qc, lo, hi) for t in th])
            out[f"band_{key}_signal"] = np.array([M.band_mean(out[f"psd_signal_{int(t)}"], qc, lo, hi) for t in th])
        if ims_target is not None:
            out[f"band_{key}_cell"] = np.array([M.band_mean(out[f"psd_cell_{int(t)}"], qc, lo, hi) for t in th])
    np.savez(root / "analysis.npz", **out)
    cost = [dict(seed=s["seed"], wall_s=s["wall_s"], timings_s=s["timings_s"], atoms=s["atoms"],
                 atoms_per_s_potential=s["atoms_per_s_potential"], peak_device_GB=s["peak_device_GB"],
                 peak_rss_GB=s["peak_rss_GB"]) for _, s in per_seed]
    (root / "cost.json").write_text(json.dumps(cost, indent=1))
    print("wrote", root / "analysis.npz")


if __name__ == "__main__":
    main()
