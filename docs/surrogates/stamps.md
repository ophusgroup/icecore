---
title: Precomputed protein stamps
description: One projected potential per orientation places a protein twice as fast as its atoms, and works for small averages.
---

```{figure} ../assets/figures/protein-stamps.png
:label: fig-stamps
:alt: Error of one to many stamps for a proteasome and a ribosome

Error of a molecule placed as a few stamps, against all atoms in 2.5 Å slices, over the shot noise of one tilt, for 3 Å side chains. 200 random beam directions: the line is the median and the band is the range.
```

A stamp is the projected potential of a slab of one molecule, from all its atoms, for one beam direction. It is placed at its potential-weighted depth, with free propagation between stamps. One stamp treats the molecule as a single phase grating.

Number of stamps needed for 3 Å side chains, in the worst of 200 directions:

| Use | 20S proteasome | 80S ribosome |
|---|---|---|
| one tomogram | 1 | 1 |
| average of 100 | 1 | 2 |
| average of 10,000 | 12 | 24 |

Placing one stamp is 2× faster than spreading the atoms it replaces (CPU timing). One or two stamps therefore pay off, for one tomogram and for averages of 100. For averages of 10,000, use atoms.

## Cost of making them

A map at 3 Å needs about 11,000 directions for the 20S proteasome and 32,000 for the ribosome. At 0.1 s per direction this is about 25 min and 2 h on one L40S GPU (estimate).

```{admonition} Limits of this test
:class: note
The orientation sweep used isolated atoms. The [bonding correction](../sample/mean-inner-potential.md) lowers these errors by 7 to 8% for 3 Å side chains, which leaves the counts unchanged (estimate).
```
