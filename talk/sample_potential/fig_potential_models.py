"""Figures for the slide "Sample: Bonding and Charged Residues": fig_charge_small.png (on the slide) and fig_charge.png
(all cases, not on a slide), from potential_models.json (potential_models.py).

Errors: power of the contrast difference against neutral isolated atoms in the 20, 7 and 3 A bands, over the shot
noise power of one tilt (3 e/A^2, zero-loss), on a 250 A crop of the benchmark cell around the 20S proteasome, 100
and 200 nm. The chart of the three ways to build the potential is fig_projection.py.
"""
from __future__ import annotations

import json

import numpy as np
from matplotlib.patches import Patch

import common as C


def load():
    return json.loads((C.SLIDES / "potential_models.json").read_text())


def rows(d):
    return {int(round(r["thickness_nm"])): r for r in d["rows"]}


def band_axis(ax, bands, ylim):
    x = np.arange(len(bands))
    ax.axhspan(C.PASS, 100, color="#f3f3f3", zorder=0, lw=0)
    ax.axhline(C.PASS, color=C.INK, lw=1.6, zorder=2)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{b}\n{C.BAND_NAME[b].replace(', ', ',\n').replace(' ', '\n')}" for b in bands],
                       linespacing=1.15)
    ax.tick_params(axis="x", colors=C.INK, labelsize=14, length=0)
    ax.set_yscale("log")
    ax.set_xlim(-0.5, len(bands) - 1 + 0.5)
    ax.set_ylim(*ylim)
    ax.grid(axis="x", visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.set_ylabel("Error / shot noise of one tilt")
    return x


KEY = {"20 Å": "20A", "7 Å": "7A", "3 Å": "3A"}


def series(ax, x, R, wave, col, label, dx=0.0, ms=9):
    for t, mk, fill, lw in ((200, "-o", col, 2.4), (100, "--o", "white", 1.8)):
        y = [R[t]["error_over_shot"][wave][KEY[b]] for b in C.BANDS]
        ax.plot(x + dx, y, mk, color=col, mfc=fill, mec=col, mew=2.2, ms=ms, lw=lw, zorder=3,
                label=f"{label}, {t} nm")


CHARGE_SERIES = (("bonding", C.GREY, "Bonding, mean potential 8% lower"),
                 ("q_born", C.BLUE, "Charges, ions and water screen"),
                 ("q_debye", C.ORANGE, "Charges, ions screen"),
                 ("q_bare", C.RED, "Charges, bare: upper bound"))


def fig_charge():
    """Bars: 200 nm; black ticks: 100 nm; one group per band, log scale, with the pass line."""
    d = load()
    R = rows(d)
    bands = list(C.BANDS)
    fig, ax = C.plt.subplots(1, 1, figsize=(8.0, 4.7))
    bottom = 1e-4
    x = band_axis(ax, bands, (bottom, 5e3))
    w = 0.2
    for i, (wv, col, lab) in enumerate(CHARGE_SERIES):
        xs = x + (i - 1.5) * w
        y2 = np.array([R[200]["error_over_shot"][wv][KEY[b]] for b in bands])
        y1 = np.array([R[100]["error_over_shot"][wv][KEY[b]] for b in bands])
        ax.bar(xs, y2 - bottom, bottom=bottom, width=0.9 * w, color=col, edgecolor="white", lw=0.8, zorder=3,
               hatch="//" if wv == "q_bare" else None)
        ax.hlines(y1, xs - 0.4 * w, xs + 0.4 * w, colors=C.INK, lw=2.4, zorder=4)
    from matplotlib.lines import Line2D
    h = [Patch(facecolor=col, edgecolor="white", hatch="//" if wv == "q_bare" else None)
         for wv, col, _ in CHARGE_SERIES]
    h += [Line2D([], [], color=C.INK, lw=1.6), Line2D([], [], color=C.INK, lw=2.4)]
    labs = [lab for _, _, lab in CHARGE_SERIES] + ["Pass line, 10% of the shot noise", "Bars 200 nm, ticks 100 nm"]
    ax.legend(h, labs, loc="upper right", fontsize=12, handlelength=1.4, borderaxespad=0.2, labelspacing=0.3,
              framealpha=0.95, edgecolor="none")
    ax.set_title("Change against neutral isolated atoms", fontsize=17)
    C.save(fig, "fig_charge.png")
    for t, r in R.items():
        print(t, "nm", {w: {b: float(f"{v:.2g}") for b, v in r["error_over_shot"][w].items()}
                        for w in ("bonding", "q_bare", "q_debye", "q_born", "pq_bare", "pq_debye", "pq_born")})


def fig_charge_small():
    """Decision-table companion: 200 nm, bonding and screened charges per band, in % of the shot noise of one
    tilt, with the pass lines of one particle (10%) and of an average of 10 (10% / 10)."""
    d = load()
    R = rows(d)
    bands = list(C.BANDS)
    fig, ax = C.plt.subplots(1, 1, figsize=(3.6, 4.6))
    x = np.arange(len(bands))
    w = 0.34
    for i, (wv, col, lab) in enumerate((("bonding", C.GREY, "Bonding"),
                                         ("q_born", C.BLUE, "Charges, screened"))):
        y = np.array([100 * R[200]["error_over_shot"][wv][KEY[b]] for b in bands])
        ax.bar(x + (i - 0.5) * w, y - 0.01, bottom=0.01, width=0.9 * w, color=col, edgecolor="white", lw=0.8,
               zorder=3, label=lab)
    for yv, txt, ls in ((10.0, "N = 1", "-"), (1.0, "N = 10", "--")):
        ax.axhline(yv, color=C.INK, lw=1.5, ls=ls, zorder=2)
        ax.text(2.52, yv * 1.12, txt, ha="right", va="bottom", fontsize=14, color=C.INK)
    ax.set_xticks(x)
    ax.set_xticklabels(["20 Å\nshapes", "7 Å\nhelices", "3 Å side\nchains"], linespacing=1.1)
    ax.tick_params(axis="x", colors=C.INK, labelsize=14, length=0)
    ax.set_yscale("log")
    ax.set_ylim(0.05, 100)
    ax.set_yticks([0.1, 1, 10])
    ax.set_yticklabels(["0.1%", "1%", "10%"])
    ax.set_xlim(-0.55, 2.55)
    ax.grid(axis="x", visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Error if left out, 200 nm,\n% of the shot noise of one tilt", fontsize=14, loc="right", linespacing=1.1)
    ax.legend(handles=[Patch(facecolor=C.GREY), Patch(facecolor=C.BLUE)], labels=["Bonding", "Charges,\nscreened"],
              loc="upper left", fontsize=13, handlelength=1.0,
              borderaxespad=0.1, framealpha=0.95, edgecolor="none", labelspacing=0.25)
    C.save(fig, "fig_charge_small.png")


if __name__ == "__main__":
    C.apply()
    fig_charge()
    fig_charge_small()
