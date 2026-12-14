"""Figure for the objective-aperture comparison (scripts/aperture_effect.py).

    python scripts/fig_aperture.py cell1000mip_rowc [--out figs/aperture_effect]

Left: zero-loss electrons kept against thickness for each aperture. Right, one panel per band:
the difference from the 10 mrad image over the shot noise of one 10 mrad tilt (solid), and what
is left after one best-fit contrast scale (dotted). Coherent imaging (focal spread 0). Also copies
aperture_effect.json next to the figure.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from icefwd import metrics as M  # noqa: E402
from icefwd import style  # noqa: E402

import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import NullFormatter  # noqa: E402

DATA = Path(os.environ.get("ICECORE_DATA", Path.home() / "data" / "icecore")) / "forward" / "runs"
BAND_TITLE = {"20A": "20 Å (16–25 Å)", "7A": "7 Å (5.6–8.75 Å)", "3A": "3 Å (2.4–3.75 Å)"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--out", default=str(Path(__file__).resolve().parents[1] / "figs" / "aperture_effect"))
    args = ap.parse_args()
    src = DATA / args.tag / "aperture_effect.json"
    j = json.loads(src.read_text())
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copy(src, out / "aperture_effect.json")
    style.apply()
    style.set_grid(j["n"], j["pixel_A"])
    res = {r["aperture"]: r for r in j["results"] if r["focal_spread_A"] == 0}
    t = np.array([r["thickness_nm"] for r in res["10 mrad"]["rows"]])
    bl = j["band_limit_mrad"]
    cases = [  # label, aperture key, kept key, error key, scaled key, colour, line style
        ("10 mrad (70 µm)", "10 mrad", "kept", None, None, style.INK, "-"),
        ("14.3 mrad (100 µm)", "14.3 mrad", "kept", "err_over_shot", "err_over_shot_after_scale", style.CAT[0], "-"),
        (f"None, to {bl:.1f} mrad", "none", "kept", "err_over_shot", "err_over_shot_after_scale", style.CAT[1], "-"),
        ("None, rest added back flat", "none", "kept_addback", "err_over_shot_addback",
         "err_over_shot_after_scale_addback", style.CAT[1], "--"),
    ]
    fig, axs = plt.subplots(1, 4, figsize=(28, 6.6))
    ax = axs[0]
    for lab, key, kk, _, _, col, ls in cases:
        kept = np.array([r[kk] for r in res[key]["rows"]])
        L = np.median(-t / np.log(kept))
        ax.plot(t, kept, ls, color=col, marker="o", label=f"{lab}, L = {L:.0f} nm")
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("Thickness (nm)")
    ax.set_ylabel("Zero-loss electrons kept")
    ax.set_title("Electrons reaching the image")
    ax.set_xticks(t)
    ax.set_xticklabels([f"{x:g}" for x in t])
    ax.xaxis.set_minor_formatter(NullFormatter())
    for b, ax in zip(M.BANDS, axs[1:]):
        for lab, key, _, ek, sk, col, ls in cases[1:]:
            e = np.array([r[ek][b] for r in res[key]["rows"]])
            s = np.array([r[sk][b] for r in res[key]["rows"]])
            ax.plot(t, e, ls, color=col, marker="o")
            ax.plot(t, s, ls, color=col, alpha=0.45, lw=2)
        ax.axhline(M.PASS_FRACTION, color=M.PASS_COLOR, ls="--", lw=2.5)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_ylim(1e-4, 0.3)
        ax.set_xticks(t)
        ax.set_xticklabels([f"{x:g}" for x in t])
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlabel("Thickness (nm)")
        ax.set_title(BAND_TITLE[b])
    axs[1].set_ylabel("Difference from 10 mrad / shot noise")
    handles = [plt.Line2D([], [], color=col, ls=ls, marker="o", lw=2.5, label=lab) for lab, _, _, _, _, col, ls in cases]
    handles += [plt.Line2D([], [], color=style.INK2, lw=2.5, label="Difference"),
                plt.Line2D([], [], color=style.INK2, lw=2, alpha=0.45, label="Left after one contrast scale"),
                plt.Line2D([], [], color=M.PASS_COLOR, ls="--", lw=2.5, label=M.PASS_LABEL)]
    axs[0].set_ylim(0.01, 1.3)
    axs[0].legend(loc="lower left", fontsize=14)
    axs[3].legend(handles=handles[-3:], loc="lower right", fontsize=14)
    fig.subplots_adjust(wspace=0.28)
    fig.text(0.01, -0.05, "Absorptive multislice, row (c), seeds 1 and 2; 3 µm underfocus, Cs 2.7 mm, coherent; "
             "shot noise of one 10 mrad tilt at 3 e/Å², zero-loss. Error relative to our 10 mrad model, not to experiment",
             ha="left", va="top", fontsize=12, color=style.INK2)
    style.save(fig, out / "aperture_effect.png")
    print(out / "aperture_effect.png")
    backup(res, t, j, out)


def _end_label(ax, x, y, text, col, dy=0.0):
    ax.annotate(text, (x, y), xytext=(8, dy), textcoords="offset points", va="center", ha="left",
                fontsize=15, color=col)


def backup(res, t, j, out):
    """Slide-ready backup figure: zero-loss kept, L and the contrast (= signal-to-noise per tilt)
    relative to 10 mrad on top; the band error against 10 mrad with the pass line below. Every
    line is labelled at its end. No aperture means the electrons past the band limit are added
    back as a flat background."""
    cases = [("10 mrad (70 µm)", "10 mrad", "kept", None, style.INK),
             ("14.3 mrad (100 µm)", "14.3 mrad", "kept", "err_over_shot", style.CAT[0]),
             ("No aperture", "none", "kept_addback", "err_over_shot_addback", style.CAT[1])]
    fig = plt.figure(figsize=(21, 12.5))
    gs = fig.add_gridspec(2, 3, hspace=0.45, wspace=0.45)
    xt = [25, 50, 100, 200, 400, 800]

    def xaxis(ax):
        ax.set_xscale("log")
        ax.set_xticks(xt)
        ax.set_xticklabels([f"{x:g}" for x in xt])
        ax.xaxis.set_minor_formatter(NullFormatter())
        ax.set_xlim(20, 1900)
        ax.set_xlabel("Thickness (nm)")

    ax = fig.add_subplot(gs[0, 0])
    k10 = np.array([r["kept"] for r in res["10 mrad"]["rows"]])
    for i, (lab, key, kk, _, col) in enumerate(cases):
        kept = np.array([r[kk] for r in res[key]["rows"]])
        ax.plot(t, kept, "-", color=col, marker="o")
        _end_label(ax, t[-1], kept[-1], lab.split(" (")[0], col, dy=(-9, 0, 9)[i])
    ax.set_yscale("log")
    ax.set_ylim(0.03, 1.2)
    xaxis(ax)
    ax.set_ylabel("Zero-loss fraction kept")
    ax.set_title("Electrons in the image")

    ax = fig.add_subplot(gs[0, 1])
    for lab, key, kk, _, col in cases:
        L = np.array([-x / np.log(r[kk]) for x, r in zip(t, res[key]["rows"])])
        ax.plot(t, L, "-", color=col, marker="o")
        ax.annotate(f"{lab.split(' (')[0]}, L = {np.median(L):.0f} nm", (t[0], L[0]), xytext=(0, 9),
                    textcoords="offset points", ha="left", va="bottom", fontsize=15, color=col)
    ax.axhline(395, color=style.INK2, ls=":", lw=2)
    ax.annotate("Ice, inelastic only, 395 nm (Rice 2018)", (22, 395), xytext=(0, 6), textcoords="offset points",
                fontsize=14, color=style.INK2)
    ax.set_ylim(250, 420)
    xaxis(ax)
    ax.set_ylabel("L = −t / ln(fraction kept) (nm)")
    ax.set_title("Attenuation length L")

    ax = fig.add_subplot(gs[0, 2])
    for lab, key, kk, _, col in cases:
        kept = np.array([r[kk] for r in res[key]["rows"]])
        sc = k10 / kept
        ax.plot(t, sc, "-", color=col, marker="o")
        _end_label(ax, t[-1], sc[-1], lab.split(" (")[0], col)
    ax.set_ylim(0.4, 1.05)
    xaxis(ax)
    ax.set_ylabel("Relative to 10 mrad")
    ax.set_title("Contrast and signal / noise per tilt")

    for i, b in enumerate(M.BANDS):
        ax = fig.add_subplot(gs[1, i])
        for lab, key, _, ek, col in cases[1:]:
            e = np.array([r[ek][b] for r in res[key]["rows"]])
            ax.plot(t, e, "-", color=col, marker="o")
            _end_label(ax, t[-1], e[-1], lab.split(" (")[0], col, dy=-8 if key == "none" else 0)
        ax.axhline(M.PASS_FRACTION, color=M.PASS_COLOR, ls="--", lw=2.5)
        ax.annotate("Pass line, 10% of the shot noise of one tilt", (22, M.PASS_FRACTION), xytext=(0, 6),
                    textcoords="offset points", fontsize=14, color=M.PASS_COLOR)
        ax.set_yscale("log")
        ax.set_ylim(1e-4, 0.3)
        xaxis(ax)
        ax.set_title(BAND_TITLE[b])
        if i == 0:
            ax.set_ylabel("Difference from 10 mrad /\nshot noise of one tilt")
    fig.text(0.07, 0.02,
             "Absorptive multislice of the cell, atomic proteins in atomic water, seeds 1 and 2; 300 kV, 3 µm underfocus, "
             "Cs 2.7 mm, coherent; zero-loss filter; 3 e/Å² per tilt.\nNo aperture: everything to the 26.5 mrad band limit, "
             "plus the electrons scattered past it added back as a flat background.\nAll three apertures come from one simulation "
             "(350 s per seed on one L40S); re-imaging takes 0.5 s per image. Errors relative to the 10 mrad image, not to experiment.",
             ha="left", va="top", fontsize=13, color=style.INK2)
    style.GRID_NOTE = f"{j['n']}² pixels of {j['pixel_A']:.4f} Å ({j['n'] * j['pixel_A'] / 10:g} nm field)"
    style.save(fig, out / "aperture_backup.png")
    print(out / "aperture_backup.png")


if __name__ == "__main__":
    main()
