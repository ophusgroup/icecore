"""Backup slide on charging: image error against charge, for a smooth lens and for trapped charges (charging_range.json).

    /Users/cophus/repos/tempest/.venv/bin/python fig_charging_range.py
"""
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

font_manager.fontManager.addfont("/System/Library/Fonts/Supplemental/Arial.ttf")
R = json.loads((Path.home() / "data/icecore/talk/motion/charging_range.json").read_text())
OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/synthesis/v26_charging.png"
INK, RAMP = "#191919", {"20A": "#b6d5f8", "7A": "#6aaaf0", "3A": "#257de0"}
NAME = {"20A": "20 Å shapes", "7A": "7 Å helices", "3A": "3 Å side chains"}
plt.rcParams.update({"font.family": "Arial", "font.size": 13, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": "#b0b0b0",
                     "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
W, H = 6.75, 4.2
fig = plt.figure(figsize=(W, H))
a = fig.add_axes([0.85 / W, 0.95 / H, 2.6 / W, 2.6 / H])
b = fig.add_axes([3.95 / W, 0.95 / H, 2.6 / W, 2.6 / H])
for k in RAMP:
    a.plot([float(x) for x in R["lens"]], [v[k] for v in R["lens"].values()], "-o", color=RAMP[k], ms=5.5, lw=2.2, label=NAME[k])
    b.plot([float(x) for x in R["local"]], [v[k] for v in R["local"].values()], "-o", color=RAMP[k], ms=5.5, lw=2.2)
for ax in (a, b):
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_ylim(1e-5, 2)
    ax.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1], ["0.01%", "0.1%", "1%", "10%", "100%"])
    ax.axhspan(0.1, 2, color="#f1f1f1", lw=0, zorder=0)
    ax.axhline(0.1, color=INK, lw=1.4, ls="--", zorder=1)
    ax.grid(axis="y", color="#e7e7e7", lw=0.8)
    ax.minorticks_off()
b.set_yticklabels([])
a.set_xticks([1, 10, 100], ["1×", "10×", "100×"])
a.set_xlabel("Charge, against thin ice\nin holes (60 mm lens)")
a.set_ylabel("Error / shot noise of one tilt")
a.set_title("Smooth charge, 100 nm field", fontsize=14, pad=8)
a.legend(loc="lower right", fontsize=11.5, handlelength=1.4, labelspacing=0.2, borderaxespad=0)
b.set_xticks([1e-4, 1e-3, 1e-2, 1e-1, 1], ["0.0001", "0.001", "0.01", "0.1", "1"])
b.set_xlabel("Trapped charges per nm³\nin a 100 nm lamella")
b.set_title("Local fields of trapped charges", fontsize=14, pad=8)
fig.savefig(OUT, dpi=250, facecolor="white")
