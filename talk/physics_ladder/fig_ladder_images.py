"""The same region of one lamella imaged by each rung of the ladder, at three thicknesses.

    ~/data/icecore/env/scene/bin/python fig_ladder_images.py [TAG] [CROP_A] [SHIFT]

Reads the noise-free contrast images $ICECORE_DATA/forward/runs/TAG/images/r{rung}_t{A}.npy
written by forward/scripts/run_ladder.py, centers them on the reference target, low-pass
filters them with a Gaussian of 1/e^0.5 radius 0.15 1/Å (about 7 Å) and shows each row on
the gray scale of its multislice image (±3 standard deviations). Below the panels: the defocus
(3 um underfocus, measured at the lamella mid-plane). The images have no shot noise.
SHIFT (default 0.3) moves the crop toward the lower left of the displayed panel by that fraction
of its width (Colin, v04 review: take in more of the round and membrane structures).
fig_ladder_diff.py uses the same grid and crop, so the two figures line up when the slide flips.
"""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.cm import ScalarMappable
from matplotlib.colors import Normalize

import slide_style as S

sys.path.insert(0, str(Path.home() / "repos/icecore/forward"))
from icefwd.optics import Optics  # noqa: E402  (the forward runs use the default optics)

OPT = Optics()
# Defocus is referenced to the lamella mid-plane (icefwd/optics.py): the exit wave is propagated
# back to the mid-plane before the transfer function is applied.
DEFOCUS_LABEL = f"{OPT.defocus_A / 1e4:g} µm underfocus at the lamella mid-plane, no shot noise"

TAG = sys.argv[1] if len(sys.argv) > 1 else "standin_F256_px0.25_dz2.5"
CROP = float(sys.argv[2]) if len(sys.argv) > 2 else 200.0
SHIFT = float(sys.argv[3]) if len(sys.argv) > 3 else 0.3
S.apply(14)
root = S.RUNS / TAG
A = np.load(root / "analysis.npz")
summ = json.loads(next(root.glob("seed*/summary.json")).read_text())
dx = summ["dx"]
THICK = (250, 2000, 8000)
W = int(CROP / dx)


def lowpass(img, q_cut=0.15):
    q = np.fft.fftfreq(img.shape[0], d=dx)
    qq = np.hypot(q[:, None], q[None, :])
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-0.5 * (qq / q_cut) ** 2)).real


def centred(img):
    m = img.shape[0]
    sx = int(round(m / 2 - A["target"][0] / dx))
    sy = int(round(m / 2 - A["target"][1] / dx))
    return np.roll(img, (sx, sy), axis=(0, 1))


def crop(img):
    # panels are shown as crop(img).T with origin="lower": axis 0 runs left to right, axis 1 bottom to top,
    # so the lower left is smaller indices on both axes
    c0 = img.shape[0] // 2 - int(round(SHIFT * W))
    return img[c0 - W // 2:c0 + W // 2, c0 - W // 2:c0 + W // 2]


def reference(t):
    """Low-pass absorptive multislice image (rung 5, the grid's reference), centred, and its display
    scale (3 standard deviations in the crop)."""
    ref = lowpass(centred(np.load(root / "images" / f"r5_t{t}.npy")))
    return ref, 3 * crop(ref).std()


def grid_figure(titles):
    """3 thickness rows x 4 image columns plus a colorbar strip, shared by both figures."""
    fig = plt.figure(figsize=(5.35, 3.4))
    gs = fig.add_gridspec(len(THICK), 5, width_ratios=[1, 1, 1, 1, 0.07], wspace=0.04, hspace=0.04,
                          left=0.065, right=0.86, bottom=0.085, top=0.92)
    axs = [[fig.add_subplot(gs[i, j]) for j in range(4)] for i in range(len(THICK))]
    for i, t in enumerate(THICK):
        for j, (title, color) in enumerate(titles):
            ax = axs[i][j]
            ax.set_xticks([])
            ax.set_yticks([])
            ax.grid(False)
            for sp in ax.spines.values():
                sp.set_color("#cfcfcf")
                sp.set_linewidth(0.6)
            if i == 0:
                ax.set_title(title, fontsize=11, color=color, pad=3, fontweight="bold")
            if j == 0:
                ax.set_ylabel(f"{t // 10} nm", fontsize=13)
    fig.text(0.065 + 0.5 * (0.86 - 0.065) * 4 / 4.07, 0.035, DEFOCUS_LABEL, ha="center", va="center", fontsize=10,
             color=S.INK2)
    return fig, axs, fig.add_subplot(gs[:, 4])


def colorbar(fig, cax, cmap, label):
    cb = fig.colorbar(ScalarMappable(Normalize(-1, 1), cmap), cax=cax, orientation="vertical")
    cb.set_ticks([-1, 0, 1])
    cb.set_ticklabels(["−3", "0", "+3"])
    cb.ax.tick_params(labelsize=10, length=2, pad=1)
    cb.outline.set_visible(False)
    cb.set_label(label, fontsize=10, color=S.INK2, labelpad=4, linespacing=1.1)
    return cb


if __name__ == "__main__":
    rungs = (1, 2, 3, 5)
    short = {1: "Weak phase", 2: "Strong phase", 3: "Single scatt.", 5: "Abs. multislice"}
    fig, axs, cax = grid_figure([(short[r], S.RUNG_COLOR[r]) for r in rungs])
    for i, t in enumerate(THICK):
        ref, vmax = reference(t)
        for j, r in enumerate(rungs):
            img = ref if r == 5 else lowpass(centred(np.load(root / "images" / f"r{r}_t{t}.npy")))
            axs[i][j].imshow(crop(img).T / vmax, cmap="gray", vmin=-1, vmax=1, origin="lower", interpolation="lanczos")
    colorbar(fig, cax, "gray", "contrast, in rms of the\nabsorptive multislice image")
    fig.savefig(S.OUT / "ladder_images.png")
    print("crop", CROP, "A, dx", dx)
