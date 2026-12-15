"""Threshold slide: data minus model for one tilt, with a model error of 1, 10, 100 and 1000% of the Poisson noise power.

    /Users/cophus/repos/tempest/.venv/bin/python fig_threshold.py OUT.png

Error: weak phase projection minus absorptive multislice, benchmark lamella, 200 nm, scaled so that its power in the 20 Å band
(16 to 25 Å) is the given fraction of the Poisson noise power of one 3 e/Å² tilt. Display: 20 Å low pass, one gray scale.
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

font_manager.fontManager.addfont("/System/Library/Fonts/Supplemental/Arial.ttf")
font_manager.fontManager.addfont("/System/Library/Fonts/Supplemental/Arial Bold.ttf")
R = Path.home() / "data/icecore/forward/runs/cell1000mip_rowc/images"
L, DOSE, KEEP = 1000.0, 3.0, 0.49                                  # field (Å), e/Å² per tilt, zero-loss fraction at 200 nm
LEVELS = [0.01, 0.1, 1.0, 10.0]
INK, GREEN, AMBER, RED = "#191919", "#007a5a", "#c96a00", "#b01e1e"
COL = [INK, GREEN, AMBER, RED]


def load(r):
    a = np.load(R / f"r{r}_t2000.npy", mmap_mode="r")
    a = np.asarray(a[0] if a.ndim == 3 else a, dtype=np.float64)
    return a - a.mean()


ref, weak = load(5), load(1)
n = ref.shape[0]
f = np.fft.fftfreq(n, L / n)
q = np.hypot(f[:, None], f[None, :])
low = np.exp(-0.5 * (q / (1 / 20 / 1.1774)) ** 2)                 # half amplitude at 20 Å
band = (q > 1 / 25) & (q < 1 / 16)
E = np.fft.fft2(weak - ref)
px = (L / n) ** 2
noise = np.random.default_rng(3).normal(0, 1 / np.sqrt(DOSE * KEEP * px), (n, n))
N = np.fft.fft2(noise)
scale = np.sqrt((np.abs(N[band]) ** 2).mean() / (np.abs(E[band]) ** 2).mean())
print("error as simulated, 20 Å band:", 1 / scale ** 2)
tiles = [np.fft.ifft2((N + np.sqrt(e) * scale * E) * low).real for e in LEVELS]
c = int(sys.argv[2]) if len(sys.argv) > 2 else 0
m = int(600 / (L / n))
tiles = [t[:m, c:c + m] for t in tiles]
v = 2.6 * tiles[0].std()

plt.rcParams.update({"font.family": "Arial", "font.size": 15, "text.color": INK, "axes.labelcolor": INK, "axes.edgecolor": "#9a9a9a",
                     "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False})
W, H = 12.7, 5.1
fig = plt.figure(figsize=(W, H))
X0, DX, S = 3.6, 2.5, 2.3                                         # centre of the first column, pitch, tile size (in)
Y = 2.35
fig.patches.append(plt.Rectangle(((X0 + DX - 1.22) / W, 0.0), 2.44 / W, 1.0, transform=fig.transFigure, fc="#e3f1ec", ec="none", zorder=-5))
for k, (t, e) in enumerate(zip(tiles, LEVELS)):
    a = fig.add_axes([(X0 + k * DX - S / 2) / W, Y / H, S / W, S / H])
    a.imshow(t, cmap="gray", vmin=-v, vmax=v, interpolation="bilinear")
    a.set(xticks=[], yticks=[])
    for sp in a.spines.values():
        sp.set(visible=True, color="#9a9a9a", lw=0.8)
    fig.text((X0 + k * DX) / W, (Y + S + 0.1) / H, f"{100 * e:,.0f}%", ha="center", va="bottom", fontsize=21, fontweight="bold", color=COL[k])
fig.text(0.05 / W, (Y + S + 0.12) / H, "Model error", fontsize=18, fontweight="bold", va="bottom")
fig.text(0.05 / W, (Y + S + 0.08) / H, "% of Poisson noise power", fontsize=13, color="#555555", va="top")
fig.text(0.05 / W, (Y + S / 2 - 0.05) / H, "Image\nminus model", fontsize=18, fontweight="bold", va="center")
fig.text(0.05 / W, (Y + S / 2 - 0.42) / H, "one tilt, 3 e/Å²\n200 nm lamella\n20 Å filter, for display", fontsize=13, color="#555555", va="top")
a = fig.add_axes([(X0 - DX / 2) / W, 0.1 / H, 4 * DX / W, 2.0 / H])
x = np.linspace(-2.5, 1.5, 400)
a.axhline(1, color="#8a8f98", lw=1.6, ls="--", zorder=1)
a.plot(x, np.sqrt(1 + 10 ** x), color=INK, lw=3, zorder=2)
for k, e in enumerate(LEVELS):
    y = np.sqrt(1 + e)
    a.plot(np.log10(e), y, "o", ms=12, color=COL[k], zorder=3)
    a.annotate(f"+{100 * (y - 1):.0f}%" if e > 0.05 else "+0.5%", (np.log10(e), y), xytext=(0, 12) if k < 3 else (-14, 0), textcoords="offset points",
               ha="center" if k < 3 else "right", va="bottom" if k < 3 else "center", fontsize=18, fontweight="bold", color=COL[k])
a.set(xlim=(-2.5, 1.5), ylim=(0.6, 3.9), xticks=[], yticks=[])
a.spines["left"].set_visible(False)
a.text(1.48, 0.93, "Poisson noise", ha="right", va="top", fontsize=14, color="#6a6f78")
fig.text(0.05 / W, 1.05 / H, "Total noise", fontsize=18, fontweight="bold", va="center")
fig.text(0.05 / W, 0.82 / H, "rms, Poisson and model error", fontsize=13, color="#555555", va="top")
fig.savefig(sys.argv[1], dpi=220, facecolor="none", transparent=True)
