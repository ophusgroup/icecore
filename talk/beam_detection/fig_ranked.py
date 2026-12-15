"""Main figure: every beam and detection effect ranked by error power / shot noise power of one tilt.

    python fig_ranked.py

Reads effects_table.json (effects_table.py) and, for the tilt-geometry cost, talk/tilt_geometry/numbers.json
(rotated atoms, 200 nm lamella, 800 nm field, 41 tilts over +-60 deg, against 41 untilted lamellae). Each row is
one effect left out of the forward model: the dot is a 200 nm lamella, the bar spans 100 to 400 nm. Three panels,
one per deck band (20, 7 and 3 A). Tiers (a proposal): the coarsest band where the error exceeds the 10% pass line
(10% of the shot noise power of one tilt).
Output: beam_detection/fig_ranked.png, drawn at slide size (12.5 x 4.3 in) so font sizes are slide points.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import common as cm

LABELS = {
    "ctf": ("CTF (contrast transfer function)", "one multiply"),
    "mag": ("Magnification distortion, 0.5%", "one resampling"),
    "path": ("Longer path at 60° tilt", "{tilt:.1f}× slices, ±60°"),
    "gradient": ("Defocus gradient, 1 µm field", "one CTF per strip"),
    "cs": (r"Spherical aberration $C_\mathrm{s}$", "same multiply"),
    "dof": ("Focus through the lamella", "multislice"),
    "astig": ("Astigmatism, 50 nm", "same multiply"),
    "mtf": ("Detector blur", "one multiply"),
    "spatial": ("Illumination angle, 2 µrad", "9 images"),
    "beam_tilt": ("Beam tilt, 0.2 mrad", "same multiply"),
    "aperture": ("Objective aperture, 10 mrad", "one multiply"),
    "slit": ("Energy filter slit, 15 eV", "one background"),
    "coincidence": ("Coincidence loss, 9%", "one per-pixel map"),
    "temporal": ("Energy spread, 0.7 eV", "3 images"),
}
BANDS = [("20A", "20 Å: shape", cm.BLUE), ("7A", "7 Å: helices, sheets", cm.GREEN),
         ("3A", "3 Å: side chains", cm.ORANGE)]
TILT = Path(__file__).resolve().parent.parent / "tilt_geometry" / "numbers.json"


def tilt_slices():
    """Slices of a +-60 deg series with rotated atoms over those of untilted lamellae (200 nm, 800 nm field)."""
    return json.loads(TILT.read_text())["lamellae"]["200"]["slices_ratio_rotate_vs_lamella_slices"]
TIERS = [("Above 10% at 20 Å", cm.BLUE), ("Above 10% at 7 Å", cm.GREEN), ("Above 10% at 3 Å", cm.ORANGE),
         ("Below 10%\nin all bands", cm.GREY)]


def main():
    plt = cm.apply_style()
    tab = json.loads((cm.CACHE / "effects_table.json").read_text())["rows"]
    keys = [k for k in LABELS if k in tab]
    tilt = tilt_slices()

    def val(k, b, t="2000"):
        return tab[k][t][b] if t in tab[k] else np.nan

    def rng(k, b):
        v = [tab[k][t][b] for t in ("1000", "2000", "4000") if t in tab[k]]
        return min(v), max(v)

    tier = {}
    for k in keys:
        tier[k] = next((i for i, (b, _, _) in enumerate(BANDS) if val(k, b) >= cm.PASS_LINE), 3)
    order = []
    for i in range(4):
        ks = [k for k in keys if tier[k] == i]
        ks.sort(key=lambda k: -val(k, BANDS[min(i, 2)][0]))
        order.append(ks)
    lines = [(i, k) for i, ks in enumerate(order) for k in ks]
    nl = len(lines)
    W, H = 12.5, 4.3
    fig = plt.figure(figsize=(W, H))
    top, bot = 0.62, 0.62                       # inches for the panel titles and the x axis
    pitch = (H - top - bot) / nl
    x_lab, x_p1, w_p, gap = 0.05, 2.95, 2.3, 0.16
    x_cost = x_p1 + 3 * w_p + 2 * gap + 0.12
    axes = []
    for i, (b, title, c) in enumerate(BANDS):
        x0 = x_p1 + i * (w_p + gap)
        ax = fig.add_axes([x0 / W, bot / H, w_p / W, (H - top - bot) / H])
        axes.append(ax)
        ax.set_xscale("log")
        ax.set_xlim(3e-9, 20)
        ax.set_ylim(nl - 0.5, -0.5)
        ax.set_yticks([])
        ax.set_xticks([1e-8, 1e-6, 1e-4, 1e-2, 1])
        ax.tick_params(axis="x", labelsize=12.5)
        ax.grid(True, axis="x", which="major", color=cm.GRID)
        ax.grid(False, axis="y")
        ax.spines["left"].set_visible(False)
        ax.axvspan(cm.PASS_LINE, 20, color=c, alpha=0.07, lw=0)
        ax.axvline(cm.PASS_LINE, color=cm.INK2, lw=1.5, ls="--")
        ax.text(cm.PASS_LINE, -0.6, "10%", ha="center", va="bottom", fontsize=12.5, color=cm.INK2, clip_on=False)
        for j, (ti, k) in enumerate(lines):
            lo, hi = rng(k, b)
            ax.plot([max(lo, 3e-9), hi], [j, j], color=c, lw=4.5, alpha=0.35, solid_capstyle="round")
            ax.plot([val(k, b)], [j], "o", color=c, ms=8, mec="white", mew=1.0)
        fig.text((x0 + w_p / 2) / W, (H - 0.06) / H, title, ha="center", va="top", fontsize=14.5, color=c,
                 fontweight="bold")
    fig.text((x_p1 + 1.5 * w_p + gap) / W, 0.04 / H, "Error power / shot noise power of one tilt",
             ha="center", va="bottom", fontsize=14.5)
    fig.text((x_cost + 0.02) / W, (H - 0.06) / H, "Cost", ha="left", va="top", fontsize=14.5, color=cm.INK,
             fontweight="bold")
    # key for dot and bar, and the imaging conditions
    yk = 0.40 / H
    fig.add_artist(plt.Line2D([0.08 / W], [yk], marker="o", color=cm.INK2, ms=7, mec="white", ls=""))
    fig.text(0.18 / W, yk, "200 nm", va="center", fontsize=12.5, color=cm.INK)
    fig.add_artist(plt.Line2D([0.95 / W, 1.25 / W], [yk, yk], color=cm.INK2, lw=4.5, alpha=0.35,
                              solid_capstyle="round"))
    fig.text(1.33 / W, yk, "100 to 400 nm", va="center", fontsize=12.5, color=cm.INK)
    fig.text(0.05 / W, 0.12 / H, "3 µm underfocus, 3 e/Å² per tilt", va="center", fontsize=12.5, color=cm.INK)
    # labels and costs; tier rules and names (each name sits in the panel of its band)
    for j, (ti, k) in enumerate(lines):
        y = (bot + (nl - 0.5 - j) * pitch) / H
        fig.text(x_lab / W, y, LABELS[k][0], ha="left", va="center", fontsize=13.5, color=cm.INK)
        fig.text((x_cost + 0.02) / W, y, LABELS[k][1].format(tilt=tilt), ha="left", va="center", fontsize=13.5, color=cm.INK2)
        if j == 0 or lines[j - 1][0] != ti:
            name, col = TIERS[ti]
            axes[min(ti, 2)].text(5e-9, j + (0.5 if ti == 3 else 0), name, ha="left", va="center", fontsize=12.5,
                                  color=col, fontweight="bold", linespacing=1.1)
            if j > 0:
                for ax in axes:
                    ax.axhline(j - 0.5, color=cm.AXIS, lw=0.9)
                fig.add_artist(plt.Line2D([x_lab / W, (x_p1 - 0.1) / W], [y + 0.5 * pitch / H] * 2,
                                          color=cm.AXIS, lw=0.9))
    cm.save(fig, "fig_ranked.png")
    for i, ks in enumerate(order):
        print(TIERS[i][0], [(k, *(f"{val(k, b):.2g}" for b, _, _ in BANDS)) for k in ks])


if __name__ == "__main__":
    main()
