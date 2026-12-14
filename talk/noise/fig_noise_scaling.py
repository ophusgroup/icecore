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
    fig, axs = plt.subplots(1, len(bands), figsize=(16, 4.7), sharey=True)
    for ax, b in zip(axs, bands):
        ax.plot(t, shot, "-o", color=C_SHOT)
        ax.plot(t, d[f"band{b}_cell"], "-o", color=C_CELL)
        ax.plot(t, d[f"band{b}_solvent"], "-o", color=C_SOLV)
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
        ax.set_title(M.BAND_LABEL[b])
    axs[0].set_ylabel("Noise power (Å²)")
    # direct labels with the scaling, at the right end of the last panel
    ax, b = axs[-1], bands[-1]
    yl = {"shot": shot[-1], "cell": d[f"band{b}_cell"][-1], "sol": d[f"band{b}_solvent"][-1]}
    if yl["cell"] / yl["sol"] < 2.2:                     # keep the two lower labels apart on the log axis
        g = np.sqrt(2.2 * yl["sol"] / yl["cell"])
        yl["cell"] *= g
        yl["sol"] /= g
    for key, txt, col in (("shot", f"Shot noise, one {args.dose:g} e/Å² tilt\n$\\propto e^{{t/L}}$", C_SHOT),
                          ("cell", "Crowding $\\propto t$", C_CELL), ("sol", "Solvent $\\propto t$", C_SOLV)):
        ax.text(1.04, yl[key], txt, color=col, fontsize=17, va="center", ha="left",
                transform=ax.get_yaxis_transform(), clip_on=False)
    fig.text(0.05, 1.0, "300 kV, energy filtered, 3 µm underfocus at the mid-plane", fontsize=14,
             color=S.INK2, ha="left", va="bottom")
    out = Path(args.out) if args.out else TALK / f"noise_scaling_{args.tag}.png"
    fig.savefig(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
