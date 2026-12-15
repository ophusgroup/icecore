"""Difference of each method's image from the absorptive multislice image, for the error slide.

    ~/data/icecore/env/scene/bin/python fig_ladder_diff.py [TAG] [CROP_A] [SHIFT]

Same region, low-pass filter, crop, column names and panel positions as fig_ladder_images.py, so the images
turn into these differences when the slide flips. Each panel is the method's contrast image minus the
absorptive multislice contrast image (rung 5, the grid's reference), on RdBu_r with zero error exactly
white. Each row uses the scale of its reference image (±3 standard deviations), so a saturated pixel means
an error as large as the image contrast itself. The 20 eV slit estimate (inelastic_leak.py) is in the
error chart only.
"""
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

import slide_style as S
from fig_ladder_images import THICK, centred, colorbar, crop, grid_figure, lowpass, reference, root

# RdBu_r with exactly white at zero (matplotlib's own midpoint is light gray, #f7f7f7)
_rb = plt.get_cmap("RdBu_r")
CMAP = LinearSegmentedColormap.from_list(
    "RdBu_r_white", [(x, _rb(x)) for x in np.linspace(0, 0.4, 9)] + [(0.5, (1, 1, 1, 1))]
    + [(x, _rb(x)) for x in np.linspace(0.6, 1, 9)])

rungs = (1, 2, 3, 4)
fig, axs, cax = grid_figure(rungs)
for i, t in enumerate(THICK):
    ref, vmax = reference(t)
    for j, r in enumerate(rungs):
        d = lowpass(centred(np.load(root / "images" / f"r{r}_t{t}.npy"))) - ref
        axs[i][j].imshow(crop(d).T / vmax, cmap=CMAP, vmin=-1, vmax=1, origin="lower", interpolation="lanczos")
        print(t, r, f"rms diff / rms image {crop(d).std() / crop(ref).std():.3f}")
colorbar(fig, cax, CMAP, "difference / rms of absorptive multislice")
fig.savefig(S.OUT / "ladder_diff.png")
