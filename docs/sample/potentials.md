---
title: Atomic potentials
description: How atoms become a projected potential on a grid.
---

The sample enters the simulation as the electrostatic potential of its atoms. We sum one tabulated potential per atom, then correct the sum for [bonding](mean-inner-potential.md).

## Scattering factors

Each element carries the electron scattering factor of an isolated neutral atom, $f(q)$ at spatial frequency $q$, in the parameterization of @kirkland2010. The calculation goes slice by slice:

1. Atoms are assigned to the slice that holds their center, and spread onto the grid with a cubic B-spline.
2. One Fourier transform per element turns the atom positions into a spectrum.
3. Each spectrum is multiplied by the scattering factor of its element, and divided by the transfer function of the B-spline.
4. The sum over elements is transformed back, which gives the projected potential $V_n$ of slice $n$.

The cost per slice is one Fourier transform per element, plus a small cost per atom. For the benchmark cell this is the largest part of the simulation: 23 of the 34 s of one 200 nm image on one L40S GPU.

The potential of one oxygen atom on the grid agrees with the tabulated factor to 2 × 10⁻⁴ below half the band limit. Our tables match those of abTEM [@madsen2021]. See [](../golden-tests.md).

## What the pixel size leaves out

```{figure} ../assets/figures/band-limit.png
:label: fig-band-limit-sample
:alt: Band limits for three conventions and the elastic cross-section past the band limit

Band limits at 0.25 Å pixels, drawn to scale with the 10 mrad aperture, and the part of the elastic cross-section of each element that lies past the band limit.
```

Atoms scatter to high angles, and a grid holds angles only up to its band limit. For oxygen, 5%, 16%, and 44% of the elastic cross-section lies past the band limit at pixels of 0.125, 0.25, and 0.5 Å, when 2/3 of the Nyquist frequency is kept. These are first-Born values for isolated atoms.

Those electrons do not reach the image, since the objective aperture stops them, but the beam must still lose them. We give each atom an absorptive potential whose integral is the missing cross-section. [](../physics/band-limit.md) and [](../physics/coarse-pixels.md) treat the choice of pixel size.

```{admonition} In preparation
:class: note
A comparison of ways to project atoms into thin slices, with errors and times, is being redone and will be added here.
```
