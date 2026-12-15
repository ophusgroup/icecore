"""Chart for "Benchmark: Meaning of 10% Error" (meaning10.py): resolution against number of particles, with a model error.

    ~/data/icecore/env/scene/bin/python fig_meaning10.py

Measured anchor: 70S ribosomes in M. pneumoniae cells, 17,890 particles, 3.5 A, B = 86 A^2, cells about 160 nm thick
(Tegunov et al., Nat. Methods 18, 186, 2021). Line: 1/d^2 = 1/d0^2 + (2 / B) ln(N / N0) (Rosenthal & Henderson 2003).
A model error of a fraction e of the Poisson noise power is added as noise: the same as N / (1 + e) particles, so
1/d'^2 = 1/d^2 - 2 ln(1 + e) / B, and (1 + e) times the particles for the same resolution, at any resolution and any B.
Writes meaning10.json.
"""
import json
import math
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/pass_line"
N0, D0, B, EPS = 17890, 3.5, 86.0, (0.0, 0.1, 0.3, 1.0)
inv2 = lambda n, e: 1 / D0**2 + 2 / B * np.log(np.asarray(n, float) / N0 / (1 + e))               # noqa: E731
limit = {f"{e:g}": float(inv2(N0, e) ** -0.5) for e in EPS}
num = dict(N0=N0, d0_A=D0, B_A2=B, limit_A=limit, particles_for_d0={f"{e:g}": N0 * (1 + e) for e in EPS},
           limit_B_half={f"{e:g}": (1 / D0**2 - 4 * math.log(1 + e) / B) ** -0.5 for e in EPS},
           limit_B_double={f"{e:g}": (1 / D0**2 - math.log(1 + e) / B) ** -0.5 for e in EPS})
(HERE / "meaning10.json").write_text(json.dumps(num, indent=1))
print(json.dumps(num, indent=1))

GREEN, ORANGE, RED = "#007A5E", "#C96A00", "#B01E1E"
plt.rcParams.update({"font.family": "Arial", "font.size": 16})
fig, ax = plt.subplots(figsize=(6.2, 4.35))
n = np.array([5000, 50000])
ax.axvline(N0, color="#777777", lw=1.3, ls="--", zorder=1)
for e, c in ((1.0, RED), (0.3, ORANGE), (0.1, GREEN), (0.0, "k")):
    ax.plot(n, inv2(n, e), color=c, lw=3, zorder=3)
    ax.plot([N0], [inv2(N0, e)], "o", color=c, ms=9, zorder=6)
for e, c, lab, y in ((0.0, "k", "measured", 0.1105), (0.1, GREEN, "with 10% model error", 0.1050), (0.3, ORANGE, "with 30% model error", 0.0995), (1.0, RED, "with 100% model error", 0.0940)):
    ax.text(5250, y, lab, color=c, fontsize=16.5, fontweight="bold", va="center")
for e, c, dy in ((0.0, "k", 0.0048), (1.0, RED, -0.0052)):
    ax.text(N0 * (0.955 if e == 0 else 1.05), inv2(N0, e) + dy, f"{limit[f'{e:g}']:.2f} Å", color=c, fontsize=16.5, fontweight="bold", ha="right" if e == 0 else "left", va="center")
ax.text(N0 * 1.04, 0.0425, "17,890 ribosomes", color="#555555", fontsize=15, va="center")
ax.set_xscale("log")
ax.minorticks_off()
ax.set(xlim=(4900, 51000), ylim=(0.037, 0.115))
ax.set_xticks([5000, 10000, 20000, 50000], ["5,000", "10,000", "20,000", "50,000"])
tk = (5, 4.5, 4, 3.5, 3.2, 3)
ax.set_yticks([1 / a**2 for a in tk], [f"{a:g}" for a in tk])
ax.set_xlabel("Number of particles")
ax.set_ylabel("Resolution (Å), FSC = 0.143")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "meaning10_particles.png", dpi=250)
