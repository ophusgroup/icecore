"""What continuum water gets wrong: benchmark row (b) against row (c), energy-filtered multislice (rung 5).

    python continuum_error.py [--runs ~/data/icecore/forward/runs] [--out ~/data/icecore/talk/water]

Reads (read-only) the forward session's saved runs:
    cell1000s_rowb/images/r5_t*.npy    continuum water, contrast images
    cell1000s_rowc/images/r5_t*.npy    atomic water, seed 1, contrast images
    cell1000s_rowc/seed2/exit_waves.npz  atomic water, seed 2 (if present): images made here with the
                                       benchmark optics, exactly as icefwd.ladder.images does
    cell1000s_rowc/analysis.npz        mean zero-loss intensity -> counting noise 1/(D <I_zlp>), D = 3 e/A^2
Splits the error of continuum water, PSD(c_b - c_1), into
    solvent noise  S   = PSD((c_1 - c_2)/sqrt 2)                (needs seed 2)
    systematic     Sys = PSD(c_b - (c_1 + c_2)/2) - S/2          (needs seed 2)
and, from seed 1 alone, into the part correlated with the continuum image (transfer H(q) = <c_1 c_b*>/<|c_b|^2>):
    Sys_1 = |1 - H|^2 PSD(c_b),  residual R_1 = PSD(c_1 - H c_b)
Writes <out>/continuum_error.npz. Analysis only; FFTs on the CPU (scipy, --workers threads).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
import scipy.fft as sfft

FORWARD = Path(__file__).resolve().parents[2] / "forward"
sys.path.insert(0, str(FORWARD))
from icefwd import metrics as M            # noqa: E402
from icefwd import physics as ph           # noqa: E402
from icefwd.optics import Optics           # noqa: E402

BANDS = M.BANDS


def ring_mean(x, idx, nb):
    return M._ring_mean(x, idx, nb)[0]


def image_from_exit(psi, t, n, dx, optics):
    lam = ph.wavelength(optics.energy_ev)
    q1 = np.fft.fftfreq(n, d=dx)
    q = np.sqrt(q1[:, None] ** 2 + q1[None, :] ** 2)
    dq = 1.0 / (n * dx)
    back = np.exp(-1j * math.pi * lam * q ** 2 * (-t / 2.0))
    I = np.abs(sfft.ifft2(sfft.fft2(psi.astype(np.complex64), workers=W) * (back * optics.transfer(q, dq)).astype(np.complex64), workers=W)) ** 2
    return I


W = 8


def main():
    global W
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=str(Path("~/data/icecore/forward/runs").expanduser()))
    ap.add_argument("--out", default=str(Path("~/data/icecore/talk/water").expanduser()))
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--thick", type=float, nargs="*", default=None)
    a = ap.parse_args()
    W = a.workers
    runs = Path(a.runs)
    rb, rc = runs / "cell1000s_rowb", runs / "cell1000s_rowc"
    s = json.loads((rc / "seed1" / "summary.json").read_text())
    n, dx, th = s["n"], s["dx"], s["thicknesses"]
    if a.thick:
        th = [t for t in th if t in a.thick]
    an_c = np.load(rc / "analysis.npz")
    an_b = np.load(rb / "analysis.npz")
    idx, qc, _ = M.ring_bins(n, dx, nbins=200, q_max=0.6)
    nb = len(qc)
    seed2 = rc / "seed2" / "exit_waves.npz"
    have2 = seed2.exists() and (rc / "seed2" / "summary.json").exists()
    ew2 = np.load(seed2) if have2 else None
    optics = Optics()
    out = dict(q=qc, thicknesses=np.array(th), dose=a.dose, have_seed2=have2)
    norm = dx * dx / (n * n)
    for k, t in enumerate(s["thicknesses"]):
        if t not in th:
            continue
        T = int(t)
        cb = np.load(rb / "images" / f"r5_t{T}.npy").astype(np.float64)
        c1 = np.load(rc / "images" / f"r5_t{T}.npy").astype(np.float64)
        Fb = sfft.fft2(cb, workers=W)
        F1 = sfft.fft2(c1, workers=W)
        Pb = ring_mean(np.abs(Fb) ** 2 * norm, idx, nb)
        P1 = ring_mean(np.abs(F1) ** 2 * norm, idx, nb)
        X = ring_mean((F1 * np.conj(Fb)).real * norm, idx, nb)
        E = ring_mean(np.abs(Fb - F1) ** 2 * norm, idx, nb)
        H = X / np.maximum(Pb, 1e-300)
        out[f"P_b_{T}"], out[f"P_1_{T}"], out[f"H_{T}"], out[f"err_{T}"] = Pb, P1, H, E
        out[f"sys1_{T}"] = (1 - H) ** 2 * Pb
        out[f"res1_{T}"] = E - out[f"sys1_{T}"]
        I5c = float(an_c[f"mean_I5_{T}"])
        out[f"I5_c_{T}"], out[f"I5_b_{T}"] = I5c, float(an_b[f"mean_I5_{T}"])
        out[f"I4_c_{T}"], out[f"I4_b_{T}"] = float(an_c[f"mean_I4_{T}"]), float(an_b[f"mean_I4_{T}"])
        out[f"shot_{T}"] = 1.0 / (a.dose * I5c)
        if have2 and f"ms_in_{k}" in ew2.files:
            I2 = image_from_exit(ew2[f"ms_in_{k}"], t, n, dx, optics)
            c2 = I2 / I2.mean() - 1.0
            F2 = sfft.fft2(c2, workers=W)
            S = ring_mean(np.abs(F1 - F2) ** 2 * norm, idx, nb) / 2.0
            Em = ring_mean(np.abs(Fb - 0.5 * (F1 + F2)) ** 2 * norm, idx, nb)
            out[f"solv_{T}"] = S
            out[f"sys_{T}"] = Em - S / 2.0
            out[f"I5_c2_{T}"] = float(I2.mean())
        for name, (lo, hi) in BANDS.items():
            for key in ("err", "sys1", "res1", "sys", "solv", "P_b", "P_1"):
                if f"{key}_{T}" in out:
                    out[f"band_{name}_{key}_{T}"] = M.band_mean(out[f"{key}_{T}"], qc, lo, hi)
            out[f"band_{name}_H_{T}"] = M.band_mean(H, qc, lo, hi)
        msg = f"{t / 10:5g} nm  I5 b/c {out[f'I5_b_{T}'] / I5c:.3f}  I4 b/c {out[f'I4_b_{T}'] / out[f'I4_c_{T}']:.3f}"
        for name in BANDS:
            sh = out[f"shot_{T}"]
            msg += (f" | {name}: err/shot {out[f'band_{name}_err_{T}'] / sh:.3g} sys1 {out[f'band_{name}_sys1_{T}'] / sh:.2g}"
                    f" res1 {out[f'band_{name}_res1_{T}'] / sh:.3g} H {out[f'band_{name}_H_{T}']:.3f}")
            if f"sys_{T}" in out:
                msg += f" sys {out[f'band_{name}_sys_{T}'] / sh:.2g} solv {out[f'band_{name}_solv_{T}'] / sh:.3g}"
        print(msg, flush=True)
    f = Path(a.out) / "continuum_error.npz"
    f.parent.mkdir(parents=True, exist_ok=True)
    np.savez(f, **out)
    print("wrote", f)


if __name__ == "__main__":
    main()
