---
title: Golden tests
description: Reference problems with known answers, for checking any forward model of cryo electron tomography.
---

A golden test is a small problem with a known answer. We use three kinds: an exact result, another code, and an experiment. Numerical errors are the same in every copy of a particle, so the pass line for them is 10% / $N$ of the shot noise of one tilt, for an average of $N$ particles.

All values are at 300 kV.

## Against exact answers

| Test | Expected | Our result, relative error |
|---|---|---|
| Potential of one oxygen atom, 0.125 Å pixels | Kirkland scattering factor [@kirkland2010] | 1.8 × 10⁻⁴ below half the band limit, 1.7 × 10⁻² at the band limit |
| Spread of a Gaussian wave after 0.5 and 1 µm | analytic width | 3.6 × 10⁻¹⁰ |
| Image of a weak cosine phase grating, 3 µm underfocus | $2\varepsilon\sin\chi$, with phase amplitude $\varepsilon$ and lens phase $\chi$ | 5.0 × 10⁻⁹ |
| Mean potential of a block of water | 4.59 V for isolated atoms at 0.94 g/cm³ | 2.3 × 10⁻⁸ |
| Flux: exit plus absorbed electrons | incident electrons | 7.4 × 10⁻⁵ |
| Weak phase limit, one carbon atom | all imaging models agree | 1.2 × 10⁻⁶ or better |

## Against another code

| Test | Result |
|---|---|
| Scattering factor tables against abTEM [@madsen2021] | identical |
| Potential against abTEM, 0.05 Å pixels, inside 10 mrad | 9 × 10⁻⁴ |
| Exit wave against abTEM, 24 × 24 × 20 Å of water and protein, 0.05 Å pixels | 1 × 10⁻³ inside 10 mrad, 5 × 10⁻³ from there to 20 mrad |
| All lamellae in one pass against one run per lamella | 8 × 10⁻⁷ |
| 2.5 Å slices against 0.625 Å | image changes by 1.0 to 1.5% |
| 0.25 Å pixels against 0.05 Å | image changes by 0.8 to 8.7% |

The last two are changes in image amplitude over 25 to 800 nm, relative to the image contrast. [](physics/convergence.md) gives them over the shot noise.

The comparison with abTEM covers only that small box.

## Against experiment

| Quantity | Measured | Simulated |
|---|---|---|
| Decay length of the zero-loss image, ice, 20 eV slit, 100 µm aperture (about 14 mrad) | 322 ± 6 nm [@rice2018] | 344 nm, 7% above |
| Mean inner potential, liquid water | 4.48 ± 0.19 V [@yesibolati2020] | 4.87 V with isolated atoms; 4.48 V with the [correction](sample/mean-inner-potential.md), which is fitted to this value |
| Mean inner potential, vitreous ice | 3.5 ± 1.2 V (1998) | 4.22 V |
| Mean inner potential, protein | none found | 0.92 of isolated atoms, assumed |

Compare at the aperture and slit width of the data. The decay length is 280 nm for the benchmark cell at 10 mrad and a 15 eV slit, and 344 nm for pure ice at 14 mrad and a 20 eV slit. The inelastic mean free path is an input to our model, so it cannot be used as a test. The paper gives the aperture in micrometers, and 14 mrad is our reading of it for a Krios.

## Errors these tests caught

- **A lattice in the water.** The first water kept 14% of the amplitude of its starting grid. A wider random displacement left 0.13%, which still added up through a thick lamella. A random offset for every row then brought the spots to 0.1 to 5.3 times the diffuse level in the 25 nm lamella. That is low, and not zero.
- **Membranes from one bead per lipid.** These scattered 7 to 10 times too strongly at 20 to 30 Å. Each lipid now has 7 beads.

## A public reference set

The scene takes about 70 MB, since its water is made from a seed. The reference images and exit waves take about 3.5 GB for each sample model and water seed. These have not been published yet.

The tests are in [`forward/tests`](https://github.com/ophusgroup/icecore/tree/main/forward/tests).
