"""Crossover dose: the dose per tilt at which shot noise equals the sample noise (solvent + crowding).

    python fig_crossover_dose.py <tag> [--out PNG]

Shot noise power is 1/(D <I_zl>) and the sample noise power P_solvent + P_crowding does not
depend on dose, so they are equal at D* = 1 / (<I_zl> (P_solvent + P_crowding)). With <I_zl> = e^(-t/L)
and sample noise about proportional to t, D* goes as e^(t/L) / t: high for thin lamellae (little sample
noise) and for thick ones (few zero-loss electrons), lowest near t = L.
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
BAND_NAME = {"20A": "20 Å shape", "7A": "7 Å helices, sheets", "3A": "3 Å side chains"}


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
    fig, ax = plt.subplots(figsize=(7.0, 5.4))
    for b, col in zip(M.BANDS, (S.CAT[2], S.CAT[6], S.CAT[4])):
        lab = BAND_NAME[b]
        Dx = 1.0 / (I * (d[f"band{b}_solvent"] + d[f"band{b}_cell"]))
        ax.plot(t, Dx, "-o", color=col, label=lab)
    ax.axhline(args.dose, color=S.INK, lw=1.5, ls=":")
    ax.text(t[0], args.dose * 0.88, f"{args.dose:g} e/Å² per tilt", fontsize=14, color=S.INK2, va="top", ha="left")
    ax.text(0.03, 0.97, "Sample noise larger than shot noise of one tilt", transform=ax.transAxes, fontsize=15, color=S.INK2,
            va="top", ha="left", style="italic")
    ax.text(0.97, 0.03, "Shot noise of one tilt larger than sample noise", transform=ax.transAxes, fontsize=15, color=S.INK2,
            va="bottom", ha="right", style="italic")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xticks([25, 50, 100, 200, 400, 800])
    ax.set_xticklabels(["25", "50", "100", "200", "400", "800"])
    ax.minorticks_off()
    ax.set_xlabel("Lamella thickness (nm)")
    ax.set_ylabel("Dose per tilt (e/Å²)")
    ax.set_ylim(0.3, 300.0)
    ax.set_yticks([1, 10, 100])
    ax.set_yticklabels(["1", "10", "100"])
    ax.legend(loc="upper right", bbox_to_anchor=(1.0, 0.9), fontsize=14)
    if args.note:
        fig.text(0.01, -0.02, args.note, fontsize=12, color=S.INK2, ha="left", va="top")
    out = Path(args.out) if args.out else TALK / f"crossover_dose_{args.tag}.png"
    fig.savefig(out)
    print("wrote", out)


if __name__ == "__main__":
    main()
