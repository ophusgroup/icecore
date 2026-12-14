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
COLOR = {"ua": "#6a4ce2", "beads": "#f47230", "map4": "#0f4a96", "map8": "#519ced", "map20": "#a9cdf3",
         "20S": "#257de0", "ribosome": "#f47230"}
LABEL = {"ua": "United atom", "beads": "Residue beads", "map4": "Map at 4 Å", "map8": "Map at 8 Å",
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


def nmax_axis(ax):
    """Right axis N_max = 1 / (error power / counting noise of one tilt), for errors that repeat in every copy."""
    sec = ax.secondary_yaxis("right", functions=(lambda y: 1.0 / np.clip(y, 1e-30, None),
                                                  lambda n: 1.0 / np.clip(n, 1e-30, None)))
    sec.set_ylabel(r"$N_\mathrm{max}$", rotation=0, labelpad=30, va="center")
    y0, y1 = ax.get_ylim()
    ticks = [1.0 / t for t in ax.get_yticks() if y0 <= t <= y1 and t <= 1.0]   # on the left gridlines; N_max >= 1
    sec.set_yticks(ticks)
    return sec


def save(fig, name):
    C.FIGS.mkdir(parents=True, exist_ok=True)
    out = C.FIGS / name
    fig.savefig(out, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("wrote", out)
    return out


import numpy as np  # noqa: E402
