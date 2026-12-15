---
title: Slice thickness and pixel size
description: How thick a multislice slice can be, and how large a pixel, before the error reaches the pass line.
---

```{figure} ../assets/figures/convergence.png
:label: fig-convergence
:alt: Largest error against slice thickness and against pixel size

Largest error over all lamella thicknesses, over the shot noise of one tilt, against slice thickness (left) and pixel size (right). The gray bands mark the benchmark setting. The numbers along the top are seconds for one 200 nm image of water on one L40S GPU.
```

The test object is a 64 Å wide column of water with one ubiquitin at the mid-plane, 32 to 800 nm thick, compared with 0.625 Å slices and 0.05 Å pixels.

| Detail | Thickest slice under 10% of the shot noise of one tilt | Speed against 2.5 Å slices |
|---|---|---|
| 20 Å shapes | ≥ 160 Å | 3.4× |
| 7 Å helices, sheets | ≥ 160 Å | 3.4× |
| 3 Å side chains | 80 Å | 3.1× |

80 Å slices pass in every band. One 200 nm image of water then takes 4.5 s in place of 14 s on one L40S GPU. Slices thicker than 40 Å save little more time, because building the potential costs the same however the atoms are grouped. For the full cell we estimate about 8 s in place of 34 s.

The error reaches 10% of the shot noise of one tilt near 0.8 Å pixels. [](coarse-pixels.md) shows how to go further.

```{admonition} Not tested
:class: note
We expect the limits for 20 Å shapes and 7 Å helices to hold in the full cell, which is mostly water. RNA and membranes contain phosphorus and scatter more, so the slice limit for 3 Å side chains may be lower there. The pixel test used isolated atoms, before the bonding correction.
```
