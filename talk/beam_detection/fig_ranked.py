"""Main figure: every beam and detection effect ranked by N_max = counting noise of one tilt / error power.

    python fig_ranked.py

Reads effects_table.json (effects_table.py). Each row is one effect left out of the forward model: the dot is a
200 nm lamella, the bar spans 100 to 400 nm. Left panel near 20 A, right panel near 4 A. Tiers (a proposal):
    Version one   N_max < 10 near 20 A (error within ten times of the counting noise of one tilt)
    Later         N_max near 4 A below that of multislice at 200 nm (30,394, synthesis grid)
    Negligible    neither
Output: beam_detection/fig_ranked.png, drawn at slide size (12.5 x 4.3 in) so font sizes are slide points.
"""
from __future__ import annotations

import json

import numpy as np

import common as cm

LABELS = {
    "ctf": ("Defocus and CTF", "one multiply"),
    "mag": ("Magnification distortion, 0.5%", "one resampling"),
    "path": ("Longer path at 60° tilt", "1.3× slices over ±60°"),
    "gradient": ("Defocus gradient, 1 µm field", "one CTF per strip"),
    "cs": ("Spherical aberration", "same multiply"),
    "dof": ("Focus through the thickness", "multislice"),
    "astig": ("Astigmatism, 50 nm", "same multiply"),
    "mtf": ("Detector MTF", "one multiply"),
    "spatial": ("Illumination angle, 2 µrad", "9 images"),
    "beam_tilt": ("Beam tilt, 0.2 mrad", "same multiply"),
    "aperture": ("Objective aperture, 10 mrad", "one multiply"),
    "slit": ("Energy filter slit, 15 eV", "one background"),
    "coincidence": ("Coincidence loss, 9%", "one per-pixel map"),
    "temporal": ("Energy spread, 0.7 eV", "3 images"),
}
TIER_V1, TIER_MS = 10.0, cm.NMAX_MULTISLICE["2000"]
TIERS = [("Version one", cm.BLUE), ("Later, for 4 Å", cm.ORANGE), ("Negligible", cm.GREY)]


