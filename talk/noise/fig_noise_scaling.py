"""Noise power of one tilt image against lamella thickness, in the 20 A and 4 A bands.

    python fig_noise_scaling.py <tag> [--out PNG] [--dose 3]

Reads $ICECORE_DATA/talk/noise/<tag>_terms.npz from noise_terms.py.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "forward"))
from icefwd import style as S            # noqa: E402

import matplotlib.pyplot as plt          # noqa: E402

DATA = Path(os.environ.get("ICECORE_DATA", "~/data/icecore")).expanduser()
TALK = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/noise")
C_COUNT, C_SOLV, C_CELL, C_TGT = S.INK, S.CAT[0], S.CAT[1], "#9a9a9a"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dose", type=float, default=3.0, help="dose per tilt (e/A^2)")
    ap.add_argument("--note", default="")
    ap.add_argument("--target", action="store_true", help="draw the target signal")
    args = ap.parse_args()
    d = np.load(DATA / "talk" / "noise" / f"{args.tag}_terms.npz")
    t = d["thicknesses"] / 10.0
    I = d["mean_I"]
    S.apply()
    fig, axs = plt.subplots(1, 2, figsize=(15, 4.9), sharey=True)
    for ax, (b, label) in zip(axs, (("20A", "Near 20 Å (16–25 Å)"), ("4A", "Near 4 Å (3.2–5 Å)"))):
        cnt = 1.0 / (args.dose * I)
        sol = d[f"band{b}_solvent"]
        cell = d[f"band{b}_cell"]
        ax.plot(t, cnt, "-o", color=C_COUNT, label=f"Counting, {args.dose:g} e/Å² per tilt")
        ax.plot(t, sol, "-o", color=C_SOLV, label="Solvent")
        ax.plot(t, cell, "-o", color=C_CELL, label="Crowding")
        if args.target:
            tg = np.median(d[f"band{b}_target"])
            ax.axhline(tg, color=C_TGT, lw=6, alpha=0.5, label="Target signal")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(0.01, 10.0)
        ax.set_yticks([0.01, 0.1, 1, 10])
        ax.set_yticklabels(["0.01", "0.1", "1", "10"])
        ax.set_xlim(20, 1000)
        ax.set_xticks([25, 50, 100, 200, 400, 800])
        ax.set_xticklabels(["25", "50", "100", "200", "400", "800"])
        ax.minorticks_off()
        ax.set_xlabel("Lamella thickness (nm)")
        ax.set_title(label)
    axs[0].set_ylabel("Noise power (Å²)")
    # direct labels with the scaling, at the right end of the 4 A panel (same colours in both panels)
    ax = axs[1]
    ends = {"cnt": 1.0 / (args.dose * I[-1]), "sol": d["band4A_solvent"][-1], "cell": d["band4A_cell"][-1]}
    yl = dict(ends)
    if yl["cell"] / yl["sol"] < 2.2:                     # keep the two lower labels apart on the log axis
        g = np.sqrt(2.2 * yl["sol"] / yl["cell"])
        yl["cell"] *= g
        yl["sol"] /= g
    for key, text, col in (("cnt", f"Counting, {args.dose:g} e/Å² per tilt\n$\\propto e^{{t/L}}$ / dose", C_COUNT),
                           ("cell", "Crowding $\\propto t$", C_CELL), ("sol", "Solvent $\\propto t$", C_SOLV)):
        ax.text(1.04, yl[key], text, color=col, fontsize=17, va="center", ha="left",
                transform=ax.get_yaxis_transform(), clip_on=False)
    fig.text(0.06, 1.0, "300 kV, energy filtered, 3 µm underfocus at the mid-plane", fontsize=14,
             color=S.INK2, ha="left", va="bottom")
    if args.note:
        fig.text(0.01, -0.02, args.note, fontsize=13, color=S.INK2, ha="left", va="top")
    out = Path(args.out) if args.out else TALK / f"noise_scaling_{args.tag}.png"
    fig.savefig(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
