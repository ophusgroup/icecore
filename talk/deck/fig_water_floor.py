"""Chart for the second slide of meaning10.py: noise in one tilt that no model can predict.

    ~/data/icecore/env/scene/bin/python fig_meaning10.py

Water: power of the difference of two benchmark images with the same proteins and new water positions, over 2, divided
by the Poisson (shot) noise power of one 3 e/A^2 tilt (talk/synthesis/error_table.json, run cell1000mip_rowc). Each in
its resolution band. Writes water_floor.json.
"""
import json
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/pass_line"
T = json.loads((HERE.parent / "synthesis/error_table.json").read_text())
G = json.loads((HERE.parent / "synthesis/grid_numbers.json").read_text())["cells"]
t = np.array(T["thicknesses_nm"])
water = {b: [100 * s[b] / p for s, p in zip(T["solvent"], T["shot"])] for b in ("20A", "7A", "3A")}
mid = [v for b in water.values() for x, v in zip(t, b) if 100 <= x <= 400]
num = dict(thickness_nm=t.tolist(), water_over_poisson_pct=water, water_100_to_400_nm=[min(mid), max(mid)],
           less_dose_pct={f"{e:g}": 100 * e / (1 + e) for e in (0.1, 0.3, 1.0)},
           at_200_nm_pct={n: {b: 100 * G[c]["total"][b][3] for b in water} for n, c in
                          (("weak phase", "c1"), ("strong phase", "c2"), ("single scattering", "c3"), ("multislice", "c4"))})
(HERE / "water_floor.json").write_text(json.dumps(num, indent=1))
print(json.dumps(num, indent=1))

GREEN = "#007A5E"
plt.rcParams.update({"font.family": "Arial", "font.size": 16})
fig, ax = plt.subplots(figsize=(6.6, 4.35))
ax.axhspan(0, 10, color=GREEN, alpha=0.16, lw=0)
ax.axhline(10, color=GREEN, lw=3)
ax.axhline(100, color="k", lw=3)
for b, c, lab, y in (("3A", "#0B4F8A", "3 Å side chains", 31.5), ("7A", "#3C8DC5", "7 Å helices", 22.5), ("20A", "#86BCE0", "20 Å shapes", 15.5)):
    ax.plot(t, water[b], "-o", color=c, lw=2.8, ms=7, zorder=3)
ax.text(27, 96.5, "Poisson noise", fontweight="bold", fontsize=17, va="top")
ax.text(27, 56, "Unknown water positions", color="#0B4F8A", fontweight="bold", fontsize=17, va="center")
for x, y, c, lab in ((27, 48.5, "#0B4F8A", "3 Å side chains"), (27, 42, "#3C8DC5", "7 Å helices"), (27, 35.5, "#6AA9D6", "20 Å shapes")):
    ax.text(x, y, lab, color=c, fontsize=15, va="center")
ax.text(780, 4.6, "model error limit, 10%", color=GREEN, fontweight="bold", fontsize=17, ha="right", va="center")
ax.set_xscale("log")
ax.set(xlim=(23, 870), ylim=(0, 108), yticks=(0, 20, 40, 60, 80, 100))
ax.set_xticks([25, 50, 100, 200, 400, 800], ["25", "50", "100", "200", "400", "800"])
ax.minorticks_off()
ax.set_xlabel("Lamella thickness (nm)")
ax.set_ylabel("Noise power, % of Poisson noise")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "meaning10_water.png", dpi=250)
