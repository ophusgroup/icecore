"""Energy filter: slit width sweep and filter artifacts, on one saved rung 5 (absorptive multislice) exit wave.

    python energy_filter.py --t 2000

Model (estimates, labelled as such on the slide):
* The slit is centred on the zero-loss peak (ZLP), so a slit of full width w passes losses up to w / 2.
* Loss spectrum of ice: one Drude peak at 21 eV with a sharp onset at 7.5 eV, weighted by the dipole angular
  factor ln(1 + (theta_c / theta_E)^2) / E with theta_c = 5 mrad. Its width is fitted so that losses from 7.5 to
  10 eV are the fraction 1 - 395 / 435 of all losses above 7.5 eV, the two inelastic mean free paths L_in that
  Rice et al. (J Struct Biol 204:38, 2018) measured with 15 and 20 eV slits. L_in = 395 nm is then the mean free
  path of every loss, as in the forward runs.
* Number of losses: Poisson with mean t / L_in. Electrons with one or two losses inside the slit keep the elastic
  contrast of the exit wave (the physics_ladder inelastic_leak.py model): imaged at the chromatic defocus
  Delta f - Cc (dE / E)(1 + E / m c^2) / (1 + E / 2 m c^2), and blurred by the inelastic angular spread, a
  Lorentzian 1 / (theta^2 + theta_E^2) cut at 5 mrad (inside the 10 mrad aperture), theta_E = dE / (gamma m v^2),
  with the loss depth spread through the lamella. Two losses use the kernel of their summed energy; three or more
  losses (no filter only) are a flat background.
* Each loss energy is mapped onto anchor energies (linear weights); one image per anchor.
Error: band power of (c_slit - c_zl) over the shot noise power of one tilt of the zero-loss image (deck
convention). SNR: band power of c_slit over the shot noise power of the slit image itself, 1 / (D <I_slit>).
Artifacts: the passed window shifted by delta (ZLP drift, or non-isochromaticity taken over the whole field, an
upper bound), and the ZLP clipped by the slit edge (Gaussian ZLP, 0.7 eV FWHM).
Writes energy_filter_t<t>.json in $ICECORE_DATA/talk/beam_detection.
"""
from __future__ import annotations

import argparse
import json
import math
import time

import numpy as np
from scipy.special import j0
from scipy.stats import norm

import common as cm
from effects import Imager

MC2 = 510998.95
GAMMA = 1 + cm.E0 / MC2
GMV2 = GAMMA * MC2 * (1 - 1 / GAMMA ** 2)          # gamma m0 v^2, eV
REL = (1 + cm.E0 / MC2) / (1 + cm.E0 / (2 * MC2))
THETA_C = 5e-3                                     # rad, Lorentzian cut-off (as physics_ladder, assumed)
L15, L20 = 3950.0, 4350.0                          # A, Rice et al. 2018, 15 and 20 eV slits
E_GAP, E_P = 7.5, 21.0                             # eV, onset and Drude peak (ESTIMATE)
ZLP_FWHM = 0.7                                     # eV, X-FEG energy spread (Nakane et al. 2020)
SLITS = {"none": math.inf, "30": 15.0, "20": 10.0, "15": 7.5, "10": 5.0, "5": 2.5}   # full width: half width, eV
SHIFTS = (0.3, 1.0, 1.5, 2.5)                      # eV: Selectris X, Selectris non-isochromaticity; drift spec
ANCHORS = np.array([7.75, 8.5, 9.5, 11.0, 13.0, 15.5, 19.0, 23.0, 30.0, 45.0, 70.0, 110.0])
EG = np.linspace(0.005, 250.0, 50000)              # eV grid


def spectrum(gam):
    E = EG
    elf = E * gam * E_P ** 2 / ((E_P ** 2 - E ** 2) ** 2 + (E * gam) ** 2)
    s = elf / E * np.log(1 + (THETA_C * GMV2 / E) ** 2) * (E >= E_GAP)
    return s / s.sum()


def fit_width():
    """Drude width that gives Rice's ratio of losses from 7.5 to 10 eV."""
    target = 1 - L15 / L20
    gs = np.linspace(4.0, 30.0, 521)
    f = [spectrum(g)[(EG >= 7.5) & (EG < 10.0)].sum() for g in gs]
    return float(np.interp(target, f, gs)), target


def anchor_weights(p, hi):
    """Mass of the distribution p on EG below hi, split onto ANCHORS by linear interpolation (clamped)."""
    m = EG < hi
    w = np.zeros(len(ANCHORS))
    e = np.clip(EG[m], ANCHORS[0], ANCHORS[-1])
    i = np.clip(np.searchsorted(ANCHORS, e) - 1, 0, len(ANCHORS) - 2)
    fr = (e - ANCHORS[i]) / (ANCHORS[i + 1] - ANCHORS[i])
    np.add.at(w, i, p[m] * (1 - fr))
    np.add.at(w, i + 1, p[m] * fr)
    return w


