"""Shared figure style for the physics ladder slides: Arial, true slide sizes, rung colors.

Figures are drawn at the size they appear on the slide, so font sizes are real points.
Rung colors match forward/icefwd/style.py so the slides agree with the benchmark figures.
"""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

for f in ("Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf"):
    font_manager.fontManager.addfont("/System/Library/Fonts/Supplemental/" + f)

OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/physics_ladder"
RUNS = Path.home() / "data/icecore/forward/runs"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#b0b0b0"
RUNG_COLOR = {1: "#257de0", 2: "#f47230", 3: "#00b894", 4: "#191919", 5: "#6a4ce2"}
RUNG_NAME = {1: "Weak phase projection", 2: "Strong phase projection", 3: "Single scattering",
             4: "Multislice", 5: "Inelastic multislice"}
BLUE_RAMP = ["#b6d5f8", "#6aaaf0", "#257de0"]
BAND_NAME = {"20A": "Near 20 Å (16–25 Å)", "4A": "Near 4 Å (3.2–5 Å)"}
THICK_NM = [25, 50, 100, 200, 400, 800]


def apply(size=14):
    plt.rcParams.update({
        "font.family": "Arial", "font.size": size, "axes.titlesize": size, "axes.labelsize": size,
        "xtick.labelsize": size - 2, "ytick.labelsize": size - 2, "legend.fontsize": size - 2,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
        "axes.edgecolor": AXIS, "axes.linewidth": 1.0, "axes.grid": True, "grid.color": GRID,
        "grid.linewidth": 0.7, "axes.spines.top": False, "axes.spines.right": False,
        "lines.linewidth": 2.2, "lines.markersize": 5.5, "legend.frameon": False,
        "savefig.dpi": 300, "figure.facecolor": "white", "savefig.facecolor": "white",
        "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
    })


def thickness_axis(ax):
    ax.set_xscale("log")
    ax.set_xticks(THICK_NM)
    ax.set_xticklabels([str(t) for t in THICK_NM])
    ax.minorticks_off()
    ax.set_xlim(20, 1000)
