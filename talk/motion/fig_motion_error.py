"""Main motion slide chart: error of the image-level model against moving atoms, per term and band.

    python fig_motion_error.py [--run DIR] [--late DIR] [--out NAME]

Reads compare.json of the mallard runs (RUN_PLAN.md). Each bar is the error power of the image-level
model in one band, over the shot noise power of one tilt (3 e/A^2, energy filtered), as on every slide
of the talk (talk/deck/CONVENTIONS.md). The image-level model is the static image (times the damage
envelope of Grant and Grigorieff where damage is on); the atom-level model is the sum of 10 frames
computed from moved atoms, each frame shifted back by one rigid shift. Images at 3 um underfocus at the
lamella mid-plane. Dashed line: the proposed pass line, 10% of the shot noise power of one tilt.
Under the term names, the cost of including each term, as the time for one tilt with that term over one static tilt:
10 frames of moving atoms (cost_model.json, from fig_cost.py: atoms read once per tilt, 16 s; moving atoms,
potential and absorptive multislice 18 s per frame, timed on one L40S GPU; 5.7x, shown as about 6x) for water and tilt, "about 1x" for terms applied to the static image (damage envelope, charging lens), not timed.
With --late, hollow markers give a later tilt. Not used on the slide: the late run restarted the walk at the
start of its tilt, so its atoms carry one tilt of damage while its envelope carries the earlier dose too.
Terms missing from compare.json are left out (the log-derived stand-in has damage, water and charging only).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

import common as C

import matplotlib.pyplot as plt  # noqa: E402

BAND_KEYS = ("20A", "7A", "3A")
BAND_LABEL = {"20A": "20 Å shape", "7A": "7 Å helices, sheets", "3A": "3 Å side chains"}   # as on the scoring slide
BAND_COLOR = {"20A": "#b6d5f8", "7A": "#6aaaf0", "3A": "#257de0"}   # BLUE_RAMP of physics_ladder
PASS = 0.1
# (label, model key in compare.json, image-level reference)
TERMS = [("Damage", "damage", "aligned_vs_envelope"),
         ("Water", "water", "aligned_vs_static"),
         ("Tilt\n2 mrad", "bend2", "aligned_vs_static"),
         ("Tilt\n10 mrad", "bend10", "aligned_vs_static"),
         ("Charging", "charge", "aligned_vs_static"),
         ("All", "all", "aligned_vs_envelope")]
FRAMES = {"water", "bend2", "bend10", "all"}            # need 10 frames of moving atoms; the rest act on the static image


def values(res, key, ref):
    m = res["models"].get(key)
    return None if m is None else [m[ref][b] for b in BAND_KEYS]


def main():
    ap = argparse.ArgumentParser()
    full = C.CACHE / "mallard" / "cell1000_t1000_first"
    ap.add_argument("--run", default=str(full if (full / "compare.json").exists()
                                         else C.CACHE / "mallard" / "cell1000_t1000_first_log"))
    ap.add_argument("--late", default="")
    ap.add_argument("--local", action="store_true", help="local motion of 1 and 6 Å per tilt instead of lamella tilts")
    ap.add_argument("--out", default="fig_motion_error.png")
    ap.add_argument("--ymin", type=float, default=1e-4)
    ap.add_argument("--ymax", type=float, default=10)
    args = ap.parse_args()
    first = json.loads((Path(args.run) / "compare.json").read_text())
    late_f = Path(args.late) / "compare.json" if args.late else None
    late = json.loads(late_f.read_text()) if late_f and late_f.exists() else None
    terms = [t for t in TERMS if t[1] in first["models"]]
    if args.local:                                     # measured local motion of lamellae (Kong 2026) instead of guessed tilts
        lad = json.loads((C.HERE / "beam_ladder.json").read_text())
        for a in (1, 6):
            first["models"][f"local{a}"] = {"aligned_vs_static": dict(zip(BAND_KEYS, lad['local_motion_linear_drift_estimate'][f'{a}A_per_tilt'].values()))}
        terms = TERMS[:2] + [("Motion\n1 Å", "local1", "aligned_vs_static"), ("Motion\n6 Å", "local6", "aligned_vs_static")] + [TERMS[4]]

    cost_f = C.HERE / "cost_model.json"
    ratio = json.loads(cost_f.read_text())["ratio_frames_to_static"] if cost_f.exists() else 5.7
    C.apply()
    fig, ax = plt.subplots(figsize=(7.6, 4.4))
    w = 0.26
    x = np.arange(len(terms))
    out = {}
    for j, b in enumerate(BAND_KEYS):
        ys = []
        for label, key, ref in terms:
            v = values(first, key, ref)
            ys.append(np.nan if v is None else v[j])
        ys = np.array(ys)
        out[b] = ys.tolist()
        ax.bar(x + (j - 1) * w, np.clip(ys, args.ymin * 1.01, None) - args.ymin, w, bottom=args.ymin,
               color=BAND_COLOR[b], label=BAND_LABEL[b], zorder=2)
        if late is not None:
            yl = np.array([np.nan if values(late, k, r) is None else values(late, k, r)[j] for _, k, r in terms])
            ax.plot(x + (j - 1) * w, yl, "o", mfc="white", mec=C.INK, mew=1.4, ms=7, zorder=3,
                    label="Tilt 21 of 41" if j == 2 else None)
            out[f"late_{b}"] = yl.tolist()
    for i, (label, key, ref) in enumerate(terms):          # groups too small to see get their value in words
        v = values(first, key, ref)
        if key == "charge":                                # only the lens measured in thin ice in holes; lamellae: unknown
            ax.bar(i, 1 - args.ymin, 3 * w, bottom=args.ymin, color="none", edgecolor="#f47230", lw=1.4, ls="--", zorder=3)
            ax.text(i, 1.3e-2, "lamella\nnot\nknown", ha="center", va="center", fontsize=12.5, color="#c2410c")
            ax.text(i, 6e-4, "thin ice:\n0.03%", ha="center", va="center", fontsize=12, color=C.INK)
        elif key == "local1":
            ax.text(i, max(v) * 1.6, "below 1%", ha="center", va="bottom", fontsize=13, color=C.INK)
        elif max(v) < 1e-3:
            ax.text(i, 2.5e-3, "below\n0.001", ha="center", va="bottom", fontsize=13, color=C.INK)
        if key == "water":                                 # independent atom steps break the liquid structure
            ax.text(i, 0.36, "upper bound at 20, 7 Å", ha="center", va="bottom", fontsize=13, color=C.INK)
    ax.set_yscale("log")
    ax.set_ylim(args.ymin, args.ymax)
    ax.minorticks_off()
    ticks = [10.0 ** k for k in range(int(np.ceil(np.log10(args.ymin))), int(np.floor(np.log10(args.ymax))) + 1)]
    ax.set_yticks(ticks)
    ax.set_yticklabels([("1" if k == 0 else "10" if k == 1 else f"$10^{{{k}}}$")
                        for k in (int(round(np.log10(v))) for v in ticks)])
    ax.axhline(PASS, color=C.INK, lw=1.4, ls="--", zorder=1, label="Pass line: 10% of shot noise of one tilt")
    ax.set_xticks(x)
    ax.set_xticklabels([t[0] for t in terms])
    ax.set_xlim(-0.55, len(terms) - 0.45)
    ax.set_ylabel("error / shot noise of one tilt")
    # cost row under the term names: time for one tilt over one static image
    row = dict(xycoords=("data", "axes fraction"), textcoords="offset points", ha="center", va="top", fontsize=15)
    for i, (label, key, ref) in enumerate(terms):
        ax.annotate(f"≈{ratio:.0f}×" if key in FRAMES else "≈1×", (i, 0), xytext=(0, -44), fontweight="bold",
                    color=C.INK, **row)
    ax.annotate("Cost", (-0.55, 0), xytext=(-8, -44), **{**row, "ha": "right"}, color=C.INK, fontweight="bold")
    ax.grid(False)
    for t in ticks:
        if abs(np.log10(t) - np.log10(PASS)) > 1e-6:
            ax.axhline(t, color=C.GRID, lw=0.8, zorder=0)
    ax.set_title("First tilt of the series, 3 e/Å²" if args.local else "Below the dashed line a static tilt is enough", fontsize=15, pad=8)
    h, lab = ax.get_legend_handles_labels()                # bands first, then the pass line (columns fill down)
    order = sorted(range(len(lab)), key=lambda i: lab[i].startswith("Pass"))
    ax.legend([h[i] for i in order], [lab[i] for i in order], loc="upper left", fontsize=12.5, ncol=2, columnspacing=1.2, frameon=False)
    C.save(fig, args.out)
    if args.local:
        return
    (C.HERE / "motion_error.json").write_text(json.dumps(
        dict(terms=[t[0].replace("\n", " ") for t in terms], bands=list(BAND_KEYS), first=out,
             run=args.run, late=str(late_f) if late else None,
             cost=[round(ratio, 2) if t[1] in FRAMES else 1.0 for t in terms]), indent=1))


if __name__ == "__main__":
    main()
