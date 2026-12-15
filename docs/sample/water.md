---
title: Water
description: Continuum water misses the solvent noise. Atomic water, or anything with the same statistics, is needed.
---

```{figure} ../assets/figures/water-models.jpg
:label: fig-water-models
:alt: Projected potential of one enolase in continuum, united-atom and explicit water

Projected potential of one enolase in water at 3 Å resolution, with three models of the water.
```

| Model | What it is | Cost |
|---|---|---|
| Continuum | a uniform potential wherever there is no solute | needs only a mask |
| United atom | one scatterer per H₂O | 2.7× fewer atoms than explicit |
| Explicit | every O and H, 183,000 atoms per 2.5 Å slice | about 2 min per 200 nm to make, on 32 CPU threads |

## Two errors of continuum water

```{figure} ../assets/figures/water-average.jpg
:label: fig-water-average
:alt: Sketch of the water speckle, which averages out, and the contrast error, which stays

A sketch of the two errors of continuum water, in projected potential, for one enolase. Top: the water speckle it leaves out is different around each particle and is gone in an average of 100. Bottom: the protein contrast error, drawn at its 800 nm size, is the same around each particle and stays. All tiles share one gray scale.
```

```{figure} ../assets/figures/water-errors.png
:label: fig-water-errors
:alt: Errors of continuum water against thickness, split into the part that averages out and the part that stays

Error of continuum water against atomic water, in % of the shot noise of one tilt. Left: the missing solvent noise. Right: the error in protein contrast.
```

**Solvent noise** is missing. It reaches 19% of the shot noise of one tilt for 20 Å shapes, 21% for 7 Å helices, and 38% for 3 Å side chains. It differs in every particle, so an average removes it like shot noise.

**Protein contrast** is too high, by 4% at 100 nm and by 47% at 800 nm. This is the same in every particle. For one tomogram it stays under the pass line at every thickness. For 7 Å helices in a 100 nm lamella it passes 10% / $N$ for averages of up to about 310 particles, and at 800 nm for up to 8.

United-atom water stays within 1.3% of the shot noise of one tilt of explicit water, at 25 and 100 nm.

A [random field with the right spectrum](../surrogates/water.md) can replace the atoms.

## Vibration

The atoms in the benchmark do not move. At 100 K, oxygen vibrates by 0.12 Å rms and hydrogen by 0.16 Å [@herrero2011]. Leaving this out costs 0.15% of the shot noise of one tilt for 3 Å side chains at 200 nm, which passes 10% / $N$ for up to about 70 particles. Frozen phonon averages beat static atoms only after 24 to 30 configurations, at 25 to 31× the GPU time. A Debye-Waller factor should do the same at no cost, and is not tested.

Water also diffuses under the beam. See [](../motion/motion.md).
