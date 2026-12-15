---
title: Error of each method
description: Images of the five imaging models side by side, their differences, and their error against thickness.
---

```{figure} ../assets/figures/method-images.jpg
:label: fig-method-images
:alt: Images of five imaging models for lamellae of 25, 200 and 800 nm

The same 300 × 300 Å region of the cell imaged with each model, for lamellae of 25, 200, and 800 nm. Each row has one gray scale. No shot noise, 3 µm underfocus at the mid-plane. Filtered for display only.
```

At 25 nm the five images look alike. At 800 nm the weak phase and single scattering images have about 2× the contrast of absorptive multislice, because neither removes the scattered electrons from the unscattered beam. The strong phase image has the right contrast, and its fine detail is wrong: its correlation with absorptive multislice is 0.55 at 800 nm.

```{figure} ../assets/figures/method-contrast.png
:label: fig-method-contrast
:alt: Image contrast of four imaging models over the contrast of absorptive multislice, against lamella thickness
:width: 60%

Root mean square contrast of each model over that of absorptive multislice, in the same region. Weak phase and single scattering give 1.1× at 200 nm, 1.3× at 400 nm, and 2.0× at 800 nm. Strong phase and multislice stay at 1.0×.
```

```{figure} ../assets/figures/method-differences.jpg
:label: fig-method-diff
:alt: Difference of each method from absorptive multislice

Each image of {numref}`fig-method-images` minus the absorptive multislice image of the same thickness. White is no difference.
```

## Error against thickness

```{figure} ../assets/figures/method-errors.png
:label: fig-method-errors
:alt: Error over shot noise of one tilt against thickness for four imaging models in three bands

Error power of each model against absorptive multislice, over the shot noise power of one tilt. The whole field is scored, so one isolated particle can only do better.
```

Error power over the shot noise power of one tilt, for a 200 nm lamella:

| Model | 20 Å shapes | 7 Å helices, sheets | 3 Å side chains |
|---|---|---|---|
| Weak phase | 30% | 43% | 110% |
| Strong phase | 15% | 37% | 100% |
| Single scattering | 28% | 17% | 16% |
| Multislice | 0.008% | 0.003% | 0.003% |

Thickest lamella that stays under 10% of the shot noise of one tilt:

| Model | 20 Å shapes | 7 Å helices, sheets | 3 Å side chains |
|---|---|---|---|
| Weak phase | 100 nm | 91 nm | 35 nm |
| Strong phase | 155 nm | 101 nm | 36 nm |
| Single scattering | 102 nm | 134 nm | 149 nm |
| Multislice | ≥ 800 nm | ≥ 800 nm | ≥ 800 nm |

Above 155 nm, only multislice stays under the pass line.

- The projection models fail first for fine detail, because they have no depth of field.
- Single scattering fails first for 20 Å shapes, because it leaves out the terms beyond first order.
- Relative to the shot noise, the errors of the simple models peak near 200 to 400 nm and then fall, because the shot noise grows faster.

Multislice without the absorptive term differs from the reference by at most 0.02% of the shot noise of one tilt. Part of this differs with the water around each particle and averages out. For 3 Å side chains in a 200 nm lamella, the part that is the same in every particle is 0.0006%, which passes 10% / $N$ for averages of up to about 17,000 particles. For 20 Å shapes the same rule gives about 1,600.
