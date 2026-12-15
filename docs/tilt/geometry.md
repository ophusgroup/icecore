---
title: Minimum volume of a tilt series
description: A tilted lamella needs a much deeper simulation box. This sets the cost of a series.
---

```{figure} ../assets/figures/tilt-geometry.png
:label: fig-tilt
:alt: A 200 nm lamella at 60 degrees in its simulation box, drawn to scale
:width: 75%

A 200 nm lamella at 60° in the box needed for an 800 nm field, drawn to scale.
```

At 60°, a 200 nm lamella is 400 nm thick along the beam. The lamella must also be wider than the field, by 0.60 µm on each side, so that no edge enters the image. Rotating the atoms then needs a box 1.88 µm deep.

For a field of width $W$, lamella thickness $t$, and tilt $\theta$:

$$
X = \frac{W + 2R}{\cos\theta} + t\tan\theta, \qquad
Y = W + 2R, \qquad
D = (W + 2R)\tan\theta + \frac{t}{\cos\theta}
$$

$X$ is the width of the lamella across the tilt axis, $Y$ its length along the axis, and $D$ the depth of the box. $R = \lambda\,\Delta f\,q$ is the margin for the contrast transfer function, with wavelength $\lambda$, defocus $\Delta f$, and spatial frequency $q$. At 3 µm underfocus $R$ is 3, 8, and 20 nm for details of 20, 7, and 3 Å, and 26 nm at the far edge of a tilted field, where the underfocus is 3.9 µm.

## Cost of 41 tilts

The slab shape of the sample often limits a tilt series to ±60° [@hagen2017]. These values are for ±60° in 3° steps, an 800 nm field, and absorptive multislice on one L40S GPU, with the atoms already made:

| Lamella | 200 nm | 400 nm |
|---|---|---|
| Atoms | 34 billion | 81 billion |
| 1 Å pixels, for 20 Å shapes and 7 Å helices | 13.9 h | 24 h |
| 0.25 Å pixels, for 3 Å side chains too | 101 h | 137 h |

The series takes 4.2× the slices of 41 untilted lamellae. The longer path alone would give 1.28×.

With 1 Å pixels an image needs 26 GB and fits on one L40S, which has 46 GB. With 0.25 Å pixels it needs 416 GB, so the field must be split into tiles or over about 10 GPUs. The 1 Å pixels here use the [add-back](../physics/coarse-pixels.md).

Making the water of the 200 nm lamella takes about 7 h on 32 CPU threads, once per series.

```{admonition} Estimates
:class: note
No full tilt series was run. These times are scaled from one benchmark image, 100 nm wide and 200 nm thick, and the real time could be up to 2× shorter or longer.
```
