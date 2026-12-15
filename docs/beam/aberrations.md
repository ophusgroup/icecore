---
title: Aberrations
description: Defocus error, spherical aberration, astigmatism, and beam tilt.
---

```{figure} ../assets/figures/aberrations.png
:label: fig-aberrations
:alt: Error spectra of spherical aberration, astigmatism and beam tilt, and the defocus error that reaches the pass line

Error of leaving out each aberration, over the shot noise of one tilt, for a 200 nm lamella.
```

The lens adds a phase to each spatial frequency $q$ with direction $\varphi$:

$$
\chi(q) = \pi\lambda q^2\left(\tfrac{1}{2}C_s\lambda^2 q^2 - \Delta f\right)
$$

Here $\lambda$ is the wavelength, $C_s$ = 2.7 mm is the spherical aberration, and $\Delta f$ is the defocus. Astigmatism $A$ replaces $\Delta f$ by $\Delta f + \tfrac{1}{2}A\cos 2\varphi$. Beam tilt $\tau$ adds $2\pi C_s\lambda^2\tau q^3\cos\varphi$.

Error of leaving each one out, in % of the shot noise of one tilt:

| Aberration | 20 Å shapes | 7 Å helices, sheets | 3 Å side chains |
|---|---|---|---|
| Spherical aberration, 2.7 mm | 5.6% | 8.0% | 130% |
| Astigmatism, 50 nm (estimate) | 0.74% | 6.2% | 73% |
| Beam tilt, 0.2 mrad (estimate) | 0.07% | 0.42% | 8.9% |

Spherical aberration and astigmatism matter for 3 Å side chains only. The spherical aberration is that of @glaeser2021. The astigmatism and beam tilt are estimates. Tilt series show astigmatism of 20 to 220 nm [@mastronarde2024], and beam tilts of up to 0.25 mrad are reported [@zivanov2018].

## Defocus error

A defocus error reaches 10% of the shot noise of one tilt at 95 nm for 20 Å shapes, 27 nm for 7 Å helices, and 6 nm for 3 Å side chains. It differs from tilt to tilt, so over a tilt series it acts like an envelope.

All aberrations together are one multiplication in Fourier space, 4 ms at 4096² pixels on one L40S GPU.

```{include} ../parts/isolated-atoms.md
```
