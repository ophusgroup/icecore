---
title: What passes at each thickness
description: For each sample model and imaging model, the thickest lamella that stays under the pass line, at 10, 30 and 100 percent of the shot noise of one tilt.
---

Each cell gives the lamella thickness up to which the error stays under the pass line, against absorptive multislice of atomic proteins in atomic water. The whole 100 × 100 nm field is scored.

Colors: dark green passes at every thickness tested, light green passes at 200 nm, yellow passes only thinner lamellae, and gray fails even at 25 nm. The thinnest lamella tested is 25 nm and the thickest is 800 nm.

Times are for one L40S GPU. The last row is one 200 nm image with the atoms already made, where ≈ marks an estimate; the real time could be up to 2× shorter or longer.

## Pass line at 10%

```{include} tables/grid-10.md
```

Above 155 nm, only multislice with atomic proteins and atomic water passes.

## Pass line at 30%

```{include} tables/grid-30.md
```

With this looser limit, single scattering with atomic water also passes at 200 nm in every band.

## Pass line at 100%

```{include} tables/grid-100.md
```

Only the projections fail, and only for 3 Å side chains.

```{admonition} Reading the 100% table
:class: note
Relative to the shot noise, errors peak near 200 to 400 nm and then fall, since the shot noise grows faster. The weak and strong phase models are over the line for 3 Å side chains near 200 to 400 nm, and fall back under it at 800 nm. The tables give the first crossing.
```

## What the sample models look like

```{figure} ../assets/figures/sample-rows.jpg
:label: fig-rows
:alt: Images of the three sample models at 50 and 400 nm, and their differences

Images of the three sample models at 50 and 400 nm around the 20S proteasome, then their differences. The differences share the gray scale of the images. Low-pass filtered for display.
```

These tables hold static samples only. Beam-induced motion was not run on the benchmark. Ten frames per tilt cost about 6× a static tilt. See [](../motion/motion.md).
