"""Error of leaving out the change of focus through the lamella: rung 1 (projection) against rung 3 (CTF per slab).

    python depth_of_field.py [--run <forward run seed folder>] [--index 2 3 4]

Both rungs are linear (weak phase) images of the same slices, so their difference isolates the depth of field:
    rung 1:  I(q) = 2 sigma |H| sin(chi) V(q)
    rung 3:  I(q) = 2 sigma |H| [sin(chi) C(q) + cos(chi) S(q)]
with V, C, S the half spectra stored in lamella.npz (C and S weight each slice by cos and sin of the Fresnel
phase pi lambda q^2 d to the mid-plane). We report the band power of the difference relative to the rung 3
signal, which effects_table.py rescales to the rung 5 (absorptive multislice) signal and the shot noise.

Writes <out>/dof.json. CPU only; one thickness takes a few seconds.
"""
from __future__ import annotations

import argparse
import json
import zipfile
from pathlib import Path

import numpy as np

import common as cm


def load_member(npz_path: Path, key: str) -> np.ndarray:
    with zipfile.ZipFile(npz_path) as z, z.open(key + ".npy") as f:
        return np.lib.format.read_array(f)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", type=Path, default=cm.FORWARD_RUNS / "cell1000s_rowc" / "seed1")
    ap.add_argument("--index", type=int, nargs="+", default=[0, 1, 2, 3, 4, 5])
    ap.add_argument("--out", type=Path, default=cm.CACHE)
    a = ap.parse_args()
    summ = json.loads((a.run / "summary.json").read_text())
    n, extent, sigma = summ["n"], summ["extent"], summ["sigma"]
    dx = extent / n
    qy = np.fft.fftfreq(n, d=dx)[:, None]
    qx = np.fft.rfftfreq(n, d=dx)[None, :]
    q = np.sqrt(qx ** 2 + qy ** 2)
    ch = cm.chi(qx, qy)                                   # 3 um, Cs 2.7 mm
    q_ap = cm.APERTURE_MRAD * 1e-3 / cm.LAM
    amp = np.clip(0.5 - (q - q_ap) * extent, 0.0, 1.0)
    s, c = 2 * sigma * amp * np.sin(ch), 2 * sigma * amp * np.cos(ch)
    out = {}
    for i in a.index:
        t = summ["thicknesses"][i]
        V = load_member(a.run / "lamella.npz", f"V_{i}")
        C = load_member(a.run / "lamella.npz", f"C_{i}")
        S = load_member(a.run / "lamella.npz", f"S_{i}")
        r1 = s * V
        r3 = s * C + c * S
        res = {}
        for b, (lo, hi) in cm.BANDS.items():
            m = (q >= lo) & (q < hi)
            p_err = float(np.mean(np.abs(r3[m] - r1[m]) ** 2))
            p_sig = float(np.mean(np.abs(r3[m]) ** 2))
            res[b] = {"err_over_sig": p_err / p_sig,
                      "P_sig_r3": p_sig * dx * dx / n ** 2, "P_err": p_err * dx * dx / n ** 2}
        # ring means of error and signal power (ring width 1 / extent), for the incoherence plot
        dq = 1.0 / extent
        nb = int(1.3 / cm.RES_LIM[1] / dq) + 2
        idx = np.floor(q / dq).astype(int)
        ok = (idx > 0) & (idx < nb)
        cnt = np.maximum(np.bincount(idx[ok], minlength=nb), 1)
        num = np.bincount(idx[ok], (np.abs(r3 - r1) ** 2)[ok], minlength=nb) / cnt
        den = np.bincount(idx[ok], (np.abs(r3) ** 2)[ok], minlength=nb) / cnt
        res["radial"] = {"q": ((np.arange(nb) + 0.5) * dq).tolist(), "err": num.tolist(), "sig": den.tolist()}
        out[str(int(t))] = res
        print(f"t={t:.0f}  " + "  ".join(f"{b} {res[b]['err_over_sig']:.3g}" for b in cm.BANDS), flush=True)
    a.out.mkdir(parents=True, exist_ok=True)
    (a.out / "dof.json").write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
