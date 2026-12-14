"""The same region of one lamella imaged by each rung of the ladder, at three thicknesses.

    ~/data/icecore/env/scene/bin/python fig_ladder_images.py [TAG] [CROP_A]

Reads the noise-free contrast images $ICECORE_DATA/forward/runs/TAG/images/r{rung}_t{A}.npy
written by forward/scripts/run_ladder.py, centers them on the reference target, low-pass
filters them with a Gaussian of 1/e^0.5 radius 0.15 1/Å (about 7 Å) and shows each row on
the gray scale of its multislice image (±3 standard deviations).
"""
import json
import sys

import matplotlib.pyplot as plt
import numpy as np

import slide_style as S

TAG = sys.argv[1] if len(sys.argv) > 1 else "standin_F256_px0.25_dz2.5"
CROP = float(sys.argv[2]) if len(sys.argv) > 2 else 200.0
S.apply(14)
root = S.RUNS / TAG
A = np.load(root / "analysis.npz")
summ = json.loads(next(root.glob("seed*/summary.json")).read_text())
dx = summ["dx"]


def lowpass(img, q_cut=0.15):
    q = np.fft.fftfreq(img.shape[0], d=dx)
    qq = np.hypot(q[:, None], q[None, :])
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-0.5 * (qq / q_cut) ** 2)).real


def centred(img):
    m = img.shape[0]
    sx = int(round(m / 2 - A["target"][0] / dx))
    sy = int(round(m / 2 - A["target"][1] / dx))
    return np.roll(img, (sx, sy), axis=(0, 1))


rungs, thick = (1, 2, 3, 4), (250, 2000, 8000)
short = {1: "Weak phase", 2: "Strong phase", 3: "Single scatt.", 4: "Multislice"}
fig, axs = plt.subplots(len(thick), len(rungs), figsize=(4.75, 3.55))
w = int(CROP / dx)
for i, t in enumerate(thick):
    ref = lowpass(centred(np.load(root / "images" / f"r4_t{t}.npy")))
    c0 = ref.shape[0] // 2
    sl = np.s_[c0 - w // 2:c0 + w // 2, c0 - w // 2:c0 + w // 2]
    vmax = 3 * ref[sl].std()
    for j, r in enumerate(rungs):
        ax = axs[i, j]
        img = ref if r == 4 else lowpass(centred(np.load(root / "images" / f"r{r}_t{t}.npy")))
        ax.imshow(img[sl].T, cmap="gray", vmin=-vmax, vmax=vmax, origin="lower", interpolation="lanczos")
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for sp in ax.spines.values():
            sp.set_visible(False)
        if i == 0:
            ax.set_title(short[r], fontsize=12, color=S.RUNG_COLOR[r], pad=3, fontweight="bold")
        if j == 0:
            ax.set_ylabel(f"{t // 10} nm", fontsize=13)
fig.subplots_adjust(wspace=0.04, hspace=0.04, left=0.07, right=1, bottom=0, top=0.93)
fig.savefig(S.OUT / "ladder_images.png")
print("crop", CROP, "A, dx", dx)
