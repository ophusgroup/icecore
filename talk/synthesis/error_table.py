"""Error of every grid cell over the shot noise of one tilt, in the 20, 7 and 3 A bands, split into the
part that repeats in every copy (systematic) and the part that does not (random).

    ~/data/icecore/forward/bin/py error_table.py [--rowc cell1000m_rowc]
                                                 [--rows cell1000s_rowb cell1000m_rowa] [--workers 8]

Reference: row (c) rung 5 (inelastic multislice, atomic water), seeds 1 and 2 (two water configurations).
Shot noise of one tilt: 1 / (3 e/A^2 <I_zlp>), the Poisson noise of a 3 e/A^2 energy-filtered image, as
a PSD of contrast c = I/<I> - 1 (flat in q). All PSDs are ring means with the rings of
forward/scripts/analyze_ladder.py (200 bins to 1.2 q_aperture), band means with icefwd.metrics.

Continuum-water rows (a), (b): the image is the same in every copy; the reference's water texture is not.
    total  = PSD(c_x - c_1)                                    (one copy against seed 1)
    sys    = PSD(c_x - (c_1 + c_2)/2) - S/2,  S = PSD((c_1 - c_2)/sqrt 2)     (talk/water estimator)
    random = total - sys
Row (c), rungs 1-4: each seed's image shares its water with that seed's reference, e_i = c_r(i) - c_5(i):
    total  = PSD(e_1),   random = PSD((e_1 - e_2)/sqrt 2),   sys = PSD((e_1 + e_2)/2) - random/2
Seed 2 of row (c) is imaged here from <rowc>/seed2 with icefwd.ladder.images (CPU), the same function
analyze_ladder.py used for the saved seed-1 images.
Writes error_table.json next to this script. Analysis only.
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import datetime
from pathlib import Path

import numpy as np
import scipy.fft as sfft
import torch

from icefwd import metrics as M
from icefwd.ladder import images
from icefwd.optics import Optics

HERE = Path(__file__).resolve().parent
RUNS = Path("~/data/icecore/forward/runs").expanduser()
DOSE = 3.0


def load_seed(d: Path, k: int):
    """One thickness of a saved seed, in the form icefwd.ladder.images takes (as analyze_ladder.load_seed)."""
    s = json.loads((d / "summary.json").read_text())
    lam = np.load(d / "lamella.npz")
    ew = np.load(d / "exit_waves.npz")
    lamella = {key: torch.from_numpy(lam[f"{key}_{k}"])[None] for key in ("V", "C", "S", "A", "Ain")
               if f"{key}_{k}" in lam.files}
    exit_waves = {v: [torch.from_numpy(ew[f"{v}_{k}"]) if f"{v}_{k}" in ew.files else None] for v in ("ms", "ms_in")}
    return dict(grid=dict(n=s["n"], extent=s["extent"], dx=s["dx"]), thicknesses=[s["thicknesses"][k]],
                sigma=s["sigma"], lamella=lamella, exit_waves=exit_waves)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rowc", default="cell1000m_rowc")
    ap.add_argument("--rows", nargs="*", default=["cell1000s_rowb", "cell1000m_rowa"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", default=str(HERE / "error_table.json"))
    a = ap.parse_args()
    W = a.workers

    rc = RUNS / a.rowc
    s = json.loads((rc / "seed1" / "summary.json").read_text())
    n, dx, ths = s["n"], s["dx"], s["thicknesses"]
    an = np.load(rc / "analysis.npz")
    optics = Optics()
    idx, qc, _ = M.ring_bins(n, dx, nbins=200, q_max=min(0.5 / dx, 1.2 * optics.q_aperture))
    nb = len(qc)
    norm = dx * dx / (n * n)
    bands = M.ALL_BANDS

    def ring(F):
        return M._ring_mean(np.abs(F) ** 2 * norm, idx, nb)[0]

    def band(p):
        return {b: float(M.band_mean(p, qc, lo, hi)) for b, (lo, hi) in bands.items()}

    def fft(x):
        return sfft.fft2(x, workers=W)

    out = dict(made=datetime.now().strftime("%Y-%m-%d %H:%M"), rowc=a.rowc, dose=DOSE,
               bands={b: [1 / hi, 1 / lo] for b, (lo, hi) in bands.items()},
               thicknesses_nm=[t / 10 for t in ths], shot=[], solvent=[], cells={}, rows={})
    rows = [t for t in a.rows if (RUNS / t / "images").is_dir()]
    out["rows"] = {"c": a.rowc, **{("b" if "rowb" in t else "a" if "rowa" in t else t): t for t in rows}}
    for k, t in enumerate(ths):
        T = int(t)
        shot = 1.0 / (DOSE * float(an[f"mean_I5_{T}"]))
        out["shot"].append(shot)
        c1 = {r: np.load(rc / "images" / f"r{r}_t{T}.npy").astype(np.float64) for r in range(1, 6)}
        ims2 = images(load_seed(rc / "seed2", k), optics, device="cpu")
        c2 = {r: M.contrast(ims2[(r, t)].cpu().numpy()).astype(np.float64) for r in range(1, 6)}
        del ims2
        F1, F2 = fft(c1[5]), fft(c2[5])
        S = ring(F1 - F2) / 2.0
        out["solvent"].append(band(S))
        Fm = 0.5 * (F1 + F2)
        # row (c), rungs 1-4
        for r in range(1, 5):
            e1, e2 = c1[r] - c1[5], c2[r] - c2[5]
            tot, rnd = ring(fft(e1)), ring(fft((e1 - e2) / math.sqrt(2.0)))
            sysp = ring(fft(0.5 * (e1 + e2))) - rnd / 2.0
            cell = out["cells"].setdefault(f"c{r}", dict(total=[], sys=[], random=[]))
            cell["total"].append(band(tot))
            cell["sys"].append(band(sysp))
            cell["random"].append(band(rnd))
        # continuum-water rows
        for tag in rows:
            row = [kk for kk, v in out["rows"].items() if v == tag][0]
            for r in range(1, 6):
                f = RUNS / tag / "images" / f"r{r}_t{T}.npy"
                if not f.exists():
                    continue
                Fx = fft(np.load(f).astype(np.float64))
                tot = ring(Fx - F1)
                sysp = ring(Fx - Fm) - S / 2.0
                cell = out["cells"].setdefault(f"{row}{r}", dict(total=[], sys=[], random=[]))
                cell["total"].append(band(tot))
                cell["sys"].append(band(sysp))
                cell["random"].append(band(tot - sysp))
        msg = " ".join(f"{key}:{v['total'][-1]['3A'] / shot:.2g}/{v['sys'][-1]['3A'] / shot:.2g}"
                       for key, v in out["cells"].items())
        print(f"{t / 10:.0f} nm shot {shot:.3f} | 3A total/sys over shot: {msg}", flush=True)
        Path(a.out).write_text(json.dumps(out, indent=1))
    print("wrote", a.out)


if __name__ == "__main__":
    main()