def main():
    plt = cm.apply_style()
    from matplotlib.patches import Rectangle
    tab = json.loads((cm.CACHE / "effects_table.json").read_text())["rows"]
    keys = [k for k in LABELS if k in tab]

    def val(k, b, t="2000"):                  # N_max = P_count / P_err
        return 1.0 / tab[k][t][b] if t in tab[k] else np.nan

    def rng(k, b):
        v = [1.0 / tab[k][t][b] for t in ("1000", "2000", "4000") if t in tab[k]]
        return min(v), max(v)

    tier = {}
    for k in keys:
        if val(k, "20A") < TIER_V1:
            tier[k] = 0
        elif val(k, "4A") < TIER_MS:
            tier[k] = 1
        else:
            tier[k] = 2
    order = []
    for i in range(3):
        ks = [k for k in keys if tier[k] == i]
        ks.sort(key=lambda k: (val(k, "20A") if i == 0 else val(k, "4A")))
        order.append(ks)
    # layout: one line per effect; tiers are separated by a rule and named inside the 20 A panel
    lines = [(i, k) for i, ks in enumerate(order) for k in ks]
    nl = len(lines)
    W, H = 12.5, 4.3
    fig = plt.figure(figsize=(W, H))
    top, bot = 0.5, 0.62                        # inches reserved for the panel titles and the x axis
    pitch = (H - top - bot) / nl
    x_lab, x_p1, w_p, gap = 0.05, 3.2, 3.4, 0.25
    x_p2 = x_p1 + w_p + gap
    x_cost = x_p2 + w_p + 0.2
    ax1 = fig.add_axes([x_p1 / W, bot / H, w_p / W, (H - top - bot) / H])
    ax2 = fig.add_axes([x_p2 / W, bot / H, w_p / W, (H - top - bot) / H])
    lims = {"20A": (0.1, 1e9), "4A": (0.3, 3e6)}
    for ax, b, c in ((ax1, "20A", cm.BLUE), (ax2, "4A", cm.ORANGE)):
        ax.set_xscale("log")
        ax.set_xlim(*lims[b])
        ax.set_ylim(nl - 0.5, -0.5)
        ax.set_yticks([])
        ax.grid(True, axis="x", which="major", color=cm.GRID)
        ax.grid(False, axis="y")
        ax.spines["left"].set_visible(False)
        for j, (ti, k) in enumerate(lines):
            lo, hi = rng(k, b)
            v = val(k, b)
            ax.plot([lo, hi], [j, j], color=c, lw=4.5, alpha=0.35, solid_capstyle="round")
            ax.plot([v], [j], "o", color=c, ms=8.5, mec="white", mew=1.0)
        ax.tick_params(axis="x", labelsize=14)
    ax1.set_xticks([1, 1e2, 1e4, 1e6, 1e8])
    ax2.set_xticks([1, 1e2, 1e4, 1e6])
    # N_max = 1 in both panels; the multislice reference near 4 A (line at 200 nm, band for 100 to 400 nm)
    ax1.axvline(1.0, color=cm.INK2, lw=1.5, ls="--")
    ax1.axvspan(1.0, TIER_V1, color=cm.BLUE, alpha=0.06, lw=0)
    ax2.axvline(1.0, color=cm.INK2, lw=1.5, ls="--")
    ms = cm.NMAX_MULTISLICE
    ax2.axvspan(min(ms.values()), max(ms.values()), color=cm.GREY, alpha=0.12, lw=0)
    ax2.axvline(TIER_MS, color=cm.INK2, lw=1.5, ls=":")
    fig.text((x_p1 + w_p / 2) / W, (H - 0.12) / H, "Near 20 Å", ha="center", va="top", fontsize=16, color=cm.BLUE,
             fontweight="bold")
    fig.text((x_p2 + w_p / 2) / W, (H - 0.12) / H, "Near 4 Å", ha="center", va="top", fontsize=16, color=cm.ORANGE,
             fontweight="bold")
    ax1.text(1.0, -0.55, "one tilt", ha="center", va="bottom", fontsize=13, color=cm.INK2, clip_on=False)
    ax2.text(1.0, -0.55, "one tilt", ha="center", va="bottom", fontsize=13, color=cm.INK2, clip_on=False)
    ax2.text(TIER_MS, -0.55, "multislice", ha="center", va="bottom", fontsize=13, color=cm.INK2, clip_on=False)
    fig.text((x_p1 + w_p + gap / 2) / W, 0.06 / H, r"$N_{\rm max}$ = counting noise of one tilt / error power",
             ha="center", va="bottom", fontsize=15)
    fig.text((x_cost + 0.05) / W, (H - 0.12) / H, "Cost", ha="left", va="top", fontsize=16, color=cm.INK,
             fontweight="bold")
    fig.text(x_lab / W, 0.06 / H, "3 µm underfocus at the mid-plane\n3 e/Å² per tilt", ha="left", va="bottom",
             fontsize=13, color=cm.INK2, linespacing=1.25)
    # labels and costs; tier rules and names
    for j, (ti, k) in enumerate(lines):
        y = (bot + (nl - 0.5 - j) * pitch) / H
        fig.text(x_lab / W, y, LABELS[k][0], ha="left", va="center", fontsize=14.5, color=cm.INK)
        fig.text((x_cost + 0.05) / W, y, LABELS[k][1], ha="left", va="center", fontsize=14.5, color=cm.INK2)
        if j == 0 or lines[j - 1][0] != ti:
            name, col = TIERS[ti]
            ax1.text(6e8 if ti < 2 else 20, j, name, ha="right" if ti < 2 else "left", va="center", fontsize=14, color=col, fontweight="bold")
            if j > 0:
                for ax in (ax1, ax2):
                    ax.axhline(j - 0.5, color=cm.AXIS, lw=0.9)
                fig.add_artist(plt.Line2D([x_lab / W, (x_p1 - 0.1) / W], [y + 0.5 * pitch / H] * 2,
                                          color=cm.AXIS, lw=0.9))
    cm.save(fig, "fig_ranked.png")
    for i, ks in enumerate(order):
        print(TIERS[i][0], ks)


if __name__ == "__main__":
    main()
