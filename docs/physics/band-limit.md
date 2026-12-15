---
title: Pixel size and band limit
description: The pixel size and the fraction of Nyquist that is kept set the largest scattering angle of a simulation.
---

```{figure} ../assets/figures/band-limit.png
:label: fig-band-limit
:alt: Band limits for three conventions, drawn to scale with the objective aperture, and the cross-section lost

Band limits of three conventions at 0.25 Å pixels and 300 kV, drawn to scale with the 10 mrad aperture, and the part of the elastic cross-section that lies past the band limit.
```

A simulation on a grid can only hold waves up to the largest angle

$$
\theta_\mathrm{max} = \frac{k\lambda}{2\,\Delta x},
$$

where $\Delta x$ is the pixel size, $\lambda$ is the wavelength, and $k$ is the fraction of the Nyquist frequency that is kept. At 0.25 Å pixels, $\theta_\mathrm{max}$ is 39, 26, and 20 mrad for $k$ = 1, 2/3, and 1/2.

The transmission step multiplies the wave by $\exp(i\sigma V)$, where $\sigma V$ is the phase of the slice. Products past the edge of the grid wrap around and appear at wrong angles. With $k$ = 2/3 the wrapped products land outside the kept band [@orszag1971], and most multislice codes use that value [@kirkland2010; @madsen2021]. PRISM keeps a square band of $k$ = 1/2 [@ophus2017], and Parakeet applies no limit by default [@parkhurst2021].

## Keeping more of the grid

For weakly scattering atoms the wrapped part is small, so $k$ = 2/3 is conservative. We tested $k$ = 0.95 with 0.35 Å pixels against $k$ = 2/3 with 0.244 Å pixels. Both give $\theta_\mathrm{max}$ = 27 mrad.

| Grid | Pixels | $k$ | GPU time, 25 to 200 nm | Largest error, % of the shot noise of one tilt |
|---|---|---|---|---|
| reference | 4096² of 0.244 Å | 2/3 | 30.5 s | 0.003%, rerun of the same grid |
| middle | 3456² of 0.29 Å | 0.79 | 23.6 s | 0.004% |
| coarse | 2880² of 0.35 Å | 0.95 | 15.5 s | 0.008% |

The coarser grid gives the same images in half the GPU time. We found no published study that relaxes $k$ toward 1.

To reach the edge of a 10 mrad aperture with $k$ = 2/3, pixels must be 0.66 Å or smaller.
