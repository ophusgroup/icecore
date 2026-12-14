"""Shared paths and plot style for the water slides (same look as the other talk pieces).

Run the figure scripts with the forward session's Python (numpy, scipy, matplotlib, torch):
    /Users/cophus/repos/tempest/.venv/bin/python fig_continuum.py
icefwd is imported read-only from ../../forward. Paths can be moved with ICECORE_DATA and TALK_DIR.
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
CACHE = DATA / "talk" / "water"
TALK = Path(os.environ.get("TALK_DIR", Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"))
SLIDES = TALK / "water"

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
RAMP = ["#b6d5f8", "#84b9f3", "#519ced", "#257de0", "#1b64be", "#0e3d7e"]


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
