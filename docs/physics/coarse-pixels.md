---
title: Coarse pixels with an add-back
description: 1 Å pixels cannot hold every electron that passes the aperture. Adding the missing ones back as a blurred background makes them usable.
---

```{figure} ../assets/figures/coarse-pixels.png
:label: fig-coarse
:alt: Largest error of three pixel sizes in each band, and mean intensity with and without the add-back

Left: largest error from 25 to 800 nm for three pixel sizes, with the add-back, against multislice at 0.244 Å. Right: mean intensity at 800 nm for 0.98 Å pixels, against the same reference. Points are missing where the band lies past the band limit of the grid.
```

At 0.25 Å pixels the largest angle a simulation can hold is $\theta_\mathrm{max}$ = 26 mrad. Electrons scattered past it are removed by an absorptive term, 1.2% at 50 nm, 5.2% at 200 nm, and 22% at 800 nm. The 10 mrad objective aperture blocks them anyway.

At 1 Å pixels, $\theta_\mathrm{max}$ falls to 6.7 mrad, inside the aperture. Three groups of electrons then need different treatment:

1. Inside $\theta_\mathrm{max}$, they stay in the multislice wave.
2. Between $\theta_\mathrm{max}$ and 10 mrad, they leave the wave but would have reached the detector. We add them back to the image as a background, blurred by the defocus at the depth where they left.
3. Outside 10 mrad, they are absorbed and blocked.

Electrons that are added back do not scatter again in this model.

## Result

| Pixel | GPU time, 25 to 800 nm | Largest error with the add-back, % of the shot noise of one tilt |
|---|---|---|
| 0.244 Å | 123 s | reference |
| 0.49 Å | 37 s | 1.2% |
| 0.98 Å | 22 s | 7.6% for 20 Å shapes, 7.5% for 7 Å helices, at 400 nm |
| 1.95 Å | 20 s | 11.4% for 20 Å shapes at 400 nm, so it passes to about 330 nm |

With the add-back, 1 Å pixels pass for 20 Å shapes and 7 Å helices up to 800 nm, with 5.6× less GPU time. They cannot show 3 Å side chains, which lie past their band limit. Pixels of 2 Å save almost nothing more, because building the potential then takes most of the time.

The mean intensity at 800 nm with 0.98 Å pixels is 95% too high with no absorptive term, 29% too low with the term alone, and 8.2% too low with the add-back.
