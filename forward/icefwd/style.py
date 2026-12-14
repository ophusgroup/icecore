"""Slide figure style: white background, large type, recessive axes, fixed colours."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

INK = "#191919"
INK2 = "#666666"
GRID = "#e7e7e7"
AXIS = "#c2c2c2"
# categorical slots, fixed order (validated reference palette)
CAT = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
# sequential blue ramp, light -> dark
BLUE = ["#b6d5f8", "#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96", "#0e3d7e"]
RUNG_COLOR = {1: CAT[0], 2: CAT[1], 3: CAT[2], 4: INK, 5: CAT[6]}
RUNG_NAME = {1: "Projection, linear", 2: "Projection, phase grating",
             3: "Single scattering, CTF per slab", 4: "Multislice", 5: "Multislice + zero-loss filter"}
RUNG_SHORT = {1: "Linear", 2: "Phase grating", 3: "Single scatt.", 4: "Multislice", 5: "MS + ZLP"}


def apply():
    plt.rcParams.update({
        "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
        "font.size": 18, "axes.titlesize": 20, "axes.labelsize": 20,
        "xtick.labelsize": 16, "ytick.labelsize": 16, "legend.fontsize": 15,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
        "axes.edgecolor": AXIS, "axes.linewidth": 1.2, "axes.grid": True,
        "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
        "axes.spines.right": False, "lines.linewidth": 2.5, "lines.markersize": 8,
        "legend.frameon": False, "savefig.dpi": 200, "savefig.bbox": "tight",
        "font.family": "sans-serif",
    })


GRID_NOTE = None


def set_grid(n, dx, slice_A=None):
    """Sampling of the run a figure shows; save() writes it under the figure."""
    global GRID_NOTE
    GRID_NOTE = f"{n}² pixels of {dx:.4f} Å ({n * dx:g} Å field)" + (f", {slice_A:g} Å slices" if slice_A else "")


def save(fig, path, grid_note=True):
    if grid_note and GRID_NOTE:
        fig.text(0.99, -0.01, GRID_NOTE, ha="right", va="top", fontsize=12, color=INK2)
    fig.savefig(path)
    plt.close(fig)
