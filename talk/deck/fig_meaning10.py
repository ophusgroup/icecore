"""Chart for "Benchmark: Meaning of 10% Error" (meaning10.py): correlation with the true structure against resolution.

    ~/data/icecore/env/scene/bin/python fig_meaning10.py

Signal S(q): ring-averaged power of the noise-free 20S proteasome image (protein piece, all atoms with H), without the
CTF, times exp(-B q^2 / 2) with B = 100 A^2. White noise sets the resolution limit at 3 A, where FSC = 0.143, so
S / noise = 2 FSC / (1 - FSC) = 0.33 and the map correlates C = sqrt(S / (S + 1)) = 0.50 with the true structure
(Rosenthal & Henderson 2003). A model whose error is a fraction e of that noise, unrelated to the signal, correlates
C = sqrt(S / (S + e)). Also runs a Monte Carlo check with noisy half sets, and writes meaning10.json.
"""
import json
import math
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

D = Path.home() / "data/icecore/talk/protein/box_proteasome_20S_n1024_L256.npz"
OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/pass_line"
EPS, LIM, B = (0.1, 0.3, 1.0), 3.0, 100.0
d = np.load(D)
info = json.loads(str(d["info"]))
n, dx = info["n"], info["dx"]
q1 = np.fft.fftfreq(n, dx)
q = np.hypot(q1[:, None], q1[None])
phase = np.angle(d["all"])
F = np.fft.fft2(phase - phase.mean()) * np.exp(-B * q * q / 4)
edges = np.linspace(0, 0.5, 101)
cen = 0.5 * (edges[1:] + edges[:-1])
k = np.digitize(q.ravel(), edges)
ring = lambda a: np.bincount(k, a.ravel(), minlength=102)[1:101]                    # noqa: E731
S = ring(np.abs(F) ** 2) / ring(np.ones_like(q))
w = np.hanning(9)
w /= w.sum()
ls = np.log(S)
S = np.exp(np.convolve(np.pad(ls, 4, mode="edge"), w, "valid"))
s_lim = 2 * 0.143 / (1 - 0.143)
noise = np.interp(1 / LIM, cen, S) / s_lim
num = dict(signal_over_noise_at_limit=s_lim, data=math.sqrt(s_lim / (s_lim + 1)),
           model={f"{e:g}": math.sqrt(s_lim / (s_lim + e)) for e in EPS},
           error_over_weakest_signal={f"{e:g}": e / s_lim for e in EPS},
           less_dose_pct={f"{e:g}": 100 * e / (1 + e) for e in EPS})

rng = np.random.default_rng(1)
nz = lambda p: np.fft.fft2(rng.normal(0, math.sqrt(p) / n, (n, n)))                  # noqa: E731
C = lambda a, b: (ring((a * b.conj()).real) / np.sqrt(ring(abs(a) ** 2) * ring(abs(b) ** 2)))[abs(cen - 1 / LIM) < 0.012].mean()  # noqa: E731,E501
h1, h2 = F + nz(2 * noise), F + nz(2 * noise)
num["monte_carlo_at_limit"] = dict(half_set_fsc=C(h1, h2), data=C((h1 + h2) / 2, F),
                                   **{f"model_{e:g}": C(F + nz(e * noise), F) for e in EPS})
(Path(__file__).parent / "meaning10.json").write_text(json.dumps(num, indent=1, default=float))
print(json.dumps(num, indent=1, default=float))

GREEN, ORANGE, RED = "#007A5E", "#C96A00", "#B01E1E"
plt.rcParams.update({"font.family": "Arial", "font.size": 16})
fig, ax = plt.subplots(figsize=(5.7, 4.35))
x = np.linspace(1 / 12, 1 / LIM, 300)                        # up to the resolution limit
curve = lambda e: np.sqrt(1 / (1 + e * np.exp(np.interp(x, cen, np.log(noise / S)))))    # noqa: E731
ax.plot(x, curve(1.0), color="k", lw=3.2, zorder=3)
ax.plot(x, curve(1.0), color=RED, lw=3.2, ls=(0, (2.2, 2.2)), zorder=4)
ax.plot(x, curve(0.3), color=ORANGE, lw=3.0, zorder=3)
ax.plot(x, curve(0.1), color=GREEN, lw=3.8, zorder=5)
ax.axvline(1 / LIM, color="#777777", lw=1.3, ls="--", zorder=1)
ax.text(1 / LIM - 0.004, 0.035, "resolution limit\nFSC = 0.143", ha="right", va="bottom", color="#555555", fontsize=14, linespacing=1.15)
for e, c in ((0.1, GREEN), (0.3, ORANGE), (1.0, "k")):
    y = math.sqrt(s_lim / (s_lim + e))
    ax.plot([1 / LIM], [y], "o", color=c, ms=9, zorder=6)
    ax.text(1 / LIM + 0.006, y, f"{y:.2f}", color=c, fontsize=19, fontweight="bold", va="center", zorder=7)
ax.text(0.092, 0.59, "data, Poisson noise only", color="k", fontweight="bold", fontsize=15.5)
ax.text(0.092, 0.49, "model, error / Poisson noise:", color="#333333", fontsize=15.5)
ax.text(0.105, 0.40, "10%", color=GREEN, fontweight="bold", fontsize=16)
ax.text(0.105, 0.31, "30%", color=ORANGE, fontweight="bold", fontsize=16)
ax.text(0.105, 0.22, "100%", color=RED, fontweight="bold", fontsize=16)
ax.set(xlim=(1 / 12, 1 / 2.72), ylim=(0, 1.04), yticks=(0, 0.25, 0.5, 0.75, 1))
ax.set_xticks([1 / 10, 1 / 7, 1 / 5, 1 / 4, 1 / 3], ["10", "7", "5", "4", "3"])
ax.set_xlabel("Resolution (Å)")
ax.set_ylabel("Correlation with the true structure")
ax.spines[["top", "right"]].set_visible(False)
fig.tight_layout(pad=0.4)
fig.savefig(OUT / "meaning10.png", dpi=250)
