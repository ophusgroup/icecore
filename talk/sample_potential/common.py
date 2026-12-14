"""Shared paths and plot style for the sample potential slides.

Run the figure scripts with the forward session's Python (it has numpy, matplotlib and torch):
    /Users/cophus/repos/tempest/.venv/bin/python fig_bandlimit.py
icefwd is imported read-only from ../../forward.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "forward"))

DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore"))
FORWARD_RUNS = DATA / "forward" / "runs"
CACHE = DATA / "talk" / "sample_potential"
SLIDES = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/sample_potential"

INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#b0b0b0"
BLUE = "#257de0"
ORANGE = "#f47230"
GREEN = "#00a884"
PURPLE = "#6a4ce2"
GREY = "#8c8c8c"
RED = "#a51c1c"

# Resolution bands of the v04 deck (talk/deck/CONVENTIONS.md): each spans 1.25x either side.
BANDS = {"20 Å": (1 / 25.0, 1 / 16.0), "7 Å": (1 / 8.75, 1 / 5.6), "3 Å": (1 / 3.75, 1 / 2.4)}
BAND_NAME = {"20 Å": "shape", "7 Å": "helices, sheets", "3 Å": "side chains"}   # as on deck slide 3
DOSE = 3.0          # e/A^2 per tilt
PASS = 0.1          # proposed pass line: error power below 10% of the shot noise power of one tilt
SHOT_REF = "cell1000s_rowc"   # mean zero-loss intensity (mean_I5) of the forward reference, as on the grid


def apply():
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "font.family": "Arial", "font.size": 17, "axes.labelsize": 18,
        "xtick.labelsize": 15, "ytick.labelsize": 15, "legend.fontsize": 15,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
        "axes.edgecolor": AXIS, "axes.linewidth": 1.2, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "lines.linewidth": 2.8, "legend.frameon": False,
        "savefig.dpi": 250, "mathtext.fontset": "custom", "mathtext.rm": "Arial",
        "mathtext.it": "Arial:italic",
    })


def save(fig, name):
    SLIDES.mkdir(parents=True, exist_ok=True)
    out = SLIDES / name
    fig.savefig(out, bbox_inches="tight", pad_inches=0.06)
    plt.close(fig)
    print("wrote", out)
    return out
