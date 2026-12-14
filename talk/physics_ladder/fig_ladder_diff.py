"""Difference of each rung's image from the absorptive multislice image, for the flip ladder slide.

    ~/data/icecore/env/scene/bin/python fig_ladder_diff.py [TAG] [CROP_A]

Same region, low-pass filter, crop and grid as fig_ladder_images.py. Each panel is the rung's contrast
image minus the absorptive multislice contrast image (rung 5, the grid's reference), on RdBu_r with
zero error exactly white. Each row uses the scale of its reference image (±3 standard deviations), so
a saturated pixel means an error as large as the image contrast itself. The last column: the image
through a 20 eV slit minus the absorptive model, which removes every loss above 7.5 eV, a 15 eV slit
(inelastic_leak.py, an estimate).
"""
import os
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

import slide_style as S
from fig_ladder_images import TAG, THICK, centred, colorbar, crop, grid_figure, lowpass, reference, root

LEAK = np.load(Path(os.environ.get("ICECORE_DATA", Path.home() / "data/icecore"))
               / "talk/physics_ladder" / f"leak_{TAG}.npz")

# RdBu_r with exactly white at zero (matplotlib's own midpoint is light gray, #f7f7f7)
_rb = plt.get_cmap("RdBu_r")
CMAP = LinearSegmentedColormap.from_list(
    "RdBu_r_white", [(x, _rb(x)) for x in np.linspace(0, 0.4, 9)] + [(0.5, (1, 1, 1, 1))]
    + [(x, _rb(x)) for x in np.linspace(0.6, 1, 9)])

rungs = (1, 2, 3, 5)
short = {1: "Weak phase", 2: "Strong phase", 3: "Single scatt.", 5: "20 eV slit (est.)"}
fig, axs, cax = grid_figure([(short[r], S.RUNG_COLOR[r]) for r in rungs])
for i, t in enumerate(THICK):
    ref, vmax = reference(t)
    for j, r in enumerate(rungs):
        if r == 5:
            d = lowpass(centred(LEAK[f"c_slit_{t}"] - LEAK[f"c_zl_{t}"]))
        else:
            d = lowpass(centred(np.load(root / "images" / f"r{r}_t{t}.npy"))) - ref
        axs[i][j].imshow(crop(d).T / vmax, cmap=CMAP, vmin=-1, vmax=1, origin="lower", interpolation="lanczos")
        print(t, r, f"rms diff / rms image {crop(d).std() / crop(ref).std():.3f}")
colorbar(fig, cax, CMAP, "minus absorptive multislice,\nin rms of its image")
fig.savefig(S.OUT / "ladder_diff.png")
