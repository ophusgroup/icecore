"""Atom-level motion against the image-level treatment, from the exit waves of frames.py.

    python compare.py <run dir> [--dose-per-tilt 3]

Images use the forward optics (300 kV, 3 um underfocus at the mid-plane, Cs 2.7 mm, 10 mrad), with
each frame at its own defocus (mid-plane defocus plus the plate's z motion). Contrast c = I/<I> - 1.

* atom-level, unaligned: mean of the frame images.
* atom-level, aligned: each frame shifted back by its cross-correlation peak with the static image
  (one rigid shift per frame, as in whole-frame motion correction), then averaged.
* image-level: the static image times the frame-averaged damage envelope of Grant and Grigorieff,
  mean_f exp(-N_f / 2 Ne(q)), applied to the whole contrast spectrum.

The error power (PSD of the difference, A^2) is averaged over the bands near 20 A (16 to 25 A) and
near 4 A (3.2 to 5 A). With the noise session's definition (approved by Colin 13 December), we report
N_max = P_noise / P_err, with P_noise the counting noise of one tilt, 1/(D <I>): the number of images
(particles) that can be averaged before the error shows. A model is adequate for one tomogram at 20 A
if N_max >= 1, and for an average of N particles at 4 A if N_max >= N.
Writes compare.json next to frames.npz.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "forward"))
sys.path.insert(0, str(HERE))
from icefwd import metrics as M                       # noqa: E402
from icefwd import physics as ph                      # noqa: E402
from icefwd.optics import Optics                      # noqa: E402

from motion_model import critical_exposure            # noqa: E402

BANDS = {"20A": (1 / 25, 1 / 16), "4A": (1 / 5, 1 / 3.2)}


def image(psi, dx, thickness, optics: Optics, d_defocus=0.0):
    n = psi.shape[0]
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    lam = ph.wavelength(optics.energy_ev)
    back = np.exp(-1j * math.pi * lam * qq ** 2 * (-thickness / 2.0))
    o = Optics(**{**optics.as_dict(), "defocus_A": optics.defocus_A - d_defocus})
    H = o.transfer(qq, 1.0 / (n * dx))
    return np.abs(np.fft.ifft2(np.fft.fft2(psi) * back * H)) ** 2


def shift_by_xcorr(img, ref, upsample=20):
    """Rigid shift that best aligns img to ref (peak of the cross-correlation, parabolic refinement)."""
    A, B = np.fft.fft2(img - img.mean()), np.fft.fft2(ref - ref.mean())
    cc = np.fft.ifft2(B * np.conj(A)).real
    i, j = np.unravel_index(np.argmax(cc), cc.shape)
    n = cc.shape[0]
    out = []
    for idx, axis in ((i, 0), (j, 1)):
        m = [cc[(i + d) % n, j] if axis == 0 else cc[i, (j + d) % n] for d in (-1, 0, 1)]
        den = m[0] - 2 * m[1] + m[2]
        frac = 0.5 * (m[0] - m[2]) / den if den != 0 else 0.0
        s = idx + frac
        out.append(s - n if s > n / 2 else s)
    return np.array(out)


def apply_shift(img, s):
    n = img.shape[0]
    q = np.fft.fftfreq(n)
    ph_ = np.exp(-2j * math.pi * (q[:, None] * s[0] + q[None, :] * s[1]))
    return np.fft.ifft2(np.fft.fft2(img) * ph_).real


def band_mean(psd, centers, band):
    m = (centers >= band[0]) & (centers < band[1])
    return float(psd[m].mean()) if m.any() else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("run")
    ap.add_argument("--dose-per-tilt", type=float, default=3.0)
    args = ap.parse_args()
    run = Path(args.run).expanduser()
    d = np.load(run / "frames.npz")
    dx, t = float(d["dx"]), float(d["thickness"])
    doses = d["doses"]
    opt = Optics()
    I_s = image(d["static"], dx, t, opt)
    c_s = M.contrast(I_s)
    n = c_s.shape[0]
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    with np.errstate(divide="ignore"):
        env = np.mean([np.exp(-N / (2.0 * critical_exposure(qq))) for N in doses], axis=0)
    env[0, 0] = 1.0
    c_env = np.fft.ifft2(np.fft.fft2(c_s) * env).real
    idx, centers, _ = M.ring_bins(n, dx)
    nb = len(centers)
    P_count = 1.0 / (args.dose_per_tilt * I_s.mean())
    res = dict(run=str(run), dx=dx, thickness_A=t, doses=doses.tolist(), P_count=P_count,
               models={})

    def bands(a, b):
        psd = M.radial_psd(a - b, dx, idx, nb)
        r = {bn: band_mean(psd, centers, bw) / P_count for bn, bw in BANDS.items()}
        r.update({f"Nmax_{bn}": (1.0 / v if v > 0 else float("inf")) for bn, v in list(r.items())})
        return r

    res["signal_static"] = bands(c_s, 0 * c_s)
    imgs = dict(static=c_s.astype(np.float32), envelope=c_env.astype(np.float32), dx=dx)
    res["envelope_vs_static"] = bands(c_env, c_s)
    for key in sorted(k[len("frames_"):] for k in d.files if k.startswith("frames_")):
        c_f = [M.contrast(image(w, dx, t, opt, df)) for w, df in zip(d[f"frames_{key}"], d[f"defocus_change_{key}"])]
        c_un = np.mean(c_f, axis=0)
        shifts = [shift_by_xcorr(c, c_s) for c in c_f]
        c_al = np.mean([apply_shift(c, s) for c, s in zip(c_f, shifts)], axis=0)
        imgs[f"aligned_{key}"] = c_al.astype(np.float32)
        imgs[f"unaligned_{key}"] = c_un.astype(np.float32)
        res["models"][key] = dict(
            shifts_px=[s.tolist() for s in shifts],
            aligned_vs_envelope=bands(c_al, c_env), unaligned_vs_envelope=bands(c_un, c_env),
            aligned_vs_static=bands(c_al, c_s))
    (run / "compare.json").write_text(json.dumps(res, indent=1))
    np.savez(run / "images.npz", **imgs)          # contrast images for figures (float32)
    for k, v in res["models"].items():
        print(k, {kk: {b: round(x, 4) for b, x in vv.items()} for kk, vv in v.items() if kk != "shifts_px"})
        print("   shifts (px):", np.round(v["shifts_px"], 2).tolist())
    print("signal", res["signal_static"], "envelope vs static", res["envelope_vs_static"])


if __name__ == "__main__":
    main()
