"""Size of each beam and detection effect on the saved cell1000 exit waves, as error power over shot noise power.

    python effects.py --t 1000 [--waves DIR] [--out DIR]

For one lamella thickness, forms the energy-filtered image of the rung 5 exit wave (absorptive multislice, atomic
water, zero-loss attenuation) with the reference optics of the forward runs (300 kV, 3 um underfocus at the
mid-plane, Cs 2.7 mm, 10 mrad aperture, coherent), then with one effect switched on at a time. For every
effect the error is the contrast difference between the two images, and we report its band-mean power
spectral density in the deck bands (common.BANDS: 20, 7 and 3 A, 1.25x either side), in the units of
icefwd.metrics. The shot noise power of one tilt is P_count = 1 / (D <I>), D = 3 e/A^2. The radial error spectra
of the effects on the backup plots are kept as well (radial_err).

Effects that act on the image after it forms (detector MTF, magnification distortion, coincidence loss,
energy filter leakage, no objective aperture) scale the reference spectrum by an analytic factor.
The focus change through the thickness comes from depth_of_field.py, the tilt path from pairs of nested
lamellae (tilt_path in this script).

Writes <out>/effects_t<thickness>.json. CPU only.
"""
from __future__ import annotations

import argparse
import json
import math
import time
from pathlib import Path

import numpy as np
import scipy.fft as sfft
from scipy.special import j0

import common as cm

W = 8   # FFT threads


class Imager:
    def __init__(self, spec, extent, lam=cm.LAM):
        self.spec = spec.astype(np.complex64)
        self.m = spec.shape[0]
        self.extent = extent
        self.dx = extent / self.m
        self.lam = lam
        q1 = sfft.fftfreq(self.m, d=self.dx)
        self.qx = q1[:, None].astype(np.float64) * np.ones((1, self.m))
        self.qy = q1[None, :].astype(np.float64) * np.ones((self.m, 1))
        self.q = np.sqrt(self.qx ** 2 + self.qy ** 2)
        dq = 1.0 / extent
        q_ap = cm.APERTURE_MRAD * 1e-3 / lam
        self.aperture = np.clip(0.5 - (self.q - q_ap) / dq, 0.0, 1.0)
        # ring bins of width dq, as icefwd.metrics.ring_bins
        nb = int((0.5 / self.dx) / dq)
        edges = np.linspace(0, 0.5 / self.dx, nb + 1)
        idx = np.digitize(self.q, edges) - 1
        idx[(self.q == 0) | (idx >= nb)] = -1
        self.idx, self.nb = idx, nb
        self.centers = 0.5 * (edges[1:] + edges[:-1])
        self._m = idx >= 0
        self._cnt = np.maximum(np.bincount(idx[self._m], minlength=nb), 1)

    def H(self, defocus=cm.DEFOCUS, cs=cm.CS, astig=0.0, kx=0.0, ky=0.0, env=None):
        """Wave transfer function evaluated at q + k (tilted illumination by k = theta / lambda)."""
        qx, qy = self.qx + kx, self.qy + ky
        ch = cm.chi(qx, qy, defocus, cs, astig, 0.0, self.lam)
        if kx or ky:   # remove the constant phase of the tilted beam
            ch = ch - cm.chi(np.array(kx), np.array(ky), defocus, cs, astig, 0.0, self.lam)
        h = self.aperture * np.exp(-1j * ch)
        if env is not None:
            h = h * env
        return h.astype(np.complex64)

    def intensity(self, h):
        psi = sfft.ifft2(self.spec * h, workers=W)
        return (psi.real ** 2 + psi.imag ** 2).astype(np.float64)

    def contrast_spec(self, I):
        c = I / I.mean() - 1.0
        return sfft.fft2(c.astype(np.float32), workers=W)

    def ring(self, p):
        return np.bincount(self.idx[self._m], p[self._m], minlength=self.nb) / self._cnt

    def psd(self, C):
        return self.ring((np.abs(C) ** 2).astype(np.float64) * self.dx ** 2 / self.m ** 2)

    def band(self, radial, name):
        lo, hi = cm.BANDS[name]
        sel = (self.centers >= lo) & (self.centers < hi)
        return float(np.mean(radial[sel]))


