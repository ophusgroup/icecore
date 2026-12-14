"""Check benchmark runs from two machines before taking differences between them.

    python check_rows.py --pair cell1000m_rowc cell1000s_rowc --pair cell1000m_rowa cell1000s_rowb

For every run: the scene fingerprint from seed1/summary.json (it must be the same for all runs).
For every pair: the difference of the rung 5 contrast images at 25 and 100 nm, as a correlation and as
error power in the 20 A and 4 A bands over the counting noise of one tilt (same definitions as
lamella_errors.py). A pair of the same row on two machines gives the machine difference; a pair of
rows (a) and (b) gives the bead error, which must be far above it. CPU, a few seconds per pair.
"""
from __future__ import annotations

import argparse
import json

import numpy as np

import common as C
from lamella_errors import mean_zlp, psd_t, run_dir


def fingerprint(tag):
    f = run_dir(tag) / "seed1" / "summary.json"
    if not f.exists():
        return None
    s = json.loads(f.read_text())
    fp = s.get("scene_fingerprint", {})
    code = fp.get("code", {})
    return {"row": s.get("row"), "instances_sha1": fp.get("instances_sha1"),
            "cellscene.py": code.get("cellscene.py"), "water.py": code.get("water.py"),
            "dx": s.get("dx"), "n": s.get("n"), "slice_A": s.get("slice_A")}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pair", nargs=2, action="append", required=True, metavar=("RUN1", "RUN2"),
                    help="two run tags under forward/runs, or paths")
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--nbins", type=int, default=240)
    args = ap.parse_args()

    tags = list(dict.fromkeys(t for p in args.pair for t in p))
    fps = {t: fingerprint(t) for t in tags}
    for t, fp in fps.items():
        print(f"{t:18s} {fp}")
    keys = ("instances_sha1", "cellscene.py", "water.py", "dx", "n", "slice_A")
    ref = next((fp for fp in fps.values() if fp), None)
    same = all(fp and all(fp[k] == ref[k] for k in keys) for fp in fps.values())
    print("scene and grid identical for all runs:", same)

    src, zlp = mean_zlp()
    out = {"zlp_source": src, "fingerprints": fps, "same_scene": same, "pairs": []}
    for r1, r2 in args.pair:
        for t in (250, 1000):
            f1 = run_dir(r1) / "images" / f"r5_t{t}.npy"
            f2 = run_dir(r2) / "images" / f"r5_t{t}.npy"
            if not (f1.exists() and f2.exists()):
                print(f"{r1} - {r2}  t = {t / 10:g} nm: image missing")
                continue
            a, b = np.load(f1).astype(np.float64), np.load(f2).astype(np.float64)
            dx = (fps[r1] or ref)["dx"]
            idx, q = C.ring(a.shape[0], dx, q_max=0.5, nbins=args.nbins)
            nb = len(q)
            err = psd_t(a - b, dx, idx, nb, args.device)
            sig = psd_t(b, dx, idx, nb, args.device)
            I = zlp[float(t)] if zlp else C.zlp_mean(t)
            P = 1.0 / (C.DOSE * I)
            corr = float(np.corrcoef(a.ravel(), b.ravel())[0, 1])
            row = {"run1": r1, "run2": r2, "t_A": t, "corr": corr, "P_count": P}
            for band in C.BANDS:
                row[f"err_{band}"] = C.band_mean(err, q, band) / P
                row[f"sig_{band}"] = C.band_mean(sig, q, band) / P
            out["pairs"].append(row)
            print(f"{r1} - {r2}  t = {t / 10:g} nm  corr {corr:.6f}  "
                  f"20 A: err {row['err_20A']:.2e} sig {row['sig_20A']:.2e}  "
                  f"4 A: err {row['err_4A']:.2e} sig {row['sig_4A']:.2e}  (of P_count)", flush=True)
    f = C.OUT / "check_rows.json"
    f.write_text(json.dumps(out, indent=1))
    print("wrote", f)


if __name__ == "__main__":
    main()
