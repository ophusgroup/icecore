"""Backup figure: spot intensity of the water's seeding grid over the diffuse level, against the number of
molecules in the projection, for the three water versions.

    ~/data/icecore/env/scene/bin/python fig_water_lattice.py      (after water_lattice.py)

Points: water_lattice.py on a 200 A footprint, 126 to 505 A thick. Lines: a coherent amplitude a that keeps its
phase through z gives a spot to diffuse intensity ratio of a^2 N. The amplitudes are 0.136 (first water,
measured here) and 0.0013 (16:05 water, measured by the scene session on 6.5 million molecules, scene/README.md).
Open markers: the forward session's check on the cell1000 benchmark, 25 nm thick (forward session notes,
13 December 16:35 and 16:50): 30 times the diffuse level for the 16:05 water and 0.1 to 5.3 times for the final.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore"))
OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/golden_tests"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#b0b0b0"
COLORS = {"first water": "#a51c1c", "16:05 water": "#f47230", "final water": "#257de0"}
LABELS = {"first water": "first water (jitter of one cell)", "16:05 water": "16:05 water (jitter of four cells)",
          "final water": "final water (random row offsets)"}
N_PER_NM = 0.94 / 18.01528 * 6.02214076e23 * 1e-24 * 0.776 * 1e6 * 10   # molecules per nm, 1000 A footprint


def main():
    plt.rcParams.update({
        "font.family": "Arial", "font.size": 17, "axes.labelsize": 18, "xtick.labelsize": 15,
        "ytick.labelsize": 15, "legend.fontsize": 14, "text.color": INK, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 1.2,
        "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "lines.linewidth": 2.6, "legend.frameon": False, "savefig.dpi": 250})
    res = json.loads((DATA / "talk" / "golden_tests" / "water_lattice.json").read_text())
    fig, ax = plt.subplots(figsize=(10.0, 5.0))
    N = np.geomspace(1e5, 3e8, 200)
    for name, a_line in (("first water", None), ("16:05 water", 0.0013), ("final water", None)):
        rows = res["versions"][name]["rows"]
        n = np.array([r["n_molecules"] for r in rows])
        ratio = np.array([(r["grid_amplitude"] / r["diffuse_amplitude"]) ** 2 for r in rows])
        c = COLORS[name]
        ax.plot(n, ratio, "o", color=c, ms=8, label=LABELS[name])
        if name == "first water":
            a = np.mean([r["grid_amplitude"] for r in rows])
            ax.plot(N, a * a * N, "-", color=c, lw=2.0, alpha=0.6)
        if a_line is not None:
            ax.plot(N, a_line ** 2 * N, "-", color=c, lw=2.0, alpha=0.6)
    ax.axhline(1.0, color=INK2, lw=1.5, ls="--")
    ax.text(2.6e8, 1.25, "diffuse level", color=INK2, fontsize=14, va="bottom", ha="right")
    # forward session, cell1000, 25 nm
    n25 = 25 * N_PER_NM
    ax.plot([n25], [30.0], "o", mfc="white", mec=COLORS["16:05 water"], mew=2.2, ms=10)
    ax.plot([n25, n25], [0.1, 5.3], "-", color=COLORS["final water"], lw=3.0)
    ax.annotate("benchmark, 25 nm", (n25, 30.0), xytext=(n25 * 0.18, 300), color=INK2, fontsize=14,
                arrowprops=dict(arrowstyle="-", color=INK2, lw=1.0))
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(1e5, 3e8)
    ax.set_ylim(0.05, 3e5)
    ax.set_xlabel("Water molecules in the projection")
    ax.set_ylabel("Grid spot / diffuse level")
    top = ax.secondary_xaxis("top", functions=(lambda n: n / N_PER_NM, lambda t: t * N_PER_NM))
    top.set_xlabel("Lamella thickness, 1000 Å footprint (nm)", color=INK2, fontsize=16)
    top.set_xticks([1, 10, 100, 800])
    top.set_xticklabels(["1", "10", "100", "800"])
    top.tick_params(colors=INK2)
    ax.legend(loc="upper right", handletextpad=0.3)
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "fig_water_lattice.png", bbox_inches="tight", pad_inches=0.06)
    print("wrote", OUT / "fig_water_lattice.png")


if __name__ == "__main__":
    main()
