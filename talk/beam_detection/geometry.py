"""Tilt geometry: the defocus gradient across a tilted field and the longer path at high tilt.

    python geometry.py [--waves DIR] [--effects DIR]

Defocus gradient. At tilt theta the defocus across the field changes by x tan(theta), so over a field of
width W (across the tilt axis) the defocus error of a twin that uses one defocus per tilt is uniform in
+-W tan(theta) / 2. We average the error power P_err(delta) measured by effects.py (cell1000 exit waves,
both signs of delta) over the field and over a +-60 deg tilt series in 3 deg steps.

Longer path. At 60 deg the path through a lamella of thickness t is 2t. The nested lamellae share their
mid-plane, so the image of lamella 2t against lamella t is the error of a twin that keeps the untilted path.
Counting noise is that of the 2t image.

Writes <out>/geometry.json. CPU only, under a minute.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

import common as cm
from effects import Imager


def field_mean(perr, half_width):
    """Mean of P_err(delta) for delta uniform in [-half_width, half_width]; perr = (deltas, values).

    Interpolates log P_err against log |delta| for each sign, and as delta^2 below the smallest delta."""
    if half_width <= 0:
        return 0.0
    d, v = perr
    x = np.linspace(-half_width, half_width, 801)
    out = np.zeros_like(x)
    for sg in (1, -1):
        m = (np.sign(d) == sg) & (v > 0)
        ds, vs = np.abs(d[m]), v[m]
        o = np.argsort(ds)
        ds, vs = ds[o], vs[o]
        xm = np.sign(x) == sg
        ax = np.abs(x[xm])
        y = np.exp(np.interp(np.log(np.maximum(ax, 1e-9)), np.log(ds), np.log(vs)))
        small = ax < ds[0]
        y[small] = vs[0] * (ax[small] / ds[0]) ** 2
        out[xm] = y
    return float(np.mean(out))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--waves", type=Path, default=cm.CACHE / "waves")
    ap.add_argument("--effects", type=Path, default=cm.CACHE / "effects")
    ap.add_argument("--tag", default="cell1000s_rowc_seed1")
    ap.add_argument("--field", type=float, default=cm.FIELD_A)
    ap.add_argument("--out", type=Path, default=cm.CACHE)
    a = ap.parse_args()
    tilts = np.arange(-cm.TILT_MAX_DEG, cm.TILT_MAX_DEG + 0.1, cm.TILT_STEP_DEG)
    sec = 1 / np.cos(np.radians(tilts))
    out = {"tilts_deg": tilts.tolist(), "mean_path_factor": float(sec.mean()),
           "field_A": a.field, "gradient": {}, "path60": {}}
    # ---- defocus gradient
    for fn in sorted(a.effects.glob("effects_t*.json")):
        r = json.loads(fn.read_text())
        t = r["thickness_A"]
        pc = r["P_count"]
        row = {}
        for b in cm.BANDS:
            items = sorted((float(k), v[b]) for k, v in r["defocus_error"].items())
            d = np.array([x for x, _ in items] + [0.0])
            v = np.array([y for _, y in items] + [0.0])
            o = np.argsort(d)
            perr = (d[o], v[o])
            per_tilt = [field_mean(perr, 0.5 * a.field * abs(math.tan(math.radians(th)))) / pc for th in tilts]
            row[b] = {"series_mean": float(np.mean(per_tilt)), "at30": per_tilt[list(tilts).index(30.0)],
                      "at60": per_tilt[list(tilts).index(60.0)], "per_tilt": per_tilt}
        out["gradient"][str(t)] = row
        print(f"gradient t={t}: 20A mean {row['20A']['series_mean']:.3g} (30: {row['20A']['at30']:.3g}, "
              f"60: {row['20A']['at60']:.3g});  4A mean {row['4A']['series_mean']:.3g}")
    # ---- longer path at 60 deg: lamella 2t against lamella t
    files = {int(np.load(p)["thickness"]): p for p in a.waves.glob(f"{a.tag}_t*.npz")}
    for t in sorted(files):
        if 2 * t not in files:
            continue
        f1, f2 = np.load(files[t]), np.load(files[2 * t])
        im1 = Imager(f1["spec"], float(f1["extent"]), float(f1["lam"]))
        H = im1.H()
        I1 = im1.intensity(H)
        im2 = Imager(f2["spec"], float(f2["extent"]), float(f2["lam"]))
        I2 = im2.intensity(H)
        C1, C2 = im1.contrast_spec(I1), im1.contrast_spec(I2)
        pe = im1.psd(C2 - C1)
        pc = 1.0 / (cm.DOSE_PER_TILT * I2.mean())
        row = {b: im1.band(pe, b) / pc for b in cm.BANDS}
        row["mean_I_t"], row["mean_I_2t"] = float(I1.mean()), float(I2.mean())
        out["path60"][str(t)] = row
        print(f"path t={t} -> {2 * t}: 20A {row['20A']:.3g}  4A {row['4A']:.3g}  <I> {I1.mean():.3f} -> {I2.mean():.3f}")
    (a.out / "geometry.json").write_text(json.dumps(out, indent=1))
    print("mean path factor over the tilt series:", round(out["mean_path_factor"], 3))


if __name__ == "__main__":
    main()
