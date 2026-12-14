"""Seam test and projected power spectrum of the water after the seeding change:  python water_projection_check.py"""
import sys
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import water as W

# 1. seam: the same molecules from two different chunk grids
L = 128.0
a = W.WaterGenerator(L, L, seed=7, chunk_cells=40)
b = W.WaterGenerator(L, L, seed=7, chunk_cells=27)
Oa, ga = (np.concatenate(x) for x in zip(*[a.chunk_oxygens(i) for i in (2, 3)]))      # global cells 80..160
Ob, gb = (np.concatenate(x) for x in zip(*[b.chunk_oxygens(i) for i in (3, 4, 5)]))   # global cells 81..162
ia, ib = np.intersect1d(ga, gb, return_indices=True)[1:]
d = np.abs(Oa[ia] - Ob[ib])
d[:, :2] = np.minimum(d[:, :2], L - d[:, :2])
print(f"seam test: {len(ia)} molecules in both chunk grids, largest difference {d.max():.2e} A")

# 2. projection through one chunk, old and new seeding
L = 256.0
fig, axs = plt.subplots(2, 2, figsize=(9, 9))
for row, kj in enumerate((1, 4)):
    g = W.WaterGenerator(L, L, seed=5, jitter_order=kj, row_shift=kj > 1)
    O = np.concatenate([g.chunk_oxygens(i)[0] for i in (3, 4)])
    n = 512                                                    # 0.5 A pixels
    im = np.histogram2d(O[:, 0] % L, O[:, 1] % L, bins=n, range=[[0, L], [0, L]])[0]
    P = np.abs(np.fft.fftshift(np.fft.fft2(im - im.mean()))) ** 2 / len(O)
    k = np.fft.fftshift(np.fft.fftfreq(n, L / n)) * 2 * np.pi
    c = n // 2
    spot = P[c + int(round(L / g.ax)), c]
    print(f"jitter order {kj}: projected power at the grid reflection {spot:.2f} (mean of the spectrum {P.mean():.2f}), largest pixel {P.max():.2f}")
    f = 4
    imb = im.reshape(n // f, f, n // f, f).sum((1, 3))
    axs[row, 0].imshow(imb.T, cmap="gray", origin="lower", extent=[0, L / 10, 0, L / 10], interpolation="nearest")
    axs[row, 0].set_title(f"projected water, 25 nm thick, 2 A pixels\n{'old seeding (one cell)' if kj == 1 else 'current seeding (four cells, row offsets)'}", fontsize=10)
    axs[row, 0].set_xlabel("x (nm)"); axs[row, 0].set_ylabel("y (nm)")
    axs[row, 1].imshow(np.log10(P.T + 1e-3), cmap="magma", origin="lower", extent=[k[0], k[-1], k[0], k[-1]], vmin=-1.5, vmax=1.5)
    axs[row, 1].set_xlim(-4, 4); axs[row, 1].set_ylim(-4, 4)
    axs[row, 1].set_title("power spectrum (log scale)", fontsize=10)
    axs[row, 1].set_xlabel("q_x (1/A)"); axs[row, 1].set_ylabel("q_y (1/A)")
fig.tight_layout()
out = Path(__file__).resolve().parents[1] / "figs" / "water_projection_check.png"
fig.savefig(out, dpi=130)
print("wrote", out)
