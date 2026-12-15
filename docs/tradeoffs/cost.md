---
title: Compute cost and shortcuts
description: What each part of the forward model costs, and which shortcuts are worth taking.
---

```{include} tables/shortcuts.md
```

Each shortcut was tested alone, for a 200 nm lamella, or 100 nm where marked *. They were not tested together. Errors are in % of the shot noise of one tilt, and bold is over 10%. ≈ marks an estimate. $k$ is the fraction of the Nyquist frequency that is kept. An average is marked Yes if the shortcut passes for 1,000 particles or more.

For one tomogram, we can use 0.35 Å pixels, 80 Å slices, or surrogate water. For an average of 1,000 particles, the 0.35 Å pixels still pass, the 80 Å slices fail, and surrogate water is not tested.

## Where the time goes

One 200 nm image of the benchmark cell, 4096² pixels, 2.5 Å slices, absorptive multislice, one L40S GPU:

| Step | Time |
|---|---|
| Building the potential from atoms | 23 s |
| Sorting atoms into slices | 3 s |
| Transmission and propagation | 8 s |
| **Total, atoms already made** | **34 s** |
| Making the water, 32 CPU threads, once per sample | about 2 min |

A full run, 25 to 800 nm with all five imaging models and the water already made, takes 350 s with atomic proteins and water, 324 s with continuum water, and 630 s with coarse-grained proteins. The beads are slow because each of their types needs its own Fourier transform.

## What adds cost

| Addition | Cost | Status |
|---|---|---|
| Multislice in place of a projection | ≈ 22× | estimate |
| 10 frames per tilt in place of a static tilt | ≈ 6× | timed per step |
| New atomic water at every tilt | ≈ 3× | estimate |
| New surrogate water at every tilt | ≈ 1× | estimate |
| Explicit hydrogen in place of united atoms | ≈ +17% | estimate |
| Absorptive term | ≈ +10% | estimate |
| Screened charges | ≈ +4% | estimate |
| Bonding correction | none | in every run |

## A whole tilt series

41 tilts of an 800 nm field on a 200 nm lamella take 13.9 h on one L40S GPU with 1 Å pixels, and 101 h with 0.25 Å pixels. These are scaled from one image. See [](../tilt/geometry.md).
