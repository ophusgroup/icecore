---
title: Effects by priority
description: Which beam and detector effects a forward model needs, ranked by their error for each level of detail.
---

```{figure} ../assets/figures/beam-priorities.png
:label: fig-priorities
:alt: Ranked error of beam and detector effects in three resolution bands

Error of leaving out each effect, over the shot noise of one tilt, one effect at a time. Dots: 200 nm lamella. Bars: 100 to 400 nm. The tiers are ordered by the coarsest detail for which the error is over 10%.
```

| Needed for | Effects |
|---|---|
| 20 Å shapes and everything finer | contrast transfer function (CTF), magnification, sample tilt |
| 7 Å helices and finer | focus change through the lamella |
| 3 Å side chains | spherical aberration, astigmatism |

Beam tilt reaches 8.9% of the shot noise of one tilt for 3 Å side chains, just under the line.

Most effects are cheap. Each is one multiplication in Fourier space, 4 ms or less at 4096² pixels on one L40S GPU, where one multislice slice takes 43 ms. The exception is sample tilt: rotating the atoms over a ±60° series takes 4.2× the slices of untilted lamellae. See [](../tilt/geometry.md).

## Shifts count as errors

The score compares images pixel by pixel, so it counts rigid shifts. A 0.5% difference in magnification between two directions moves features by up to 18 Å at the corners of a 1 µm field. Aligning each 30 nm particle removes the shift and leaves 0.70%, 2.2%, and 11% of the shot noise of one tilt for 20 Å shapes, 7 Å helices, and 3 Å side chains. Such distortions can be measured and corrected [@grant2015mag; @zivanov2020].

## Details

- [](aperture.md)
- [](aberrations.md)
- [](incoherence.md)
- [](energy-filter.md)
- [](detector.md)

The sizes of the effects come from the sources on those pages. Some are estimates: a 1 µm field, 1 Å pixels, 50 nm of astigmatism, 0.2 mrad of beam tilt, 0.5% of magnification, 9% of coincidence loss, and an MTF derived from the DQE.

```{include} ../parts/isolated-atoms.md
```
