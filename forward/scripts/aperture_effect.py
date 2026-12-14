"""Objective aperture: 10 mrad against wider apertures and none, from saved exit waves (no GPU run).

    python scripts/aperture_effect.py cell1000mip_rowc [--apertures 10 14.3 0] [--focal-spread 0 40]

Re-images the saved rung 5 exit waves (absorptive multislice) of every seed of a ladder run with
each objective aperture semi-angle (mrad; 0 = no aperture, so everything up to the band limit of
the run, 2/3 of Nyquist). Same CTF as the benchmark (Optics defaults: 3 um underfocus at the
mid-plane, Cs 2.7 mm). Writes runs/<tag>/aperture_effect.json with, per focal spread, aperture
and thickness (means over seeds):

  kept               mean zero-loss intensity inside the aperture (incident = 1)
  L_nm               attenuation length of the zero-loss image, -t / ln(kept)
  lost_past_band     zero-loss electrons the run scattered past the band limit (removed there by
                     the absorptive band-limit term): <I5> (1 / <I4> - 1), both at no aperture.
                     Without an objective aperture these still reach the camera.
  err_over_shot      band power of contrast(I_ap) - contrast(I_10 mrad), over the shot noise of
                     one tilt of the 10 mrad image, 1 / (D <I5 at 10 mrad>): the deck's axis
  signal_over_shot   band power of contrast(I_ap) over its own shot noise, 1 / (D <I>)
  contrast_scale     best-fit scale of contrast(I_ap) against contrast(I_10 mrad), per band
  err_over_shot_after_scale  the band error left after that scale: what is not a uniform change
                     of contrast
  *_addback          no aperture with lost_past_band added back as a flat background
  *_addback_struct   the same electrons added back with structure: the map of where they were lost,
                     exp(-Ain) (1 - exp(-A)) from the projected band-limit and inelastic absorption
                     (scaled to the measured mean), blurred by where they land. An electron scattered
                     at height d above the mid-plane to q lands displaced by
                     r = lambda q (Cs lambda^2 q^2 - df + d) (as ladder.addback_kernels), with d
                     uniform over the slab; near sqrt(df / Cs) = 33 mrad r passes through zero, so a
                     few percent land within 25 A. struct_vs_flat_over_shot compares the two.

focal_spread_A > 0 averages the image incoherently over a Gaussian defocus spread of that rms
(7-point Gauss-Hermite), which damps the high-angle interference terms an open aperture lets in.
The benchmark itself images coherently (focal spread 0). Contrast images, radial PSD and band means
follow analyze_ladder.py and grid.py (200 rings up to 1.2 times the 10 mrad aperture).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from icefwd import metrics as M  # noqa: E402
from icefwd import physics as ph  # noqa: E402
from icefwd.optics import Optics  # noqa: E402

DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore")) / "forward" / "runs"


def landing_kernel(q_eval, t_A, q_cut, lam, Cs, df, q_max=8.0, n_th=400000, n_d=41, dr=0.5, r_max=30000.0):
    """Transfer function of the flat-on-average, structured add-back: electrons scattered past the
    band limit (q_cut to q_max, weight |f_O|^2 + 2|f_H|^2 per unit q times q, as ladder.addback_kernels)
    at a height d uniform over the slab land displaced by r = lambda q (Cs lambda^2 q^2 - df + d).
    K(q) = sum over the displacement histogram of J0(2 pi q r); displacements past r_max count as
    flat (K = 0 for q > 0). Returns K at q_eval, and the weight within 25, 100 and 500 A."""
    from scipy.special import j0
    qs = np.linspace(q_cut, q_max, n_th)
    w = (ph.scattering_factor(8, qs) ** 2 + 2 * ph.scattering_factor(1, qs) ** 2) * qs
    w = w / w.sum()
    edges = np.arange(0.0, r_max + dr, dr)
    h = np.zeros(len(edges) - 1)
    for d in np.linspace(-t_A / 2, t_A / 2, n_d):
        r = np.abs(lam * qs * (Cs * lam ** 2 * qs ** 2 - df + d))
        h += np.histogram(r, bins=edges, weights=w)[0] / n_d
    rc = 0.5 * (edges[1:] + edges[:-1])
    K = np.array([float(np.sum(h * j0(2 * np.pi * qv * rc))) for qv in q_eval])
    K[q_eval == 0] = 1.0
    near = {lim: float(h[rc < lim].sum()) for lim in (25, 100, 500)}
    return K, near


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--apertures", type=float, nargs="+", default=[10.0, 14.3, 0.0])
    ap.add_argument("--focal-spread", type=float, nargs="+", default=[0.0, 40.0])
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--threads", type=int, default=8)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    root = DATA / args.tag
    seeds = sorted(d for d in root.glob("seed*") if (d / "exit_waves.npz").exists())
    s0 = json.loads((seeds[0] / "summary.json").read_text())
    n, dx, extent = s0["n"], s0["dx"], s0["extent"]
    th = s0["thicknesses"]
    lam = ph.wavelength(s0["cfg"]["energy_ev"])
    q_cut = (2.0 / 3.0) / (2.0 * dx) - 0.5 * 0.01 / dx              # as ladder.py records it
    ref_ap = 10.0
    assert args.apertures[0] == ref_ap, "the first aperture is the reference (10 mrad)"
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    dq = 1.0 / extent
    q10 = Optics(aperture_mrad=ref_ap).q_aperture
    idx, qc, _ = M.ring_bins(n, dx, nbins=200, q_max=min(0.5 / dx, 1.2 * q10))
    nb = len(qc)
    gh_x, gh_w = np.polynomial.hermite.hermgauss(7)

    def transfer(ap_mrad, ddf):
        o = Optics(aperture_mrad=ap_mrad if ap_mrad > 0 else 1e4, defocus_A=Optics().defocus_A + ddf)
        return torch.as_tensor(o.transfer(qq, dq), dtype=torch.complex64)

    def bands(c):
        p = M.radial_psd(c, dx, idx, nb)
        return {k: M.band_mean(p, qc, lo, hi) for k, (lo, hi) in M.BANDS.items()}

    def scaled(c, c10, p10):
        """Best-fit contrast scale per band (alpha = <c, c10> / <c10, c10>) and the band error left
        after it, P(c) - X^2 / P(c10): the part of the difference that is not a uniform change of
        contrast."""
        x = M.radial_cross(c, c10, dx, idx, nb)
        pc = M.radial_psd(c, dx, idx, nb)
        alpha, res = {}, {}
        for k, (lo, hi) in M.BANDS.items():
            xb, pb = M.band_mean(x, qc, lo, hi), M.band_mean(pc, qc, lo, hi)
            alpha[k] = xb / p10[k]
            res[k] = max(pb - xb * xb / p10[k], 0.0)
        return alpha, res

    acc = {}            # (fs, ap, t, key) -> list over seeds
    check = {}
    t0 = time.time()
    k1 = np.linspace(0.0, 0.75, 1501)                           # kernel only matters in the bands
    qh = np.sqrt(q[:, None] ** 2 + np.fft.rfftfreq(n, d=dx)[None, :] ** 2)
    kern = {}
    for t in th:
        K1, near = landing_kernel(k1, t, q_cut, lam, Optics().Cs_A, Optics().defocus_A)
        Kh = np.where(qh <= k1[-1], np.interp(qh, k1, K1), 0.0)
        Kh[0, 0] = 1.0
        kern[t] = (torch.as_tensor(Kh, dtype=torch.float32), near,
                   {b: float(np.mean(K1[(k1 >= lo) & (k1 < hi)])) for b, (lo, hi) in M.BANDS.items()})
    for sd in seeds:
        ew = np.load(sd / "exit_waves.npz")
        lamz = np.load(sd / "lamella.npz")
        for k, t in enumerate(th):
            psi5 = torch.from_numpy(ew[f"ms_in_{k}"])
            psi4 = ew[f"ms_{k}"]
            I4_all = float(np.mean(np.abs(psi4) ** 2))
            I5_all = float(torch.mean(psi5.abs() ** 2))
            lost = I5_all * (1.0 / I4_all - 1.0)
            # where they were lost: projected band-limit absorption A, survival of the zero-loss Ain
            A = torch.fft.irfft2(torch.from_numpy(lamz[f"A_{k}"]), s=(n, n))
            Ain = torch.fft.irfft2(torch.from_numpy(lamz[f"Ain_{k}"]), s=(n, n))
            lmap = torch.exp(-Ain) * (1.0 - torch.exp(-A))
            lmap = lmap * (lost / float(lmap.mean()))
            Kh, near, kband = kern[t]
            bstruct = torch.fft.irfft2(torch.fft.rfft2(lmap) * Kh, s=(n, n)).numpy().astype(np.float64)
            del A, Ain, lmap
            back = torch.as_tensor(np.exp(-1j * math.pi * lam * qq ** 2 * (-t / 2.0)), dtype=torch.complex64)
            F = torch.fft.fft2(psi5) * back
            del psi4
            for fs in args.focal_spread:
                nodes = [(0.0, 1.0)] if fs == 0 else [(math.sqrt(2) * fs * x, w / math.sqrt(math.pi)) for x, w in zip(gh_x, gh_w)]
                ims = {}
                for a in args.apertures:
                    img = torch.zeros((n, n), dtype=torch.float32)
                    for ddf, w in nodes:
                        img += w * torch.fft.ifft2(F * transfer(a, ddf)).abs() ** 2
                    ims[a] = img.numpy().astype(np.float64)
                m10 = ims[ref_ap].mean()
                c10 = M.contrast(ims[ref_ap])
                shot10 = M.shot_noise_psd(args.dose, m10)
                p10 = bands(c10)
                if fs == 0 and sd == seeds[0]:
                    saved = root / "images" / f"r5_t{int(t)}.npy"
                    if saved.exists():
                        check[int(t)] = float(np.max(np.abs(np.load(saved) - c10)))
                for a in args.apertures:
                    m = ims[a].mean()
                    c = M.contrast(ims[a])
                    rec = dict(kept=m, lost_past_band=lost if a == 0 else None,
                               elastic_past_band=(1.0 - I4_all) if a == 0 else None,
                               signal_over_shot={b: v / M.shot_noise_psd(args.dose, m) for b, v in bands(c).items()})
                    if a != ref_ap:
                        rec["err_over_shot"] = {b: v / shot10 for b, v in bands(c - c10).items()}
                        al, rs = scaled(c, c10, p10)
                        rec["contrast_scale"] = al
                        rec["err_over_shot_after_scale"] = {b: v / shot10 for b, v in rs.items()}
                    if a == 0:
                        ca = (ims[a] - m) / (m + lost)
                        rec["kept_addback"] = m + lost
                        rec["err_over_shot_addback"] = {b: v / shot10 for b, v in bands(ca - c10).items()}
                        al, rs = scaled(ca, c10, p10)
                        rec["contrast_scale_addback"] = al
                        rec["err_over_shot_after_scale_addback"] = {b: v / shot10 for b, v in rs.items()}
                        cs = (ims[a] + bstruct) / (m + lost) - 1.0
                        rec["err_over_shot_addback_struct"] = {b: v / shot10 for b, v in bands(cs - c10).items()}
                        al, rs = scaled(cs, c10, p10)
                        rec["err_over_shot_after_scale_addback_struct"] = {b: v / shot10 for b, v in rs.items()}
                        rec["struct_vs_flat_over_shot"] = {b: v / shot10 for b, v in bands(cs - ca).items()}
                        rec["addback_kernel_band_mean"] = kband
                        rec["addback_within_A"] = {str(kk): vv for kk, vv in near.items()}
                        rec["signal_over_shot_addback"] = {
                            b: v / M.shot_noise_psd(args.dose, m + lost) for b, v in bands(ca).items()}
                    acc.setdefault((fs, a, t), []).append(rec)
            print(f"{sd.name} t = {t / 10:g} nm done ({time.time() - t0:.0f} s)", flush=True)
        del ew, lamz

    def mean_rec(recs):
        out = {}
        for key in recs[0]:
            v = recs[0][key]
            if v is None:
                out[key] = None
            elif isinstance(v, dict):
                out[key] = {b: float(np.mean([r[key][b] for r in recs])) for b in v}
            else:
                out[key] = float(np.mean([r[key] for r in recs]))
        return out

    results = []
    for fs in args.focal_spread:
        for a in args.apertures:
            rows = []
            for t in th:
                r = mean_rec(acc[(fs, a, t)])
                r["thickness_nm"] = t / 10
                r["L_nm"] = -t / 10 / math.log(r["kept"])
                if a == 0:
                    r["L_nm_addback"] = -t / 10 / math.log(r["kept_addback"])
                rows.append(r)
            label = "none" if a == 0 else f"{a:g} mrad"
            results.append(dict(focal_spread_A=fs, aperture_mrad=a, aperture=label, rows=rows))
    out = dict(tag=args.tag, seeds=[d.name for d in seeds], n=n, pixel_A=dx, dose=args.dose,
               band_limit_mrad=1e3 * lam * q_cut, defocus_A=Optics().defocus_A, Cs_A=Optics().Cs_A,
               reference="10 mrad aperture, same focal spread", bands=M.BANDS,
               check_10mrad_vs_saved_r5_max_abs=check, wall_s=time.time() - t0, results=results)
    (root / "aperture_effect.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(check))
    for res in results:
        print(f"--- focal spread {res['focal_spread_A']:g} A, aperture {res['aperture']}")
        for r in res["rows"]:
            line = f"{r['thickness_nm']:5g} nm kept {r['kept']:.4f} L {r['L_nm']:.0f} nm"
            if "err_over_shot" in r:
                line += " err/shot " + "/".join(f"{r['err_over_shot'][b]:.3g}" for b in M.BANDS)
            if r.get("lost_past_band") is not None:
                line += (f" lost past band {r['lost_past_band']:.4f}; addback kept {r['kept_addback']:.4f} "
                         f"L {r['L_nm_addback']:.0f} err/shot " + "/".join(f"{r['err_over_shot_addback'][b]:.3g}" for b in M.BANDS))
            if "err_over_shot_after_scale" in r:
                line += (" scale " + "/".join(f"{r['contrast_scale'][b]:.3f}" for b in M.BANDS)
                         + " after scale " + "/".join(f"{r['err_over_shot_after_scale'][b]:.3g}" for b in M.BANDS))
            if "err_over_shot_after_scale_addback" in r:
                line += (" | addback scale " + "/".join(f"{r['contrast_scale_addback'][b]:.3f}" for b in M.BANDS)
                         + " after scale " + "/".join(f"{r['err_over_shot_after_scale_addback'][b]:.3g}" for b in M.BANDS))
            if "struct_vs_flat_over_shot" in r:
                line += (" | struct addback err/shot " + "/".join(f"{r['err_over_shot_addback_struct'][b]:.3g}" for b in M.BANDS)
                         + " struct-flat " + "/".join(f"{r['struct_vs_flat_over_shot'][b]:.3g}" for b in M.BANDS)
                         + " K " + "/".join(f"{r['addback_kernel_band_mean'][b]:.3f}" for b in M.BANDS)
                         + " within25/100/500 " + "/".join(f"{v:.3f}" for v in r["addback_within_A"].values()))
            line += " S/shot " + "/".join(f"{r['signal_over_shot'][b]:.3g}" for b in M.BANDS)
            print(line)


if __name__ == "__main__":
    main()