def gauss_hermite(n):
    x, w = np.polynomial.hermite.hermgauss(n)
    return x, w / math.sqrt(math.pi)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=int, required=True, help="lamella thickness in A")
    ap.add_argument("--waves", type=Path, default=cm.CACHE / "waves")
    ap.add_argument("--tag", default="cell1000s_rowc_seed1")
    ap.add_argument("--out", type=Path, default=cm.CACHE / "effects")
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    t_start = time.perf_counter()

    f = np.load(a.waves / f"{a.tag}_t{a.t}.npz")
    im = Imager(f["spec"], float(f["extent"]), float(f["lam"]))
    res = {"thickness_A": a.t, "I_ap": float(f["I_ap_ms_in"]), "I_total_ms_in": float(f["I_total_ms_in"]),
           "I_total_ms": float(f["I_total_ms"]), "I_ap_ms": float(f["I_ap_ms"])}
    H0 = im.H()
    I0 = im.intensity(H0)
    C0 = im.contrast_spec(I0)
    p0 = im.psd(C0)
    res["mean_I"] = float(I0.mean())
    res["P_count"] = 1.0 / (cm.DOSE_PER_TILT * I0.mean())
    res["P_sig"] = {b: im.band(p0, b) for b in cm.BANDS}
    res["psd_sig"] = p0.tolist()
    res["q"] = im.centers.tolist()
    err = {}
    radial = {}
    keep = {"ctf_off", "cs_off", "astig", "beam_tilt", "temporal_exact", "temporal_exact_cfeg", "temporal_env",
            f"spatial_exact_{cm.ALPHA_MRAD}", "spatial_exact_0.02", "spatial_env_0.02"} | \
        {f"spatial_exact_{a_}" for a_ in cm.ALPHA_SIMULATORS}

    def record(key, I, extra=None):
        Cx = im.contrast_spec(I)
        pe = im.psd(Cx - C0)
        if key in keep:
            radial[key] = pe.tolist()
        err[key] = {b: im.band(pe, b) for b in cm.BANDS}
        if extra:
            err[key].update(extra)
        return pe

    # --- defocus and CTF left out: the exit wave imaged in focus (no defocus, no Cs, same aperture)
    record("ctf_off", im.intensity(im.H(defocus=0.0, cs=0.0)))
    # --- defocus error, both signs (for the tilt gradient and the precision needed)
    deltas = [25, 50, 100, 200, 400, 500, 800, 1600, 3200, 6400, 9000]
    dfe = {}
    for s in (1, -1):
        for d in deltas:
            pe = record("_tmp", im.intensity(im.H(defocus=cm.DEFOCUS + s * d)))
            dfe[str(s * d)] = err.pop("_tmp")
            if d == 500:
                radial[f"defocus_{s * d}"] = pe.tolist()
    res["defocus_error"] = dfe
    # --- spherical aberration left out
    record("cs_off", im.intensity(im.H(cs=0.0)))
    # --- astigmatism, defocus difference ASTIG_A
    record("astig", im.intensity(im.H(astig=cm.ASTIG_A)), {"astig_A": cm.ASTIG_A})
    # --- beam tilt (axial coma), image shift removed
    k = cm.BEAM_TILT_MRAD * 1e-3 / im.lam
    h = im.H(kx=k)
    # remove the linear phase (a rigid image shift, which alignment absorbs)
    g = 2 * math.pi * im.lam * k * (cm.CS * im.lam ** 2 * k * k - cm.DEFOCUS)      # d chi / d qx at k
    h = (h * np.exp(1j * g * im.qx)).astype(np.complex64)
    record("beam_tilt", im.intensity(h), {"tilt_mrad": cm.BEAM_TILT_MRAD})
    # --- temporal coherence: envelope (one multiply) and the incoherent sum over defocus (3 nodes agree with 7)
    x, w = gauss_hermite(3)
    for tag, de in (("", cm.DE_FWHM), ("_cfeg", cm.DE_FWHM_CFEG)):
        spread = cm.focal_spread(de)
        Et = cm.temporal_envelope(im.q, spread, im.lam)
        record("temporal_env" + tag, im.intensity(im.H(env=Et)), {"focal_spread_A": spread, "dE_fwhm": de})
        I = sum(wi * im.intensity(im.H(defocus=cm.DEFOCUS + math.sqrt(2) * spread * xi)) for xi, wi in zip(x, w))
        record("temporal_exact" + tag, I, {"focal_spread_A": spread, "dE_fwhm": de, "nodes": 3})
    # --- spatial coherence: envelope (one multiply) and the incoherent sum over illumination tilts, 3 x 3 nodes
    # (same as 7 x 7 at the measured 2 urad, but not converged at 3 A for 30 to 100 urad: spatial_sum.py
    # repeats those with 15 x 15), for the measured low-dose value and the values used by simulators
    for alpha in (cm.ALPHA_MRAD, 0.005, 0.01, 0.02) + tuple(cm.ALPHA_SIMULATORS):
        Es = cm.spatial_envelope(im.q, alpha * 1e-3, cm.DEFOCUS, cm.CS, im.lam)
        record(f"spatial_env_{alpha}", im.intensity(im.H(env=Es)), {"alpha_mrad": alpha})
        a_rad = alpha * 1e-3
        I = np.zeros_like(I0)
        for xi, wi in zip(x, w):
            for yj, wj in zip(x, w):
                # p(theta) ~ exp(-theta^2 / alpha^2): theta = alpha * node
                I += wi * wj * im.intensity(im.H(kx=a_rad * xi / im.lam, ky=a_rad * yj / im.lam))
        record(f"spatial_exact_{alpha}", I, {"alpha_mrad": alpha, "nodes": "3x3"})
    err["spatial_exact"] = err[f"spatial_exact_{cm.ALPHA_MRAD}"]
    err["temporal_exact"] = err["temporal_exact"]
    res["errors"] = err
    res["radial_err"] = radial
    res["wall_s"] = time.perf_counter() - t_start
    out = a.out / f"effects_t{a.t}.json"
    out.write_text(json.dumps(res))
    print(f"t={a.t}  {res['wall_s']:.1f} s  P_count={res['P_count']:.3g}  P_sig={res['P_sig']}")
    for kk, v in err.items():
        print(f"  {kk:18s} " + "  ".join(f"{b} {v[b] / res['P_count']:.3g}" for b in cm.BANDS))


if __name__ == "__main__":
    main()
