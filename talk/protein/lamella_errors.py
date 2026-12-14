"""Whole-lamella representation errors from saved forward runs, against the counting noise of one tilt.

    python lamella_errors.py [--device cpu]

No simulation is rerun. Reads (since 14 Dec the bonding-corrected runs, ICEFWD_BONDING=all: tags *_mip; set HSTUDY, ROWA, ROWB, ROWC
to the isolated-atom tags hydrogen_study, cell1000m_rowa, cell1000s_rowb, cell1000m_rowc for the v04 numbers)
  forward/runs/<HSTUDY>/macromolecules_t<t>.npz   exit waves, explicit H ('ex') and united atom ('ua'),
                                                        proteins and RNA alone (no water, no lipids), 25 and 100 nm
  forward/runs/<rowa>/images, <rowb>/images            rung 5 contrast images, beads and atomic solutes,
                                                        both in continuum water (if row a has finished)
  forward/runs/<ROWC>/analysis.npz                     mean zero-loss intensity <I_zlp>(t) for the shot noise
                                                        (the deck reference; else cell1000m_rowc, cell1000s_rowc)
Images use the benchmark optics (3 um underfocus at the mid-plane, Cs 2.7 mm, 10 mrad).
Map rows are an estimate: an ideal map at resolution d changes the potential by (T_d(q) - 1) V(q), so in the
weak-phase limit its image error power is (1 - T_d)^2 times the image signal power of the all-atom model.
Writes $ICECORE_DATA/talk/protein/lamella_errors.npz.
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

import numpy as np
import torch

import common as C

RUNS = C.DATA / "forward" / "runs"
ROWC = os.environ.get("ROWC", "cell1000mip_rowc")
HSTUDY = os.environ.get("HSTUDY", "hydrogen_study_mip")


def image_t(psi, dx, t, device):
    from icefwd import physics as ph
    from icefwd.optics import Optics

    n = psi.shape[0]
    o = Optics()
    q1 = np.fft.fftfreq(n, d=dx)
    q = np.sqrt(q1[:, None] ** 2 + q1[None, :] ** 2)
    lam = ph.wavelength(300e3)
    H = o.transfer(q, 1.0 / (n * dx)) * np.exp(-1j * math.pi * lam * q ** 2 * (-t / 2.0))
    p = torch.as_tensor(psi, device=device)
    I = torch.fft.ifft2(torch.fft.fft2(p) * torch.as_tensor(H.astype(np.complex64), device=device)).abs() ** 2
    I = I.cpu().numpy().astype(np.float64)
    return I / I.mean() - 1.0


def psd_t(a, dx, idx, nb, device):
    F = torch.fft.fft2(torch.as_tensor(a.astype(np.float32), device=device))
    p = (F.abs() ** 2).cpu().numpy().astype(np.float64) * dx * dx / a.size
    return C.ring_mean(p, idx, nb)


def mean_zlp():
    for tag in (ROWC, "cell1000m_rowc", "cell1000s_rowc"):
        f = RUNS / tag / "analysis.npz"
        if f.exists():
            d = np.load(f)
            th = d["thicknesses"]
            return tag, {float(t): float(d[f"mean_I5_{int(t)}"]) for t in th}
    return "exp(-t/395 nm)", None


def run_dir(tag):
    p = Path(tag).expanduser()
    return p if p.is_absolute() else RUNS / tag


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default=C.DEVICE, help="torch device (default $ICEFWD_DEVICE, else cpu)")
    ap.add_argument("--maps", type=float, nargs="*", default=[3.0, 7.0, 20.0])
    ap.add_argument("--nbins", type=int, default=240)
    ap.add_argument("--rowa", default=os.environ.get("ROWA", "cell1000mip_rowa"),
                    help="run folder of benchmark row (a), beads; a tag under forward/runs or a path")
    ap.add_argument("--rowb", default=os.environ.get("ROWB", "cell1000mip_rowb"),
                    help="run folder of row (b), atomic solutes in continuum water; best from the same machine as row (a)")
    args = ap.parse_args()
    src, zlp = mean_zlp()
    out = {"zlp_source": src, "hstudy": HSTUDY}
    for t in (250, 1000):
        f = RUNS / HSTUDY / f"macromolecules_t{t}.npz"
        d = np.load(f)
        info = json.loads(str(d["info"]))
        dx, n = info["dx"], d["ex"].shape[0]
        idx, q = C.ring(n, dx, q_max=0.5, nbins=args.nbins)
        nb = len(q)
        c_ex = image_t(d["ex"], dx, t, args.device)
        c_ua = image_t(d["ua"], dx, t, args.device)
        sig = psd_t(c_ex, dx, idx, nb, args.device)
        err = psd_t(c_ua - c_ex, dx, idx, nb, args.device)
        I = zlp[float(t)] if zlp else C.zlp_mean(t)
        P_count = 1.0 / (C.DOSE * I)
        out.update({f"q": q, f"sig_{t}": sig, f"ua_{t}": err, f"Pcount_{t}": P_count, f"zlp_{t}": I})
        for dm in args.maps:
            out[f"map{dm:g}_{t}"] = (1.0 - C.map_transfer(q, dm)) ** 2 * sig
        # beads: row (a) minus row (b), rung 5, both in continuum water
        fa = run_dir(args.rowa) / "images" / f"r5_t{t}.npy"
        fb = run_dir(args.rowb) / "images" / f"r5_t{t}.npy"
        if fa.exists() and fb.exists():
            ca, cb = np.load(fa).astype(np.float64), np.load(fb).astype(np.float64)
            out[f"beads_{t}"] = psd_t(ca - cb, dx, idx, nb, args.device)
            out["rows_ab"] = f"{args.rowa} minus {args.rowb}"
            out[f"sig_b_{t}"] = psd_t(cb, dx, idx, nb, args.device)
        for key in [k for k in out if k.endswith(f"_{t}") and isinstance(out[k], np.ndarray)]:
            for band in C.BANDS:
                out[f"band{band}_{key}"] = C.band_mean(out[key], q, band)
        print(f"t = {t / 10:g} nm  <I_zlp> {I:.3f} ({src})  P_count {P_count:.3f} A^2", flush=True)
        for key in sorted(k for k in out if k.endswith(f"_{t}") and isinstance(out[k], np.ndarray)):
            print(f"   {key:12s} error / shot noise: "
                  + "  ".join(f"{b} {out[f'band{b}_{key}'] / P_count:.2e}" for b in C.BANDS), flush=True)
    np.savez(C.OUT / "lamella_errors.npz", **{k: np.asarray(v) for k, v in out.items()})


if __name__ == "__main__":
    main()
