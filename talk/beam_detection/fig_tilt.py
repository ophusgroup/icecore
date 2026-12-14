"""Backup figure: error of one defocus per tilt across a tilted 1 um field, against tilt angle.

    python fig_tilt.py

Reads geometry.json (geometry.py): the error power of a twin that images the whole field at the defocus of
the tilt axis, averaged over the field, over the counting noise of one tilt at 3 e/A^2 (cell1000, row c).
Output: beam_detection/fig_tilt.png
"""
from __future__ import annotations

import json

import numpy as np

import common as cm


def main():
    plt = cm.apply_style()
    g = json.loads((cm.CACHE / "geometry.json").read_text())
    tilts = np.array(g["tilts_deg"])
    pos = tilts >= 0
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    styles = {"1000": ("100 nm", ":"), "2000": ("200 nm", "-"), "4000": ("400 nm", "--")}
    for t, (lab, ls) in styles.items():
        r = g["gradient"][t]
        for b, c in (("20A", cm.BLUE), ("4A", cm.ORANGE)):
            y = np.array(r[b]["per_tilt"])[pos]
            ax.plot(tilts[pos][1:], y[1:], color=c, ls=ls, lw=2.6 if ls == "-" else 2.0)
    ax.axhline(1.0, color=cm.GREY, lw=1.6, ls="--")
    ax.axhline(1e-4, color=cm.GREY, lw=1.6, ls="--")
    ax.text(1.5, 1.25, "noise of one tilt", color=cm.INK2, fontsize=14, va="bottom")
    ax.text(1.5, 1.25e-4, "noise of 10$^4$ copies", color=cm.INK2, fontsize=14, va="bottom")
    ax.text(20, 4.0, "3 µm underfocus at the tilt axis", color=cm.INK2, fontsize=14, va="center")
    ax.text(59, 0.26, "20 Å", color=cm.BLUE, fontsize=15, ha="right", va="top")
    ax.text(59, 2.1, "4 Å", color=cm.ORANGE, fontsize=15, ha="right", va="bottom")
    # thickness key
    for i, (t, (lab, ls)) in enumerate(styles.items()):
        y0 = 3e-3 / 3.2 ** i
        ax.plot([38, 44], [y0, y0], color=cm.INK2, ls=ls, lw=2.6 if ls == "-" else 2.0)
        ax.text(45.5, y0, lab, color=cm.INK, fontsize=14, va="center")
    ax.set_yscale("log")
    ax.set_xlim(0, 60)
    ax.set_ylim(3e-5, 12)
    ax.set_xticks([0, 15, 30, 45, 60])
    ax.set_xlabel("Tilt angle (°)")
    ax.set_ylabel(r"$P_{\rm err}$ / $P_{\rm count}$")
    top = ax.secondary_xaxis("top", functions=(lambda th: g["field_A"] * np.tan(np.radians(th)) / 1e4,
                                               lambda r: np.degrees(np.arctan(r * 1e4 / g["field_A"]))))
    top.set_xticks([0, 0.5, 1.0, 1.5])
    top.set_xlabel("Defocus range across 1 µm (µm)", fontsize=15, labelpad=8)
    top.tick_params(labelsize=14)
    cm.save(fig, "fig_tilt.png")


if __name__ == "__main__":
    main()
