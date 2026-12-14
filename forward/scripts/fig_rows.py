"""Images of the three sample representations side by side, and their differences from the reference.

    python scripts/fig_rows.py --ref cell1000s_rowc --rows c=cell1000s_rowc b=cell1000s_rowb a=cell1000s_rowa

For each lamella thickness in --thick (nm): the rung-5 contrast image (absorptive multislice, zero-loss
attenuation, 10 mrad, 3 um underfocus, no noise) of each row, cropped around the reference target
and low-passed to --res A, then each row minus the reference on one shared grey scale. Writes
figs/grid/rows_images.png.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from icefwd import style
from icefwd.paths import RUNS

FIG = Path(__file__).resolve().parents[1] / "figs" / "grid"
ROW_NAME = {"a": "Residue beads,\ncontinuum water", "b": "Atomic proteins,\ncontinuum water",
            "c": "Atomic proteins,\natomic water"}


def lowpass(img, dx, q_max):
    n = img.shape[0]
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-0.5 * (qq / q_max) ** 2)).real


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--rows", nargs="+", required=True)
    ap.add_argument("--thick", type=float, nargs="+", default=[50.0, 400.0])
    ap.add_argument("--crop", type=float, default=400.0, help="field of view (A)")
    ap.add_argument("--res", type=float, default=8.0, help="Gaussian low-pass (A)")
    ap.add_argument("--out", default=None, help="figure folder (default figs/grid)")
    args = ap.parse_args()
    rows = dict(a.split("=", 1) for a in args.rows)
    order = [r for r in ("c", "b", "a") if r in rows]
    ref_root = RUNS / args.ref
    A = dict(np.load(ref_root / "analysis.npz"))
    s0 = json.loads((sorted(ref_root.glob("seed*"))[0] / "summary.json").read_text())
    dx = s0["dx"]
    style.set_grid(s0["n"], dx, s0.get("slice_A"))
    tx, ty = (float(A["target"][0]), float(A["target"][1])) if "target" in A else (0.5 * s0["extent"],) * 2

    def prep(tag, t):
        img = np.load(RUNS / tag / "images" / f"r5_t{int(10 * t)}.npy")    # saved as contrast
        m = img.shape[0]
        img = np.roll(img, (int(round(m / 2 - tx / dx)), int(round(m / 2 - ty / dx))), axis=(0, 1))
        img = lowpass(img, dx, 1.0 / args.res)
        w = int(args.crop / dx) // 2
        return img[m // 2 - w:m // 2 + w, m // 2 - w:m // 2 + w]

    style.apply()
    ncol = 2 * len(order) - 1
    fig, axs = plt.subplots(len(args.thick), ncol, figsize=(3.4 * ncol, 3.6 * len(args.thick)), squeeze=False)
    for i, t in enumerate(args.thick):
        ims = {r: prep(rows[r], t) for r in order}
        ref = ims["c"]
        lim = 3 * ref.std()
        for j, r in enumerate(order):
            ax = axs[i, j]
            ax.imshow(ims[r].T, cmap="gray", vmin=-lim, vmax=lim, origin="lower")
            if i == 0:
                ax.set_title(ROW_NAME[r], fontsize=15)
        for j, r in enumerate(order[1:]):
            ax = axs[i, len(order) + j]
            ax.imshow((ims[r] - ref).T, cmap="gray", vmin=-lim, vmax=lim, origin="lower")
            if i == 0:
                ax.set_title(f"({r}) minus ({'c'})", fontsize=15)
        axs[i, 0].set_ylabel(f"{t:g} nm", fontsize=17)
    for ax in axs.ravel():
        ax.set_xticks([])
        ax.set_yticks([])
        for sp in ax.spines.values():
            sp.set_visible(False)
    fig.subplots_adjust(wspace=0.04, hspace=0.06, bottom=0.07)
    fig.text(0.01, 0.01, f"Absorptive multislice, 10 mrad, 3 µm underfocus, no noise. "
             f"{args.crop:g} Å field around the 20S proteasome, low-passed to {args.res:g} Å. "
             f"Differences share the grey scale of the images.", fontsize=12, color=style.INK2)
    out = Path(args.out) if args.out else FIG
    out.mkdir(parents=True, exist_ok=True)
    style.save(fig, out / "rows_images.png")


if __name__ == "__main__":
    main()