def lorentz_ft(k, theta_e):
    th = np.geomspace(theta_e * 1e-3, THETA_C, 3000)
    w = th / (th ** 2 + theta_e ** 2) * np.gradient(th)
    kk = np.concatenate([[0.0], np.geomspace(1.0, max(float(k.max()), 2.0), 500)])
    vals = j0(np.outer(kk, th)) @ w / w.sum()
    return np.interp(k, kk, vals)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=int, default=2000)
    a = ap.parse_args()
    t0 = time.perf_counter()
    gam, target = fit_width()
    s1 = spectrum(gam)
    s2 = np.convolve(s1, s1)[:len(EG)]             # two losses: summed energy on the same grid (EG[0] ~ 0)
    s2 /= s2.sum()
    f = np.load(cm.CACHE / "waves" / f"cell1000s_rowc_seed1_t{a.t}.npz")
    im = Imager(f["spec"], float(f["extent"]), float(f["lam"]))
    I0 = im.intensity(im.H())
    C0 = im.contrast_spec(I0)
    mI = float(I0.mean())
    pc = 1.0 / (cm.DOSE_PER_TILT * mI)
    psig = im.psd(C0)
    m = a.t / L15                                   # mean number of losses
    # one leaked-image spectrum per anchor energy (relative to the zero-loss image)
    K = []
    for dE in ANCHORS:
        fdef = cm.DEFOCUS - cm.CC * dE / cm.E0 * REL
        Ic = im.intensity(im.H(defocus=fdef))
        env = np.zeros_like(im.q)
        for u in np.linspace(-a.t / 2, a.t / 2, 5):
            dchi = 2 * math.pi * im.lam * im.q * (cm.CS * im.lam ** 2 * im.q ** 2 - (fdef + u))
            env += lorentz_ft(np.abs(dchi) / im.lam, dE / GMV2) / 5
        K.append((np.fft.fft2(Ic) * env).astype(np.complex64))
    K = np.array(K)

    def image(hi, flat3=False):
        w = m * anchor_weights(s1, hi) + m * m / 2 * anchor_weights(s2, hi)
        I = I0 + np.fft.ifft2(np.tensordot(w, K, axes=1)).real
        if flat3:
            I = I + mI * (math.exp(m) - 1 - m - m * m / 2)
        return I, float(I.mean() / mI - 1)

    def score(I):
        C = im.contrast_spec(I)
        err = im.psd(C - C0)
        snr = im.psd(C) * cm.DOSE_PER_TILT * I.mean()
        return ({b: im.band(err, b) / pc for b in cm.BANDS}, {b: im.band(snr, b) for b in cm.BANDS})

    out = {"thickness_A": a.t, "drude_width_eV": gam, "rice_fraction_7p5_10": target, "mean_losses": m,
           "zero_loss_mean_I": mI, "snr_zero_loss": {b: im.band(psig, b) / pc for b in cm.BANDS},
           "L_in_nm": {}, "slits": {}, "shifts": {}}
    c1 = np.cumsum(s1)
    for name, h in SLITS.items():
        frac = 1.0 if math.isinf(h) else float(np.interp(h, EG, c1))
        out["L_in_nm"][name] = math.inf if frac >= 1 else L15 / 10 / (1 - frac)
        I, leak = image(h, flat3=math.isinf(h))
        e, s = score(I)
        out["slits"][name] = {"half_width_eV": h, "fraction_of_losses_passed": frac, "leak_over_zl": leak,
                              "mean_I": float(I.mean()), "err": e, "snr": s}
        print(f"slit {name:>4}: passes {frac:5.3f} of losses, leak/ZL {leak:.3f}, I {I.mean():.3f}  err " +
              " ".join(f"{b} {e[b]:.2g}" for b in cm.BANDS) + "  snr " + " ".join(f"{s[b]:.3g}" for b in cm.BANDS))
    # shifted window (drift or non-isochromaticity): error against the centred slit, and ZLP clipping
    sig = ZLP_FWHM / (2 * math.sqrt(2 * math.log(2)))
    for name, h in SLITS.items():
        if math.isinf(h):
            continue
        Ic, _ = image(h)
        Cc = im.contrast_spec(Ic)
        for d in SHIFTS:
            I, leak = image(h + d)
            err = im.psd(im.contrast_spec(I) - Cc)
            clip = float(norm.sf((h - d) / sig) + norm.cdf((-h - d) / sig))
            out["shifts"][f"{name}_{d:g}"] = {"err_vs_centred": {b: im.band(err, b) / pc for b in cm.BANDS},
                                              "zlp_clipped": clip, "leak_over_zl": leak}
    out["wall_s"] = time.perf_counter() - t0
    (cm.CACHE / f"energy_filter_t{a.t}.json").write_text(json.dumps(out, indent=1))
    print(f"Drude width {gam:.1f} eV; {out['wall_s']:.0f} s")


if __name__ == "__main__":
    main()
