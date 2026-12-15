"""Two charts for the combined slide 'Sample: Bonding and Charge' of deck v23.

    ~/data/icecore/env/scene/bin/python fig_v23.py

Left: mean inner potential of vitreous ice, from talk/mip/values.py. Right: error when bonding or charged residues are
left out, from Talks/2026_CZI_cryoET/sample_potential/potential_models.json. Both are drawn at slide size.
"""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "physics_ladder"))
import slide_style as S  # noqa: E402

TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
OUT = TALK / "synthesis"
S.apply(15)
BLUE, GREY = "#257de0", "#8c8c8c"

# mean inner potential -------------------------------------------------------------------------------
W, H = 6.1, 3.35
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([2.3 / W, 0.62 / H, 2.55 / W, (H - 0.72) / H])
scale = 0.94 / 0.997                     # liquid water to the density of vitreous ice
rows = [("Isolated atoms", "Kirkland", 4.865 * scale, None, S.INK),
        ("Liquid water, scaled", "Yesibolati et al. 2020", 4.48 * scale, 0.19 * scale, BLUE),
        ("Vitreous ice", "Harscher and Lichte 1998", 3.5, 1.2, GREY)]
ax.axvspan(4.48 * scale - 0.19 * scale, 4.48 * scale + 0.19 * scale, color=BLUE, alpha=0.18, lw=0)
for i, (name, ref, v, e, c) in enumerate(rows):
    y = -i
    ax.errorbar(v, y, xerr=e, fmt="o", color=c, ms=9, lw=2.2, capsize=5, capthick=2)
    ax.text(2.1, y + 0.13, name, ha="right", va="center", color=c if c != GREY else S.INK2, fontsize=15, clip_on=False)
    ax.text(2.1, y - 0.19, ref, ha="right", va="center", color=S.INK2, fontsize=12, clip_on=False)
    ax.text(5.15, y, f"{v:.2f} V" if e is None else f"{v:.2f} ± {e:.2f} V" if e < 1 else f"{v:.1f} ± {e:.1f} V",
            ha="left", va="center", color=c if c != GREY else S.INK2, fontsize=13, clip_on=False)
    print(name, round(v, 3), e)
ax.text(4.48 * scale, -2.42, "we use", color=BLUE, ha="center", va="center", fontsize=13)
ax.set_xlim(2.2, 5.05)
ax.set_ylim(-2.65, 0.45)
ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.set_xticks([2.5, 3, 3.5, 4, 4.5, 5])
ax.set_xticklabels(["", "3", "", "4", "", "5"])
ax.set_xlabel("Mean inner potential (V)", fontsize=14)
fig.savefig(OUT / "v23_mip.png")

# error if left out ----------------------------------------------------------------------------------
J = json.loads((TALK / "sample_potential/potential_models.json").read_text())


R = {r["thickness_nm"]: r for r in J["rows"]}[200]["error_over_shot"]
KEYS = list(R["bonding"])
VAL = {"Bonding": [100 * R["bonding"][k] for k in KEYS], "Charged residues, screened": [100 * R["q_born"][k] for k in KEYS]}
print(KEYS, VAL)
assert np.allclose(VAL["Bonding"], (0.87, 0.23, 0.12), rtol=0.03) and np.allclose(VAL["Charged residues, screened"], (5.5, 2.6, 0.33), rtol=0.02)
W, H = 6.1, 3.35
fig = plt.figure(figsize=(W, H))
ax = fig.add_axes([0.8 / W, 0.62 / H, 3.95 / W, (H - 0.72) / H])
x = np.arange(3)
for k, ((name, vs), c) in enumerate(zip(VAL.items(), (GREY, BLUE))):
    ax.bar(x + (k - 0.5) * 0.36, vs, 0.34, color=c, label=name)
    for xx, v in zip(x, vs):
        ax.text(xx + (k - 0.5) * 0.36, v / 1.12, f"{v:.1f}%", ha="center", va="top", fontsize=13, color="white", fontweight="bold")
ax.set_yscale("log")
ax.set_ylim(0.03, 60)
ax.set_xlim(-0.5, 2.5)
ax.minorticks_off()
ax.set_yticks([0.1, 1, 10])
ax.set_yticklabels(["0.1%", "1%", "10%"])
for v, lab, ls in ((10, "one tomogram", "-"), (1, "average of 10", (0, (4, 3))), (0.1, "average of 100", (0, (1, 2)))):
    ax.axhline(v, color=S.INK, lw=1.3, ls=ls, zorder=0)
    ax.text(2.55, v, lab, fontsize=12, va="center", ha="left", clip_on=False)
ax.grid(False)
ax.set_xticks(x)
ax.set_xticklabels(["20 Å\nshapes", "7 Å\nhelices", "3 Å\nside chains"], fontsize=13)
ax.legend(loc="upper left", bbox_to_anchor=(0.0, 1.04), fontsize=13, ncol=2, columnspacing=1.0, handlelength=1.0, handletextpad=0.4)
fig.savefig(OUT / "v23_bonding_charge.png")
