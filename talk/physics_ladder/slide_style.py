"""Shared figure style for the physics ladder slides: Arial, true slide sizes, rung colors.

Figures are drawn at the size they appear on the slide, so font sizes are real points.
Rung colors match forward/icefwd/style.py so the slides agree with the benchmark figures.
"""
from pathlib import Path

import matplotlib
import numpy as np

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
             4: "Multislice", 5: "Absorptive multislice"}
BLUE_RAMP = ["#b6d5f8", "#6aaaf0", "#257de0"]
# Resolution bands, pass line and error axis shared by the whole talk (talk/deck/CONVENTIONS.md,
# forward/icefwd/metrics.py): 20 Å structures, 7 Å helices and beta sheets, 3 Å residues.
BAND_KEYS = ("20A", "7A", "3A")
BANDS = {"20A": (1 / 25.0, 1 / 16.0), "7A": (1 / 8.75, 1 / 5.6), "3A": (1 / 3.75, 1 / 2.4)}
BAND_SHORT = {"20A": "20 Å", "7A": "7 Å", "3A": "3 Å"}
BANDS_TXT = {"20A": "16–25 Å", "7A": "5.6–8.75 Å", "3A": "2.4–3.75 Å"}
# band names as on the rest of the deck: never a bare "20 Å" on a slide
BAND_WHAT = {"20A": "shapes", "7A": "helices", "3A": "side chains"}
BAND_LABEL = {b: f"{BAND_SHORT[b]} {BAND_WHAT[b]}" for b in BAND_SHORT}
BAND_NAME = {b: f"{BAND_LABEL[b]} ({BANDS_TXT[b]})" for b in BAND_SHORT}
# bands drawn as lines on one axis: greys from light to dark, so they never clash with rung colors
BAND_COLOR = {"20A": "#a6a6a6", "7A": "#6b6b6b", "3A": "#191919"}
BAND_MARKER = {"20A": "o", "7A": "s", "3A": "^"}
PASS = 0.1                    # proposed pass line: error power below 10% of the shot noise power of one tilt
ERR_LABEL = "error / shot noise of one tilt"
PASS_LABEL = f"{100 * PASS:.0f}% of the shot noise of one tilt"      # next to the pass line, never a bare percent
PASS_LABEL_3 = f"{100 * PASS:.0f}% of the\nshot noise\nof one tilt"  # where the line is short


def band_mean(y, q, lo, hi):
    m = (q >= lo) & (q < hi)
    return float(np.mean(y[m]))


def band_ratio(A, band, r):
    """Error power of rung r against multislice over the shot noise power of one tilt, per thickness.

    Computed from the radial spectra in analysis.npz, so any band inside the stored q range works."""
    q = np.asarray(A["q"])
    lo, hi = BANDS[band]
    assert hi <= q.max(), f"band {band} beyond the stored spectra"
    return np.array([band_mean(np.asarray(A[f"psd_err_r{r}_{int(t)}"]), q, lo, hi) / float(A[f"shot_{int(t)}"])
                     for t in A["thicknesses"]])


def error_axis(ax, ymin=1e-7, ymax=30, label=True, pass_label=True, step=1):
    """Log error axis with the 10% pass line; ticks every `step` decades (on multiples of step);
    label True for ERR_LABEL or a string to use instead (a two-line version on short axes)."""
    ax.set_yscale("log")
    ax.set_ylim(ymin, ymax)
    ax.minorticks_off()
    ax.yaxis.grid(False)
    ax.axhline(PASS, color=INK, lw=1.4, ls=(0, (5, 3)), zorder=1)
    ticks = [10.0 ** k for k in range(int(np.ceil(np.log10(ymin))), int(np.floor(np.log10(ymax))) + 1)
             if k % step == 0]
    ax.set_yticks(ticks)
    ax.set_yticklabels([("1" if k == 0 else "10" if k == 1 else f"$10^{{{k}}}$") for k in
                        (int(round(np.log10(v))) for v in ticks)])
    if label:
        ax.set_ylabel(label if isinstance(label, str) else ERR_LABEL)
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
