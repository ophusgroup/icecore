"""Noise power of one tilt image against lamella thickness, in the 20, 7 and 3 A bands.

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
from icefwd import metrics as M          # noqa: E402

import matplotlib.pyplot as plt          # noqa: E402

DATA = Path(os.environ.get("ICECORE_DATA", "~/data/icecore")).expanduser()
TALK = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/noise")
C_SHOT, C_SOLV, C_CELL = S.INK, S.CAT[0], S.CAT[1]
# band names as on the scoring slide (deck v06)
BAND_NAME = {"20A": "20 Å shape (16–25 Å)", "7A": "7 Å helices, sheets (5.6–8.75 Å)", "3A": "3 Å side chains (2.4–3.75 Å)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dose", type=float, default=3.0, help="dose per tilt (e/A^2)")
    args = ap.parse_args()
    d = np.load(DATA / "talk" / "noise" / f"{args.tag}_terms.npz")
    t = d["thicknesses"] / 10.0
    I = d["mean_I"]
    shot = 1.0 / (args.dose * I)
    bands = list(M.BANDS)
    S.apply()
    fig, axs = plt.subplots(1, len(bands), figsize=(17, 3.9), sharey=True)
    lab = {"shot": f"Shot noise of one {args.dose:g} e/Å² tilt ($\\propto e^{{t/L}}$)",
           "cell": "Crowding ($\\propto t$)", "sol": "Solvent ($\\propto t$)"}
    for ax, b in zip(axs, bands):
        ax.plot(t, shot, "-o", color=C_SHOT, label=lab["shot"])
        ax.plot(t, d[f"band{b}_cell"], "-o", color=C_CELL, label=lab["cell"])
        ax.plot(t, d[f"band{b}_solvent"], "-o", color=C_SOLV, label=lab["sol"])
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
        ax.set_title(BAND_NAME[b])
    axs[0].set_ylabel("Noise power (Å²)")
    fig.legend(*axs[0].get_legend_handles_labels(), loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3,
               fontsize=18, frameon=False, columnspacing=2.5, handlelength=2.2)
    fig.text(0.5, 1.165, "300 kV, energy filtered, 3 µm underfocus at the mid-plane", fontsize=14,
             color=S.INK2, ha="center", va="bottom")
    out = Path(args.out) if args.out else TALK / f"noise_scaling_{args.tag}.png"
    fig.savefig(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
