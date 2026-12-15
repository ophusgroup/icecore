---
title: Atomic potentials
description: How atoms become a projected potential on a grid.
---

The sample enters the simulation as the electrostatic potential of its atoms. We sum one tabulated potential per atom, then correct the sum for [bonding](mean-inner-potential.md).

## Scattering factors

Each element carries the electron scattering factor of an isolated neutral atom, $f(q)$ at spatial frequency $q$, in the parameterization of @kirkland2010. The benchmark goes slice by slice:

1. Atoms are assigned to the slice that holds their center, and spread onto the grid with a cubic B-spline.
2. One Fourier transform per element turns the atom positions into a spectrum.
3. Each spectrum is multiplied by the scattering factor of its element, and divided by the transfer function of the B-spline.
4. The sum over elements is transformed back, which gives the projected potential $V_n$ of slice $n$.

The cost per slice is one Fourier transform per element, plus a small cost per atom. For the benchmark cell this is the largest part of the simulation: 23 of the 34 s of one 200 nm image on one L40S GPU.

The potential of one oxygen atom on the grid agrees with the tabulated factor to 0.02% below half the band limit. Our tables match those of abTEM [@madsen2021]. See [](../golden-tests.md).

## Four ways to fill a slice

The atoms of one slice can be turned into a potential in four ways. The first three are 2D methods, which put each whole atom into one slice:

- **2D lookup table.** The projected potential of each element is computed once, as small patches of ±3 Å at 5 × 5 sub-pixel shifts. Each atom adds the patch with the nearest shift. There is no Fourier transform of the whole field.
- **2D FFT.** The steps above, with one Fourier transform per element. Each atom sits at its exact position. The benchmark uses this one.
- **2D integration.** The potential of each atom is integrated along the whole beam, and the result is calculated on every pixel within 3.2 to 5.1 Å of the exact atom position. There is no Fourier transform.
- **3D integration.** The potential of each atom is integrated along the beam over every slice it reaches, so an atom is split between slices.

abTEM integrates in 2D or in 3D [@madsen2021]. Its default, `projection="infinite"`, integrates each atom over the whole beam and does the sum with Fourier transforms, as in @vandenbroek2015. `projection="finite"` is the 3D integration. abTEM has no lookup table of patches. Our own code, tempest, uses the 2D FFT with a lookup table.

```{figure} ../assets/figures/potential-slices.png
:label: fig-potential-slices
:alt: Potential of one atom along the beam, placed in one slice by the 2D methods and split over three slices by 3D integration
:width: 75%

A sketch of one atom near the face of a slice. The curve is its potential along the beam. The 2D methods put all of it in the slice that holds the atom. 3D integration splits it at the slice faces.
```

```{figure} ../assets/figures/potential-methods.png
:label: fig-potential-methods
:alt: Error of the 2D lookup table, the 2D FFT and 2D integration against 3D integration, and GPU time per slice of all four methods

Left: error against 3D integration, for a 200 nm lamella. Right: GPU time to build one 2.5 Å slice of the benchmark cell, with 247,000 atoms. The times are estimates.
```

| Method | Pixel | 20 Å shapes | 7 Å helices, sheets | 3 Å side chains | GPU time per slice, one L40S (estimate) |
|---|---|---|---|---|---|
| 2D lookup table | 0.25 Å | 0.02% | 0.03% | 0.05% | 6 to 12 ms |
| | 1 Å | 0.6% | 1.0% | past the band limit | 4 to 5 ms |
| 2D FFT | 0.25 Å | 0.0003% | 0.0003% | 0.0005% | 15 to 19 ms |
| | 1 Å | 0.00004% | 0.00009% | past the band limit | 4 to 5 ms |
| 2D integration | 0.25 Å | 0.001% | 0.001% | 0.002% | 62 to 110 ms |
| | 1 Å | 0.5% | 0.7% | past the band limit | 32 to 38 ms |
| 3D integration | 0.25 Å | reference | reference | reference | 260 to 490 ms |
| | 1 Å | reference | reference | past the band limit | 140 to 220 ms |

Errors are in % of the shot noise of one tilt, for a 250 Å region around one proteasome in a 200 nm lamella.

2D is enough. All 2D methods stay within about 1% of the shot noise of one tilt. The lookup table and the FFT take at least 15× less time than 3D integration in the same run (estimate). 2D integration is about 4× faster than 3D integration at 0.25 Å pixels, and about 4× slower than the FFT. The parts of an atom in neighboring slices add up to the same projection, and the wave hardly changes over the few Å that one atom spans.

The error of the lookup table comes from rounding to 0.2 pixel. The table is about 2× faster than the FFT at 0.25 Å pixels, and no faster at 1 Å. The absorptive terms use the same Fourier transforms, so in a full run it saves little unless they are tabulated too.

```{admonition} Estimated times
:class: note
These times were not measured on an L40S. They are scaled from the ratios between the methods on another GPU. The range covers several runs and how well adding patches scales.
```

## What the pixel size leaves out

```{figure} ../assets/figures/band-limit.png
:label: fig-band-limit-sample
:alt: Elastic cross-section past the band limit against pixel size for H, C, N and O
:width: 75%

Part of the elastic cross-section of each element that lies past the band limit, against pixel size. The upper axis gives the band limit $\theta_\mathrm{max}$ when the fraction $k$ = 2/3 of the Nyquist frequency is kept. In the shaded range the band limit is inside the 10 mrad aperture.
```

Atoms scatter to high angles, and a grid holds angles only up to its band limit. For oxygen, 5%, 16%, and 44% of the elastic cross-section lies past the band limit at pixels of 0.125, 0.25, and 0.5 Å, when 2/3 of the Nyquist frequency is kept. These are first-Born values for isolated atoms.

Those electrons do not reach the image, since the objective aperture stops them, but the beam must still lose them. We give each atom an absorptive potential whose integral is the missing cross-section. [](../physics/band-limit.md) and [](../physics/coarse-pixels.md) treat the choice of pixel size.
