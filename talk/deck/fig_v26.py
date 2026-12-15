"""Accuracy chart of deck v26: the largest error of each simpler choice, with the optics and charging added to v25.

    /Users/cophus/repos/tempest/.venv/bin/python fig_v26.py
"""
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
DATA = Path.home() / "data/icecore"
for f in ("Arial.ttf", "Arial Bold.ttf"):
    font_manager.fontManager.addfont("/System/Library/Fonts/Supplemental/" + f)
INK, AXIS, RED, GREEN, ORANGE = "#191919", "#b0b0b0", "#a51c1c", "#0b8561", "#c2410c"
BANDS, PASS = ("20A", "7A", "3A"), 0.1
plt.rcParams.update({"font.family": "Arial", "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK,
                     "axes.edgecolor": AXIS, "axes.linewidth": 1.1, "axes.spines.top": False, "axes.spines.right": False})

ladder = json.loads((TALK / "physics_ladder/ladder_summary.json").read_text())
i200 = ladder["thicknesses_nm"].index(200.0)
phys = {k: max(ladder[f"ratio_{b}"][k][i200] for b in BANDS) for k in "134"}
P = np.load(DATA / "talk/protein/lamella_errors.npz")
beads = max(float(P[f"band{b}_beads_1000"]) / float(P["Pcount_1000"]) for b in BANDS)
d = np.load(DATA / "talk/water/continuum_error.npz")
cont = max(float(d[f"band_{b}_solv_2000"]) / float(d["shot_2000"]) for b in BANDS)
hyd = max(json.loads((TALK / "sample_potential/hydrogen_summary.json").read_text())["water_100nm"].values())
pot = json.loads((TALK / "sample_potential/projection_error.json").read_text())["rows"]
stamp = max(next(r for r in pot if r["thickness_nm"] == 200.0 and r["pixel_A"] < 0.3)["error_over_shot"]["stamp"].values())
opt = json.loads((DATA / "talk/beam_detection/effects_table.json").read_text())["rows"]
opt = {k: max(opt[k]["2000"][b] for b in BANDS) for k in ("ctf", "mag", "path", "mtf")}
ch = json.loads((DATA / "talk/motion/mallard/cell1000_t1000_first/compare.json").read_text())["models"]["charge"]["aligned_vs_static"]
charge = max(ch[b] for b in BANDS)
print(phys, beads, cont, hyd, stamp, opt, charge)
assert abs(beads - 0.17) < 0.006 and abs(cont - 0.38) < 0.005 and charge < 1e-3

rows = [("Physics", [("Weak phase projection", phys["1"]), ("Single scattering", phys["3"]),
                     ("Multislice without absorption", phys["4"])]),
        ("Sample", [("Continuum water", cont), ("Coarse-grained proteins*", beads), ("No charged residues", 0.055),
                    ("United-atom hydrogen*", hyd), ("No bonding", 0.0087), ("2D potentials, lookup table", stamp)]),
        ("Optics", [("No magnification distortion, 0.5%", opt["mag"]), ("No contrast transfer function", opt["ctf"]),
                    ("Same thickness at 60° tilt", opt["path"]), ("No detector blur", opt["mtf"])]),
        ("Beam effects", [("No radiation damage*", 0.46), ("Same water in every tilt*", 0.44),
                          ("No motion during one tilt*", 0.23), ("No charging*", charge)])]


def pct(v):
    v *= 100
    if v < 0.1:
        return f"{v:.1g}%"
    return f"{v:.2g}%" if v < 10 else f"{float(f'{v:.2g}'):.0f}%"


W, H = 12.7, 4.85
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([4.85 / W, 0.56 / H, 7.6 / W, 3.97 / H])
ax.set_xscale("log")
ax.set_xlim(3e-5, 10)
ax.axvspan(PASS, 10, color="#f7e9e8", lw=0, zorder=0)
y = 0.0
for g, items in rows:
    y0 = y
    for name, v in items:
        if "charging" in name:                          # known for thin ice in holes only
            ax.plot([3e-5, v], [y, y], color=ORANGE, lw=2, alpha=0.5, zorder=2)
            ax.plot(v, y, "o", mfc="white", mec=ORANGE, mew=2, ms=9, zorder=3)
            ax.text(v * 1.25, y, "0.03% in thin ice", va="center", fontsize=14.5, color=ORANGE, fontweight="bold")
            ax.annotate("", (0.125, y), (6.5e-3, y), arrowprops=dict(arrowstyle="->", color=ORANGE, lw=2, ls="--"), zorder=2)
            ax.text(0.14, y, "lamella unknown", va="center", fontsize=14.5, color=ORANGE, fontweight="bold")
            ax.text(2.4e-5, y, name, va="center", ha="right", fontsize=14.5, clip_on=False)
            y += 1
            continue
        c = RED if v > PASS else GREEN
        ax.plot([3e-5, v], [y, y], color=c, lw=2, alpha=0.35, zorder=2)
        ax.plot(v, y, "o", color=c, ms=9.5, zorder=3)
        left = 0.03 < v < PASS                          # keep the label off the 10% line
        ax.text(v / 1.25 if left else v * 1.25, y, pct(v), va="center", ha="right" if left else "left", fontsize=14,
                color=c, fontweight="bold", bbox=dict(fc="white", ec="none", pad=1.2) if left else None)
        ax.text(2.4e-5, y, name, va="center", ha="right", fontsize=14.5, clip_on=False)
        y += 1
    ax.text(-0.625, (y0 + y - 1) / 2, g, transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=18,
            fontweight="bold", clip_on=False)
    y += 0.45
ax.set_ylim(y - 0.85, -0.6)
ax.axvline(PASS, color=INK, lw=1.8, ls="--", zorder=1)
ax.text(PASS, -0.68, "one tomogram: 10%", ha="center", va="bottom", fontsize=14, clip_on=False)
ax.annotate("", (1.7e-4, -1.15), (3.5e-4, -1.15), arrowprops=dict(arrowstyle="->", color=INK, lw=1.4), annotation_clip=False)
ax.text(4.0e-4, -0.68, "average of N: 10% / N", ha="left", va="bottom", fontsize=14, clip_on=False)
ax.set_xticks([1e-4, 1e-3, 1e-2, 1e-1, 1, 10], ["0.01%", "0.1%", "1%", "10%", "100%", ""], fontsize=13)
ax.minorticks_off()
ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.set_xlabel("Largest error of the three bands / shot noise of one tilt", fontsize=14)
fig.savefig(TALK / "synthesis/v26_accuracy.png", dpi=250, facecolor="white")
