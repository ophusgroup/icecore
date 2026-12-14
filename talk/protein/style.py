"""Plot style of the protein slides (matches talk/sample_potential: Arial, light axes, fixed colours)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

import common as C

INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#b0b0b0"
BAND = "#f1f1f1"
COLOR = {"ua": "#6a4ce2", "beads": "#f47230", "map3": "#0f4a96", "map7": "#519ced", "map20": "#a9cdf3",
         "20S": "#257de0", "ribosome": "#f47230"}
LABEL = {"ua": "United atom", "beads": "Coarse-grained", "map3": "Map at 3 Å", "map7": "Map at 7 Å",
         "map20": "Map at 20 Å"}


def apply():
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "font.family": "Arial", "font.size": 15, "axes.labelsize": 16, "axes.titlesize": 16,
        "xtick.labelsize": 14, "ytick.labelsize": 14, "legend.fontsize": 14,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
        "axes.edgecolor": AXIS, "axes.linewidth": 1.2, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "lines.linewidth": 2.6, "legend.frameon": False,
        "savefig.dpi": 250, "mathtext.fontset": "custom", "mathtext.rm": "Arial",
        "mathtext.it": "Arial:italic",
    })


def resolution_lines(ax, which=(20, 8, 4), top=True, size=14):
    for r in which:
        ax.axvline(1 / r, color=AXIS, lw=1.3, zorder=0)
        if top:
            ax.text(1 / r, 1.015, f"{r} Å", transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                    fontsize=size, color=INK2)


def band(ax, name):
    lo, hi = C.BANDS[name]
    ax.axvspan(lo, hi, color=BAND, zorder=-1, lw=0)


def smooth(y, k=3):
    if k <= 1:
        return y
    w = np.ones(k) / k
    yp = np.pad(y, (k // 2, k // 2), mode="edge")
    return np.convolve(yp, w, mode="valid")


def save(fig, name):
    C.FIGS.mkdir(parents=True, exist_ok=True)
    out = C.FIGS / name
    fig.savefig(out, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("wrote", out)
    return out


import numpy as np  # noqa: E402
