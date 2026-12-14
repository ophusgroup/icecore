"""Dose per tilt above which the sample (solvent + rest of cell) out-noises counting statistics.

    python fig_crossover_dose.py <tag> [--out PNG]

Counting noise power is 1/(D <I_zlp>) and the sample noise power P_solvent + P_cell does not
depend on dose, so they are equal at D* = 1 / (<I_zlp> (P_solvent + P_cell)).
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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--out", default=None)
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--series", type=float, default=120.0)
    ap.add_argument("--note", default="")
    args = ap.parse_args()
    d = np.load(DATA / "talk" / "noise" / f"{args.tag}_terms.npz")
    t = d["thicknesses"] / 10.0
    I = d["mean_I"]
    S.apply()
    fig, ax = plt.subplots(figsize=(6.5, 5.2))
    for b, col, lab in (("20A", S.CAT[2], "Near 20 Å"), ("4A", S.CAT[6], "Near 4 Å")):
        Dx = 1.0 / (I * (d[f"band{b}_solvent"] + d[f"band{b}_cell"]))
        ax.plot(t, Dx, "-o", color=col, label=lab)
    ax.axhline(args.dose, color=S.INK, lw=1.5, ls=":")
    ax.text(t[0], args.dose * 0.88, f"{args.dose:g} e/Å² per tilt", fontsize=14, color=S.INK2, va="top", ha="left")
    ax.text(0.03, 0.97, "Sample noise dominates", transform=ax.transAxes, fontsize=15, color=S.INK2,
            va="top", ha="left", style="italic")
    ax.text(0.97, 0.03, "Counting noise dominates", transform=ax.transAxes, fontsize=15, color=S.INK2,
            va="bottom", ha="right", style="italic")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([25, 50, 100, 200, 400, 800])
    ax.set_xticklabels(["25", "50", "100", "200", "400", "800"])
    ax.minorticks_off()
    ax.set_xlabel("Lamella thickness (nm)")
    ax.set_ylabel("Crossover dose per tilt (e/Å²)")
    ax.set_ylim(0.3, 300.0)
    ax.set_yticks([1, 10, 100])
    ax.set_yticklabels(["1", "10", "100"])
    ax.legend(loc="upper right")
    if args.note:
        fig.text(0.01, -0.02, args.note, fontsize=12, color=S.INK2, ha="left", va="top")
    out = Path(args.out) if args.out else TALK / f"crossover_dose_{args.tag}.png"
    fig.savefig(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
