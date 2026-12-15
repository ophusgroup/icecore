---
title: Proteins
description: Beads, density maps, united atoms and all atoms, compared by error and by the time to build one proteasome.
---

```{figure} ../assets/figures/protein-representation.png
:label: fig-proteins
:alt: Error of protein representations against all atoms in three bands

Error of each protein model against all atoms with explicit hydrogen, over the shot noise of one tilt, with everything else the same. Left: a 100 nm lamella with every protein swapped. Dashed points are estimates from the blur of the map. Right: one 20S proteasome alone.
```

| Model of one 20S proteasome | Size | Build time, one L40S (estimate) |
|---|---|---|
| Coarse-grained, 1 bead per residue | 6,307 beads | 51 ms |
| Density map at 20 Å | 4,300 voxels | 0.05 ms |
| Density map at 7 Å | 100,000 voxels | 0.1 ms |
| Density map at 3 Å | 1,270,000 voxels | 0.2 ms |
| United atom | 48,407 heavy atoms | 13 ms |
| All atoms with hydrogen | 96,773 atoms | 13 ms |

A density map at $d$ is the atomic potential blurred to resolution $d$. The beads take longest because every bead type needs its own Fourier transform.

## In a crowded cell

Coarse-grained proteins stay under 10% of the shot noise of one tilt only for 20 Å shapes. In a 100 nm lamella the error is 6.0% for 20 Å shapes, 17% for 7 Å helices, and 10.4% for 3 Å side chains, which is at the edge of the pass line. All proteins along the beam contribute to it.

## One particle in an average

The error of one proteasome repeats in every copy, so it must stay under 10% / $N$. For 3 Å side chains, behind 100 nm of ice:

| Model | Error, % of the shot noise of one tilt | Passes for averages of up to |
|---|---|---|
| United atom | 0.018% | about 550 |
| Density map at 3 Å | 0.15% | about 70 |
| 1 bead per residue | 0.55% | about 18 |

For larger averages use all atoms with hydrogen. They cost the same to build as united atoms.

The bonding correction for protein is assumed to equal that of water, 0.92 ± 0.04 at low spatial frequency. This puts about ±9% on the protein contrast.

[Precomputed stamps](../surrogates/stamps.md) are another way to avoid placing every atom.
