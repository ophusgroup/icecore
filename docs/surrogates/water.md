---
title: Bulk water as a random field
description: A Gaussian random field with the spectrum of atomic water replaces the atoms, with an error under 3% of the shot noise of one tilt.
---

```{figure} ../assets/figures/water-surrogate.png
:label: fig-surrogate
:alt: Error of continuum water, surrogate water and a second draw of atomic water
:width: 80%

Error against atomic water, in % of the shot noise of one tilt, for 200 nm of pure water: continuum water, surrogate water, and a second draw of atomic water. 51 × 51 nm field, two random draws each.
```

Away from proteins, only the statistics of the water matter. Surrogate water has no atoms. Each slice is a Gaussian random field that has the power spectrum of atomic water, plus its mean potential. Neighboring slices are correlated by −0.17, as in the atomic water. Nothing is learned: both numbers are measured once on atomic water. A Gaussian random field model of ice is also part of Parakeet [@parkhurst2024].

| | Atomic water | Surrogate water |
|---|---|---|
| Error, 25 to 800 nm | reference | at most 2.7% of the shot noise of one tilt |
| Making the water, 200 nm, 32 CPU threads | about 2 min | none |
| One 200 nm image, one L40S GPU | 34 s | about 29 s (estimate) |

Two draws of atomic water differ from each other by up to 0.8%. The correlation between slices matters: without it, the error for 7 Å helices reaches 11%.

Continuum water on the same test is off by 53% for 3 Å side chains at 200 nm. On the benchmark cell it is 38%, because only 76% of that lamella is water.

A new draw costs almost nothing, so every tilt can have new water. That is what the [water motion](../motion/tilt-series.md) needs.

```{admonition} Not tested
:class: warning
- The border. A real model needs a shell of atomic water around each protein, with surrogate water outside it.
- Beam motion and charging.
- The same water at every tilt. Each slice is drawn on its own, so the water differs between tilts.
```
