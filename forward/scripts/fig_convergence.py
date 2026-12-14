"""Convergence of the multislice reference in pixel size and slice thickness.

    python scripts/fig_convergence.py

Reads runs/pixel_study/metrics.json (scripts/pixel_study.py + fig_pixel_study.py) and
runs/slice_convergence.json (scripts/slice_convergence.py). Both use a 64 A column of water with
ubiquitin at the mid-plane, multislice with the band-limit absorptive term, a 10 mrad aperture and
3 um underfocus. Errors are the rms of the contrast-image difference over the rms of the reference
contrast, for the whole image or inside a resolution band; the reference is 0.05 A pixels for the
pixel panels and 0.625 A slices for the slice panel. Writes figs/convergence.png.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib.pyplot as plt

from icefwd import metrics as M
from icefwd import style
from icefwd.paths import RUNS

FIG = Path(__file__).resolve().parents[1] / "figs"
TH = [250, 500, 1000, 2000, 4000, 8000]
SHOW = [250, 1000, 4000, 8000]


def key(d, table, suffix=""):
    for k in (f"{d:g}{suffix}", f"{d}{suffix}", f"{float(d)}{suffix}"):
        if k in table:
            return table[k]
    raise KeyError(d)


def main():
    style.apply()
    px = json.loads((RUNS / "pixel_study" / "metrics.json").read_text())
    sl = json.loads((RUNS / "slice_convergence.json").read_text())
    col = dict(zip(SHOW, [style.BLUE[1], style.BLUE[3], style.BLUE[5], style.INK]))
    dxs = sorted({float(k.split("_")[0]) for k in px if k.endswith("_1")} - {0.05})
    fig, axs = plt.subplots(1, 3, figsize=(20, 6.4), sharey=True)

    ax = axs[0]
    for t in SHOW:
        i = TH.index(t)
        ax.plot(dxs, [key(d, px, "_1")["eImg"][i] for d in dxs], "-o", color=col[t], lw=2.5, label=f"{t / 10:g} nm")
    ax.set_title("Whole image", fontsize=17)
    ax.set_xlabel("Pixel size (Å)")
    ax.set_ylabel("Image error (%)")

    ax = axs[1]
    ls = {"20A": "-", "4A": "--"}
    for b in M.BANDS:
        for t in (250, 8000):
            i = TH.index(t)
            ax.plot(dxs, [key(d, px, "_1")["eBand"][b][i] for d in dxs], ls[b], marker="o", color=col[t], lw=2.5)
    ax.set_title("Inside a band", fontsize=17)
    ax.set_xlabel("Pixel size (Å)")
    hb = [plt.Line2D([], [], color=style.INK2, lw=2.5, ls=ls[b], label=M.BAND_LABEL[b]) for b in M.BANDS]
    ax.legend(handles=hb, loc="upper left", fontsize=14, frameon=False)

    for ax in axs[:2]:
        ax.axvline(0.25, color=style.AXIS, lw=1.5, zorder=0)
        ax.set_xscale("log")
        ticks = [d for d in (0.0625, 0.125, 0.25, 0.5, 1.0) if min(dxs) <= d <= max(dxs)]
        ax.set_xticks(ticks)
        ax.set_xticklabels([f"{d:g}" for d in ticks])
        ax.minorticks_off()

    ax = axs[2]
    dzs = sorted(float(k) for k in sl)
    for t in SHOW:
        i = TH.index(t)
        ax.plot(dzs, [key(d, sl)["image_err_pct"][i] for d in dzs], "-o", color=col[t], lw=2.5, label=f"{t / 10:g} nm")
    ax.axvline(2.5, color=style.AXIS, lw=1.5, zorder=0)
    ax.set_xscale("log")
    ax.set_xticks(dzs)
    ax.set_xticklabels([f"{d:g}" for d in dzs])
    ax.minorticks_off()
    ax.set_xlabel("Slice thickness (Å)")
    ax.set_title("Whole image", fontsize=17)
    axs[0].set_yscale("log")
    axs[2].legend(title="Lamella", loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=15, frameon=False)
    fig.subplots_adjust(bottom=0.2, wspace=0.08, right=0.88)
    fig.text(0.01, 0.0, "Multislice with the band-limit absorptive term, 64 Å column of water with ubiquitin. "
             "Reference: 0.05 Å pixels (left, middle), 0.625 Å slices (right). Grey lines: benchmark settings.",
             fontsize=12, color=style.INK2)
    style.save(fig, FIG / "convergence.png")


if __name__ == "__main__":
    main()
