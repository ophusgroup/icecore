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


BAND_DECK = {"20A": ("20 Å shape", "16–25 Å"), "7A": ("7 Å helices, sheets", "5.6–8.75 Å"),
             "3A": ("3 Å side chains", "2.4–3.75 Å")}


def backup(res, t, j, out):
    """Slide-ready backup figure, sized to be shown about 6.7 in wide (fonts near 10 pt there):
    zero-loss fraction kept, L and the contrast (= signal-to-noise per tilt) relative to 10 mrad on
    top; the band error against 10 mrad with the pass line below. One shared legend names every line;
    no footnote (the slide carries the conditions). No aperture means the electrons past the band
    limit are added back as a flat background."""
    cases = [("10 mrad (70 µm)", "10 mrad", "kept", None, style.INK),
             ("14.3 mrad (100 µm)", "14.3 mrad", "kept", "err_over_shot", style.CAT[0]),
             ("No aperture", "none", "kept_addback", "err_over_shot_addback", style.CAT[1])]
    xt = [25, 100, 400]
    rc = {"xtick.labelsize": 16, "ytick.labelsize": 16, "axes.labelsize": 18, "axes.titlesize": 19,
          "lines.linewidth": 2.6, "lines.markersize": 7}
    with plt.rc_context(rc):
        fig = plt.figure(figsize=(11, 7.6))
        gs = fig.add_gridspec(2, 3, hspace=0.62, wspace=0.42, left=0.09, right=0.97, top=0.82, bottom=0.08)

        def xaxis(ax):
            ax.set_xscale("log")
            ax.set_xticks(xt)
            ax.set_xticklabels([f"{x:g}" for x in xt])
            ax.set_xticks([50, 200, 800], minor=True)
            ax.xaxis.set_minor_formatter(NullFormatter())
            ax.tick_params(axis="x", which="minor", length=5)
            ax.set_xlim(19, 1000)
            ax.set_xlabel("Thickness (nm)")

        ax = fig.add_subplot(gs[0, 0])
        k10 = np.array([r["kept"] for r in res["10 mrad"]["rows"]])
        for lab, key, kk, _, col in cases:
            ax.plot(t, [r[kk] for r in res[key]["rows"]], "-", color=col, marker="o")
        ax.set_yscale("log")
        ax.set_ylim(0.03, 1.3)
        xaxis(ax)
        ax.set_ylabel("Fraction kept")
        ax.set_title("Zero-loss electrons")

        ax = fig.add_subplot(gs[0, 1])
        for i, (lab, key, kk, _, col) in enumerate(cases):
            L = np.array([-x / np.log(r[kk]) for x, r in zip(t, res[key]["rows"])])
            ax.plot(t, L, "-", color=col, marker="o")
            above = i == 1
            ax.annotate(f"{np.median(L):.0f} nm", (t[0], L[0]), xytext=(0, 8 if above else -9),
                        textcoords="offset points", ha="left", va="bottom" if above else "top",
                        fontsize=15, color=col)
        ax.axhline(395, color=style.INK2, ls=":", lw=2)
        ax.annotate("Ice, inelastic only (Rice 2018)", (21, 395), xytext=(0, 5), textcoords="offset points",
                    fontsize=13, color=style.INK2)
        ax.set_ylim(255, 425)
        xaxis(ax)
        ax.set_ylabel("L (nm)")
        ax.set_title("Attenuation length")

        ax = fig.add_subplot(gs[0, 2])
        for lab, key, kk, _, col in cases:
            kept = np.array([r[kk] for r in res[key]["rows"]])
            ax.plot(t, k10 / kept, "-", color=col, marker="o")
        ax.set_ylim(0.4, 1.05)
        xaxis(ax)
        ax.set_ylabel("Relative to 10 mrad")
        ax.set_title("Contrast and S/N per tilt")

        for i, b in enumerate(M.BANDS):
            ax = fig.add_subplot(gs[1, i])
            for lab, key, _, ek, col in cases[1:]:
                ax.plot(t, [r[ek][b] for r in res[key]["rows"]], "-", color=col, marker="o")
            ax.axhline(M.PASS_FRACTION, color=M.PASS_COLOR, ls="--", lw=2.5)
            ax.set_yscale("log")
            ax.set_ylim(1e-4, 0.5)
            xaxis(ax)
            name, rng = BAND_DECK[b]
            ax.set_title(name, pad=22)
            ax.text(0.5, 1.02, rng, transform=ax.transAxes, ha="center", va="bottom", fontsize=14, color=style.INK2)
            if i == 0:
                ax.set_ylabel("Difference from 10 mrad /\nshot noise of one tilt")
        handles = [plt.Line2D([], [], color=col, marker="o", lw=2.6, label=lab) for lab, _, _, _, col in cases]
        handles.append(plt.Line2D([], [], color=M.PASS_COLOR, ls="--", lw=2.5,
                                  label="Pass line, 10% of the shot noise of one tilt"))
        fig.legend(handles=handles[:3], loc="upper center", ncol=3, bbox_to_anchor=(0.54, 1.0), fontsize=16,
                   handlelength=1.8, columnspacing=1.6)
        fig.legend(handles=handles[3:], loc="upper center", ncol=1, bbox_to_anchor=(0.54, 0.945), fontsize=16,
                   handlelength=1.8)
        style.save(fig, out / "aperture_backup.png", grid_note=False)
    print(out / "aperture_backup.png")


if __name__ == "__main__":
    main()
