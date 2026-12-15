"""The same region of one lamella imaged by each rung of the ladder, at three thicknesses.

    ~/data/icecore/env/scene/bin/python fig_ladder_images.py [TAG] [CROP_A] [SHIFT]

Reads the noise-free contrast images $ICECORE_DATA/forward/runs/TAG/images/r{rung}_t{A}.npy
written by forward/scripts/run_ladder.py, centers them on the reference target, low-pass
filters them with a Gaussian of 1/e^0.5 radius 0.15 1/Å (about 7 Å) and shows each row on
the gray scale of its absorptive multislice image (±3 standard deviations in the crop). The images are
taken at 3 um underfocus, measured at the lamella mid-plane, and have no shot noise.
SHIFT (default 0.3) moves the crop toward the lower left of the displayed panel by that fraction
of its width (Colin, v04 review: take in more of the round and membrane structures).
The panels are square and sit at the same place as the first four columns of fig_ladder_diff.py, so the error
slide lines up with this one (Colin, v22). A second figure, ladder_contrast.png, gives the rms contrast of each
method over absorptive multislice in the same region, for all six thicknesses.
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
# back to the mid-plane before the transfer function is applied. The slide text quotes 3 µm.
assert OPT.defocus_A == 3e4, OPT.defocus_A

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
    lo = c0 - W // 2
    hi = c0 + W // 2
    assert lo >= 0 and hi <= img.shape[0], "crop runs over the edge of the field"
    return img[lo:hi, lo:hi]


def reference(t):
    """Low-pass absorptive multislice image (rung 5, the grid's reference), centred, and its display
    scale (3 standard deviations in the crop)."""
    ref = lowpass(centred(np.load(root / "images" / f"r5_t{t}.npy")))
    return ref, 3 * crop(ref).std()


# Panel geometry in inches, shared by both figures, so the panels line up from slide to slide.
P, GAP, X0, TOP = 1.46, 0.05, 0.42, 0.27     # panel, gap, row label strip, column name strip
CB_GAP, CB_W, CB_LAB = 0.12, 0.13, 0.55      # colorbar
COLUMN = {1: "Weak phase", 2: "Strong phase", 3: "Single scattering", 4: "Multislice", 5: "Absorptive multislice"}


def grid_figure(rungs):
    """3 thickness rows x len(rungs) columns of square panels plus a colorbar strip, shared by both figures."""
    n, m = len(rungs), len(THICK)
    pw = P
    w = X0 + n * pw + (n - 1) * GAP + CB_GAP + CB_W + CB_LAB
    h = TOP + m * P + (m - 1) * GAP
    fig = plt.figure(figsize=(w, h))

    def box(x, y, bw, bh):      # inches from the top left
        return fig.add_axes([x / w, 1 - (y + bh) / h, bw / w, bh / h])

    axs = [[box(X0 + j * (pw + GAP), TOP + i * (P + GAP), pw, P) for j in range(n)] for i in range(m)]
    for i, t in enumerate(THICK):
        for j, r in enumerate(rungs):
            ax = axs[i][j]
            ax.set_xticks([])
            ax.set_yticks([])
            ax.grid(False)
            for sp in ax.spines.values():
                sp.set_visible(True)
                sp.set_color("#cfcfcf")
                sp.set_linewidth(0.6)
            if i == 0:
                ax.set_title(COLUMN[r], fontsize=12.5, color=S.RUNG_COLOR[r], pad=4, fontweight="bold")
            if j == 0:
                ax.set_ylabel(f"{t // 10} nm", fontsize=15, labelpad=5)
    cax = box(X0 + n * pw + (n - 1) * GAP + CB_GAP, TOP, CB_W, h - TOP)
    cax.grid(False)
    return fig, axs, cax


def colorbar(fig, cax, cmap, label):
    cb = fig.colorbar(ScalarMappable(Normalize(-1, 1), cmap), cax=cax, orientation="vertical")
    cb.set_ticks([-1, 0, 1])
    cb.set_ticklabels(["−3", "0", "+3"])
    cb.ax.tick_params(labelsize=12, length=2, pad=2)
    for lab, va in zip(cb.ax.get_yticklabels(), ("bottom", "center", "top")):
        lab.set_verticalalignment(va)
    cb.outline.set_visible(False)
    cb.set_label(label, fontsize=12, color=S.INK2, labelpad=0, linespacing=1.1)
    return cb


if __name__ == "__main__":
    rungs = (1, 2, 3, 4, 5)
    fig, axs, cax = grid_figure(rungs)
    axs[0][4].set_title("Absorptive", fontsize=12.5, color=S.RUNG_COLOR[5], pad=4, fontweight="bold")
    stats = {"tag": TAG, "crop_A": CROP, "rms_over_ref": {}, "rms_diff_over_ref": {}, "correlation": {}}
    t_all = [int(x) for x in A["thicknesses"]]
    for t in t_all:
        ref, vmax = reference(t)
        for j, r in enumerate(rungs):
            img = ref if r == 5 else lowpass(centred(np.load(root / "images" / f"r{r}_t{t}.npy")))
            if t in THICK:
                axs[THICK.index(t)][j].imshow(crop(img).T / vmax, cmap="gray", vmin=-1, vmax=1, origin="lower",
                                              interpolation="lanczos")
            c, c0 = crop(img), crop(ref)
            key = f"r{r}_{t // 10}nm"
            stats["rms_over_ref"][key] = float(c.std() / c0.std())
            stats["rms_diff_over_ref"][key] = float((c - c0).std() / c0.std())
            stats["correlation"][key] = float(np.corrcoef(c.ravel(), c0.ravel())[0, 1])
            print(key, *(f"{k} {stats[k][key]:.3f}" for k in ("rms_over_ref", "rms_diff_over_ref", "correlation")))
    colorbar(fig, cax, "gray", "contrast / rms of absorptive multislice")
    fig.savefig(S.OUT / "ladder_images.png")
    (S.OUT / "ladder_images.json").write_text(json.dumps(stats, indent=1))
    print("crop", CROP, "A, dx", dx, "figure", fig.get_size_inches())

    # contrast against thickness, one square panel whose top is level with the images
    FW, FH, SIDE, LEFT = 3.95, 4.75, 3.2, 0.68
    fig = plt.figure(figsize=(FW, FH))
    ax = fig.add_axes([LEFT / FW, 1 - (TOP + SIDE) / FH, SIDE / FW, SIDE / FH])
    tn = np.array(t_all) / 10
    for r in (1, 3, 2, 4):
        y = [stats["rms_over_ref"][f"r{r}_{t // 10}nm"] for t in t_all]
        ax.plot(tn, y, "-o", color=S.RUNG_COLOR[r], ms=6 if r in (1, 2) else 4, lw=3.2 if r in (1, 2) else 1.8)
    S.thickness_axis(ax)
    ax.set_xticks([25, 100, 400])
    ax.set_xticklabels(["25", "100", "400"])
    ax.set_ylim(0, 2.2)
    ax.set_yticks([0, 0.5, 1, 1.5, 2])
    ax.set_yticklabels(["0", "0.5×", "1×", "1.5×", "2×"])
    ax.tick_params(labelsize=13)
    ax.set_xlabel("Lamella thickness (nm)", fontsize=14)
    for r, x, y in ((1, 22, 1.62), (3, 22, 1.45), (2, 22, 0.76), (4, 22, 0.59)):
        ax.text(x, y, COLUMN[r], color=S.RUNG_COLOR[r], fontsize=13, fontweight="bold", va="center")
    fig.savefig(S.OUT / "ladder_contrast.png")
