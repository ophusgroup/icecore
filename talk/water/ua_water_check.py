"""United-atom water against explicit water, in the units of the benchmark (read-only use of the
forward session's hydrogen study).

    python ua_water_check.py [--runs ~/data/icecore/forward/runs] [--out ~/data/icecore/talk/water]

Reads runs/<study>/water_t{250,1000}.npz (default hydrogen_study_mip) (exit waves `ex`, explicit H, and `ua`, united atom;
the water of cell1000 alone, seed 1, multislice with the band-limit term, no inelastic term) and
runs/<rowc>/analysis.npz (shot noise of one tilt at 3 e/A^2 for the full scene, same thickness).
For each: transmission inside the 10 mrad aperture, coherent fraction |<psi>|^2, and the image
error power PSD(c_ua - c_ex) in the bands of icefwd.metrics.BANDS (20, 7, 3 A), over the shot noise of one tilt, with the benchmark
optics (3 um underfocus at the mid-plane, Cs 2.7 mm).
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--runs", default=str(Path("~/data/icecore/forward/runs").expanduser()))
    ap.add_argument("--out", default=str(Path("~/data/icecore/talk/water").expanduser()))
    ap.add_argument("--workers", type=int, default=6)
    ap.add_argument("--rowc", default="cell1000mip_rowc", help="run tag giving the shot noise of one tilt")
    ap.add_argument("--study", default="hydrogen_study_mip", help="forward hydrogen study run (MIP corrected)")
    a = ap.parse_args()
    runs = Path(a.runs)
    an = np.load(runs / a.rowc / "analysis.npz")          # shot noise of one tilt, 3 e/A^2, benchmark row (c)
    shot = {T: float(an[f"shot_{T}"]) for T in (250, 1000)}
    optics = Optics()
    lam = ph.wavelength(optics.energy_ev)
    res = {}
    for T in (250, 1000):
        d = np.load(runs / a.study / f"water_t{T}.npz")
        info = json.loads(str(d["info"]))
        n, dx = d["ex"].shape[0], info["dx"]
        q1 = np.fft.fftfreq(n, d=dx)
        q = np.sqrt(q1[:, None] ** 2 + q1[None, :] ** 2)
        dq = 1.0 / (n * dx)
        ap_ = optics.aperture(q, dq)
        Hk = (np.exp(-1j * math.pi * lam * q ** 2 * (-T / 2.0)) * optics.transfer(q, dq)).astype(np.complex64)
        idx, qc, _ = M.ring_bins(n, dx, nbins=200, q_max=min(0.5 / dx, 1.2 * optics.q_aperture))   # as analyze_ladder
        nb = len(qc)
        out, C = {}, {}
        for k in ("ex", "ua"):
            F = sfft.fft2(d[k], workers=a.workers)
            out[f"T_ap_{k}"] = float(np.sum(np.abs(F) ** 2 * ap_) / F.size ** 2)
            out[f"coh_{k}"] = float(np.abs(F[0, 0] / F.size) ** 2)
            I = np.abs(sfft.ifft2(F * Hk, workers=a.workers)) ** 2
            C[k] = sfft.fft2(I / I.mean() - 1.0, workers=a.workers)
        norm = dx * dx / n / n
        err = M._ring_mean(np.abs(C["ua"] - C["ex"]) ** 2 * norm, idx, nb)[0]
        sig = M._ring_mean(np.abs(C["ex"]) ** 2 * norm, idx, nb)[0]
        for name, (lo, hi) in M.BANDS.items():
            out[f"err_over_shot_{name}"] = M.band_mean(err, qc, lo, hi) / shot[T]
            out[f"err_over_water_{name}"] = M.band_mean(err, qc, lo, hi) / M.band_mean(sig, qc, lo, hi)
        out["shot"] = shot[T]
        res[T] = out
        print(T, json.dumps(out), flush=True)
    f = Path(a.out) / "ua_water_check.json"
    f.write_text(json.dumps(res, indent=1))
    print("wrote", f)


if __name__ == "__main__":
    main()
