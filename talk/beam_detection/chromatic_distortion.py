"""Energy filter: chromatic distortion of a 20 eV slit image, on one saved rung 5 exit wave (ESTIMATE).

    python chromatic_distortion.py --t 2000

The Selectris application note (v2.1, section 2.3) defines it: electrons of different energies land at slightly
different positions on the camera, so a mask hole is smeared like a small EELS spectrum. The datasheet (DS0352) gives
a maximum in percent, below 0.4% (Selectris) and 0.1% (Selectris X, 300 kV), and no energy range. Model: the shift at
distance r from the field centre is p r dE / E_range along r, with the spec p reached either over the 10 eV from the
zero-loss peak (ZLP) to the slit edge, or over the full 20 eV slit. Two parts, added coherently:
* ZLP: its own width (Gaussian, 0.7 eV FWHM X-FEG, 0.3 eV cold FEG) smears the whole image along r;
* passed losses: their image (energy_filter.py model) shifts by its mean energy and smears the same way.
Error: band power of (with - without distortion) over the shot noise power of one tilt of the zero-loss image, averaged
over the 1 um field. Per-particle alignment removes neither part.
Writes chromatic_distortion_t<t>.json in $ICECORE_DATA/talk/beam_detection.
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np

import common as cm
import energy_filter as ef
from effects import Imager

HALF = 10.0                                        # eV, half width of the 20 eV slit
SPECS = {"Selectris": 0.004, "Selectris X": 0.001}
RANGES = (10.0, 20.0)                              # eV over which the spec is reached (NOT given by the vendor)
FWHM = {"X-FEG": 0.7, "cold FEG": 0.3}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=int, default=2000)
    a = ap.parse_args()
    s1 = ef.spectrum(ef.fit_width()[0])
    m = a.t / ef.L15
    f = np.load(cm.CACHE / "waves" / f"cell1000s_rowc_seed1_t{a.t}.npz")
    im = Imager(f["spec"], float(f["extent"]), float(f["lam"]))
    I0 = im.intensity(im.H())
    pc = 1.0 / (cm.DOSE_PER_TILT * I0.mean())
    w = m * ef.anchor_weights(s1, HALF)            # two losses need over 15 eV, outside this slit
    L = np.zeros(im.q.shape, complex)
    for wi, dE in zip(w, ef.ANCHORS):
        if wi == 0:
            continue
        fd = cm.DEFOCUS - cm.CC * dE / cm.E0 * ef.REL
        env = np.zeros_like(im.q)
        for u in np.linspace(-a.t / 2, a.t / 2, 5):
            dchi = 2 * math.pi * im.lam * im.q * (cm.CS * im.lam ** 2 * im.q ** 2 - (fd + u))
            env += ef.lorentz_ft(np.abs(dchi) / im.lam, dE / ef.GMV2) / 5
        L += wi * np.fft.fft2(im.intensity(im.H(defocus=fd))) * env
    tot = I0.mean() + L[0, 0].real / I0.size       # mean of the slit image
    Z, L = np.fft.fft2(I0) / tot, L / tot          # contrast spectra (the q = 0 bin is not used)
    k = im.dx ** 2 / im.m ** 2
    zz, ll = im.ring(np.abs(Z) ** 2 * k), im.ring(np.abs(L) ** 2 * k)
    zl = im.ring((Z.conj() * L).real * k)
    passed = (ef.EG < HALF) & (s1 > 0)
    e_loss = float((ef.EG * s1)[passed].sum() / s1[passed].sum())

    n = 48
    x = (np.arange(n) + 0.5) / n * cm.FIELD_A - cm.FIELD_A / 2
    r = np.sqrt(x[:, None] ** 2 + x[None, :] ** 2).ravel()
    cphi = np.cos((np.arange(32) + 0.5) / 32 * math.pi)      # angle between q and the shift, by symmetry 0 to pi
    out = {"thickness_A": a.t, "mean_passed_loss_eV": e_loss, "cases": {}}
    for spec, p in SPECS.items():
        for rng in RANGES:
            for gun, fw in FWHM.items():
                sig = fw / (2 * math.sqrt(2 * math.log(2)))
                tr, zo, lo = (np.zeros(im.nb) for _ in range(3))
                for j, q in enumerate(im.centers):
                    if q > 0.45:
                        break
                    b = 2 * math.pi * q * p / rng * np.outer(r, cphi)        # phase per eV
                    G, c = np.exp(-0.5 * (b * sig) ** 2), np.cos(b * e_loss)
                    zo[j] = zz[j] * np.mean((1 - G) ** 2)
                    lo[j] = ll[j] * np.mean(1 + G ** 2 - 2 * G * c)
                    tr[j] = zo[j] + lo[j] + 2 * zl[j] * np.mean((G - 1) * (G * c - 1))
                key = f"{spec}, {rng:g} eV, {gun}"
                out["cases"][key] = {nm: {bd: im.band(v, bd) / pc for bd in cm.BANDS}
                                     for nm, v in (("total", tr), ("zlp", zo), ("losses", lo))}
                print(f"{key:34s}", "  ".join(f"{nm} " + " / ".join(f"{v:.2g}" for v in d.values())
                                              for nm, d in out["cases"][key].items()))
    (cm.CACHE / f"chromatic_distortion_t{a.t}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
