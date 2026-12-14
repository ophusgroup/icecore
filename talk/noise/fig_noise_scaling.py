"""Noise power of one tilt image against lamella thickness, in the 20 A and 4 A bands.

    python fig_noise_scaling.py <tag> [--out PNG] [--dose 3] [--series 120]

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
    ap.add_argument("--series", type=float, default=120.0, help="dose of the full tilt series (e/A^2)")
    ap.add_argument("--note", default="")
    ap.add_argument("--target", action="store_true", help="draw the target signal")
    args = ap.parse_args()
    d = np.load(DATA / "talk" / "noise" / f"{args.tag}_terms.npz")
    t = d["thicknesses"] / 10.0
    I = d["mean_I"]
    S.apply()
    fig, axs = plt.subplots(1, 2, figsize=(13, 5.2), sharey=True)
    for ax, (b, label) in zip(axs, (("20A", "Near 20 Å (16–25 Å)"), ("4A", "Near 4 Å (3.2–5 Å)"))):
        cnt = 1.0 / (args.dose * I)
        ser = 1.0 / (args.series * I)
        sol = d[f"band{b}_solvent"]
        cell = d[f"band{b}_cell"]
        ax.plot(t, cnt, "-o", color=C_COUNT, label=f"Counting, {args.dose:g} e/Å² per tilt")
        ax.plot(t, ser, "--o", color=C_COUNT, mfc="white", label=f"Counting, {args.series:g} e/Å² (whole series)")
        ax.plot(t, sol, "-o", color=C_SOLV, label="Solvent")
        ax.plot(t, cell, "-o", color=C_CELL, label="Crowding")
        if args.target:
            tg = np.median(d[f"band{b}_target"])
            ax.axhline(tg, color=C_TGT, lw=6, alpha=0.5, label="Target signal")
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks([25, 50, 100, 200, 400, 800])
        ax.set_xticklabels(["25", "50", "100", "200", "400", "800"])
        ax.minorticks_off()
        ax.set_xlabel("Lamella thickness (nm)")
        ax.set_title(label)
    axs[0].set_ylabel("Noise power (Å²)")
    axs[1].legend(loc="upper left", bbox_to_anchor=(1.02, 1.0))
    if args.note:
        fig.text(0.01, -0.02, args.note, fontsize=13, color=S.INK2, ha="left", va="top")
    out = Path(args.out) if args.out else TALK / f"noise_scaling_{args.tag}.png"
    fig.savefig(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
