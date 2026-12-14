"""The benchmark grid without an objective aperture: do any first-crossing thicknesses move?

    python scripts/grid_aperture.py --ref cell1000mip_rowc \
        --rows c=cell1000mip_rowc b=cell1000mip_rowb a=cell1000mip_rowa [--aperture 0]

Re-images seed 1 of every row, rungs 1 to 5, with the given objective aperture (mrad; 0 = none,
everything up to the 26.5 mrad band limit) from the saved lamella and exit waves, on the CPU.
Without an aperture the electrons the run removed past the band limit still reach the camera, so
they are added back as a flat background (aperture_effect.py shows a structured add-back differs
from flat by under 2e-9 of the shot noise in the bands):

  rung 5   zero-loss electrons lost past the band limit, <I5> (1 / <I4> - 1)
  rung 4   elastic electrons lost past the band limit, 1 - <I4>
  rung 2   1 - <I2> (the phase grating loses them through the band-limit absorption and the
           anti-aliasing cut)
  rungs 1, 3  nothing: the linear models keep every electron by construction

Then the grid as grid.py computes it: contrast images, error power against rung 5 of the
reference row in each band, first crossing (log-log interpolation) of 10%, 30% and 100% of the
shot noise power of one tilt, 1 / (D <I5 of the reference>), with the add-back in <I5>. The
10 mrad grid is recomputed the same way from the saved images. Writes
runs/<ref>/grid_aperture<ap>.json and figs/aperture_effect/grid_aperture<ap>.md.
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

import numpy as np
import torch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from icefwd import metrics as M  # noqa: E402
from icefwd.ladder import images  # noqa: E402
from icefwd.optics import Optics  # noqa: E402
from icefwd.paths import RUNS  # noqa: E402
from analyze_ladder import load_seed  # noqa: E402
from grid import t_max, COL_NAME, ROW_NAME  # noqa: E402

FIG = HERE.parent / "figs" / "aperture_effect"
LEVELS = (0.1, 0.3, 1.0)
RUNGS = (1, 2, 3, 4, 5)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--rows", nargs="+", required=True)
    ap.add_argument("--aperture", type=float, default=0.0)
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--threads", type=int, default=8)
    args = ap.parse_args()
    torch.set_num_threads(args.threads)
    rows = dict(a.split("=", 1) for a in args.rows)
    optics = Optics(aperture_mrad=args.aperture if args.aperture > 0 else 1e4)
    t0 = time.time()
    contrast = {}          # (aperture label, row, rung, t) -> contrast image
    means = {}
    th = None
    for row, tag in rows.items():
        sd = sorted((RUNS / tag).glob("seed*"))[0]
        res, s = load_seed(sd)
        th = s["thicknesses"]
        n, dx = s["n"], s["dx"]
        ims = images(res, optics, device="cpu", rungs=RUNGS)
        for t in th:
            I4 = float(ims[(4, t)].mean())
            I5 = float(ims[(5, t)].mean())
            I2 = float(ims[(2, t)].mean())
            add = {1: 0.0, 3: 0.0, 2: 1.0 - I2, 4: 1.0 - I4, 5: I5 * (1.0 / I4 - 1.0)}
            if args.aperture > 0:
                add = {r: 0.0 for r in RUNGS}
            for r in RUNGS:
                img = ims[(r, t)].numpy().astype(np.float64)
                m = img.mean() + add[r]
                contrast[("open", row, r, t)] = ((img - img.mean()) / m).astype(np.float32)
                means[(row, r, t)] = dict(mean=float(img.mean()), addback=add[r])
            for r in RUNGS:
                contrast[("10", row, r, t)] = np.load(RUNS / tag / "images" / f"r{r}_t{int(t)}.npy")
        del res, ims
        print(f"row {row} imaged ({time.time() - t0:.0f} s)", flush=True)
    tnm = np.array(th) / 10
    idx, qc, _ = M.ring_bins(n, dx, nbins=300, q_max=max(hi for _, hi in M.ALL_BANDS.values()) * 1.05)
    nb = len(qc)
    ref_tag = args.ref
    A = dict(np.load(RUNS / ref_tag / "analysis.npz"))
    ref_row = next(r for r, tg in rows.items() if tg == ref_tag)
    shot = {"10": [1.0 / (args.dose * float(A[f"mean_I5_{int(t)}"])) for t in th],
            "open": [1.0 / (args.dose * (means[(ref_row, 5, t)]["mean"] + means[(ref_row, 5, t)]["addback"])) for t in th]}
    out = dict(ref=ref_tag, aperture_mrad=args.aperture, dose=args.dose, levels=list(LEVELS),
               thicknesses_nm=tnm.tolist(), shot_psd=shot, means={f"{k[0]}{k[1]}_t{int(k[2])}": v for k, v in means.items()},
               cells={})
    changes = []
    for row in rows:
        for r in RUNGS:
            if row == ref_row and r == 5:
                continue
            cell = {}
            for lab in ("10", "open"):
                psd = [M.radial_psd(contrast[(lab, row, r, t)].astype(np.float64) - contrast[(lab, ref_row, 5, t)], dx, idx, nb) for t in th]
                for band, (lo, hi) in M.BANDS.items():
                    err = np.maximum([M.band_mean(p, qc, lo, hi) for p in psd], 1e-30)
                    d = cell.setdefault(band, {}).setdefault(lab, dict(error_over_shot=(err / np.array(shot[lab])).tolist()))
                    for lev in LEVELS:
                        v, flag = t_max(tnm, err, [lev * s_ for s_ in shot[lab]])
                        d[f"t_{lev:g}"] = [v, flag]
            for band in M.BANDS:
                for lev in LEVELS:
                    a, b = cell[band]["10"][f"t_{lev:g}"], cell[band]["open"][f"t_{lev:g}"]
                    moved = (a[1] != b[1]) or (a[1] == "" and abs(np.log(b[0] / a[0])) > np.log(1.1))
                    if moved:
                        changes.append(dict(cell=f"{row}{r}", band=band, level=lev, at_10mrad=a, open=b))
            out["cells"][f"{row}{r}"] = cell
    out["changes_over_10pct"] = changes
    out["wall_s"] = time.time() - t0
    label = "none" if args.aperture == 0 else f"{args.aperture:g}"
    (RUNS / ref_tag / f"grid_aperture{label}.json").write_text(json.dumps(out, indent=1))

    def fmt(v):
        x, flag = v
        return f"{flag}{x:.0f}" if flag else f"{x:.0f}"

    FIG.mkdir(parents=True, exist_ok=True)
    lines = [f"First thickness (nm) where the error against rung 5 of `{ref_tag}` reaches 10% / 30% / 100% "
             f"of the shot noise power of one tilt ({args.dose:g} e/Å², zero-loss): 10 mrad aperture → "
             f"{'no aperture, lost electrons added back flat' if args.aperture == 0 else f'{args.aperture:g} mrad'}. "
             "'>' passes at 800 nm, '<' fails at 25 nm. Seed 1 of each row, coherent imaging.", ""]
    for band in M.BANDS:
        lines += [f"**{M.BAND_LABEL[band]}**", "", "| Row | " + " | ".join(COL_NAME[c].replace("\n", " ") for c in RUNGS) + " |",
                  "|---" * (len(RUNGS) + 1) + "|"]
        for row in sorted(rows, reverse=True):
            cells = []
            for r in RUNGS:
                c = out["cells"].get(f"{row}{r}")
                if c is None:
                    cells.append("reference")
                    continue
                a = " / ".join(fmt(c[band]["10"][f"t_{lev:g}"]) for lev in LEVELS)
                b = " / ".join(fmt(c[band]["open"][f"t_{lev:g}"]) for lev in LEVELS)
                cells.append(f"{a} → {b}")
            lines.append(f"| ({row}) {ROW_NAME[row].replace(chr(10), ' ')} | " + " | ".join(cells) + " |")
        lines.append("")
    lines.append(f"Cells whose first crossing moves by more than 10%: {len(changes)}.")
    for c in changes:
        lines.append(f"- {c['cell']} {c['band']} at {c['level']:g}: {fmt(c['at_10mrad'])} → {fmt(c['open'])} nm")
    (FIG / f"grid_aperture{label}.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))
    print(f"wall {out['wall_s']:.0f} s")


if __name__ == "__main__":
    main()
