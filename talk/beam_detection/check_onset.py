"""Sensitivity of the slit sweep to the onset of the energy losses: python check_onset.py --t 2000

energy_filter.py starts the losses of ice at 7.5 eV. The Selectris application note (v2.1) says the plasmon peak
starts around 6 to 7 eV. Here losses above 7.5 eV keep Rice's mean free path (395 nm, 15 eV slit) and his 15 to 20 eV
ratio, and a lower onset adds losses below 7.5 eV, which a 15 eV slit passes. One loss per electron (enough below
12 eV). "+1.5" is a window shifted by the datasheet drift limit. Writes energy_onset_t<t>.json.
"""
from __future__ import annotations

import argparse
import json
import math

import numpy as np

import common as cm
import energy_filter as ef
from effects import Imager

ANCHORS = np.array([6.25, 7.25, 8.5, 9.75, 11.25])
WINDOWS = {"20": 10.0, "20+1.5": 11.5, "15": 7.5, "15+1.5": 9.0, "10": 5.0, "10+1.5": 6.5}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--t", type=int, default=2000)
    t = ap.parse_args().t
    f = np.load(cm.CACHE / "waves" / f"cell1000s_rowc_seed1_t{t}.npz")
    im = Imager(f["spec"], float(f["extent"]), float(f["lam"]))
    I0 = im.intensity(im.H())
    C0 = im.contrast_spec(I0)
    pc = 1.0 / (cm.DOSE_PER_TILT * I0.mean())
    K = []
    for dE in ANCHORS:
        fd = cm.DEFOCUS - cm.CC * dE / cm.E0 * ef.REL
        env = np.zeros_like(im.q)
        for u in np.linspace(-t / 2, t / 2, 5):
            dchi = 2 * math.pi * im.lam * im.q * (cm.CS * im.lam ** 2 * im.q ** 2 - (fd + u))
            env += ef.lorentz_ft(np.abs(dchi) / im.lam, dE / ef.GMV2) / 5
        K.append(np.fft.fft2(im.intensity(im.H(defocus=fd))) * env)
    K = np.array(K)
    EG, ef.ANCHORS = ef.EG, ANCHORS
    out = {}
    for onset in (7.5, 7.0, 6.5, 6.0):
        ef.E_GAP = onset                           # the fitted width depends only on the spectrum above 7.5 eV
        gs = np.linspace(3, 30, 271)
        fr = []
        for g in gs:
            s = ef.spectrum(g)
            fr.append(s[(EG >= 7.5) & (EG < 10)].sum() / s[EG >= 7.5].sum())
        s = ef.spectrum(float(np.interp(1 - ef.L15 / ef.L20, fr, gs)))
        m = t / ef.L15 / s[EG >= 7.5].sum()
        out[f"{onset:g}"] = {}
        for name, hi in WINDOWS.items():
            I = I0 + np.fft.ifft2(np.tensordot(m * ef.anchor_weights(s, hi), K, axes=1)).real
            e = im.psd(im.contrast_spec(I) - C0)
            err = {b: im.band(e, b) / pc for b in cm.BANDS}
            out[f"{onset:g}"][name] = {"leak_over_zl": float(I.mean() / I0.mean() - 1), "err": err}
            print(f"t {t} onset {onset} slit {name:>6}", " / ".join(f"{v:.2g}" for v in err.values()))
    (cm.CACHE / f"energy_onset_t{t}.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
