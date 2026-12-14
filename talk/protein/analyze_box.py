"""Error spectra of the box study against the all-atom multislice of the same target.

    python analyze_box.py box_proteasome_20S_n1024_L256 [--t 2000]

For every wave w in the box file:
  rel_<w>     exit wave: PSD(psi_w - psi_all) / PSD(psi_all - <psi_all>), as forward hydrogen_study
  img_<w>     image (benchmark optics): PSD per unit window area of c_w - c_all inside the target
              window (instance radius, 20 A cosine edge, as talk/noise), in A^2
  ratio_<w>   img_<w> / P_count, with P_count = 1 / (D <I_zlp>(t)) the counting noise of one tilt
              at D = 3 e/A^2 through a lamella of thickness t (default 200 nm)
Thresholds (noise slide): 1 for one tomogram (20 A band), 1/N = 1e-4 for an average of N particles (4 A band).
Writes $ICECORE_DATA/talk/protein/<name>_errors.npz and prints band means.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

import common as C
from lamella_errors import mean_zlp


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("name")
    ap.add_argument("--t", type=float, default=2000.0, help="lamella thickness for <I_zlp> (A)")
    ap.add_argument("--q-max", type=float, default=0.5)
    args = ap.parse_args()
    d = np.load(C.OUT / f"{args.name}.npz")
    info = json.loads(str(d["info"]))
    n, box, dx = info["n"], info["box"], info["dx"]
    idx, q = C.ring(n, dx, q_max=args.q_max)
    nb = len(q)
    ref = d["all"]
    src, zlp = mean_zlp()
    I = zlp[float(args.t)] if zlp and float(args.t) in zlp else C.zlp_mean(args.t)
    P_count = 1.0 / (C.DOSE * I)
    w = C.window(n, dx, box / 2, box / 2, info["radius"])
    z_exit = info["z1"]
    c_ref = C.image(ref, n, box, z_exit)
    out = dict(q=q, P_count=P_count, zlp=I, zlp_source=src, t=args.t, info=json.dumps(info),
               sig_wave=C.psd(ref - ref.mean(), dx, idx, nb), sig_img=C.window_psd(c_ref, w, dx, idx, nb))
    print(f"{info['target']}  P_count {P_count:.3f} A^2 (t = {args.t / 10:g} nm, <I_zlp> {I:.3f} from {src})")
    print(f"  {'':8s} {'rel 20A':>9s} {'rel 8A':>9s} {'rel 4A':>9s}   {'err/Pc 20A band':>15s} {'err/Pc 4A band':>15s}")
    for k in d.files:
        if k in ("info", "all"):
            continue
        rel = C.psd(d[k] - ref, dx, idx, nb) / out["sig_wave"]
        img = C.window_psd(C.image(d[k], n, box, z_exit) - c_ref, w, dx, idx, nb)
        out[f"rel_{k}"], out[f"img_{k}"], out[f"ratio_{k}"] = rel, img, img / P_count
        at = {r: float(np.interp(1 / r, q, rel)) for r in (20, 8, 4)}
        b20, b4 = C.band_mean(img, q, "20A") / P_count, C.band_mean(img, q, "4A") / P_count
        out[f"band20A_{k}"], out[f"band4A_{k}"] = b20, b4
        print(f"  {k:8s} {at[20]:9.2e} {at[8]:9.2e} {at[4]:9.2e}   {b20:15.2e} {b4:15.2e}")
    s20, s4 = C.band_mean(out["sig_img"], q, "20A") / P_count, C.band_mean(out["sig_img"], q, "4A") / P_count
    print(f"  signal of the target in its window / P_count: 20 A band {s20:.2e}, 4 A band {s4:.2e}")
    np.savez(C.OUT / f"{args.name}_errors.npz", **out)


if __name__ == "__main__":
    main()
