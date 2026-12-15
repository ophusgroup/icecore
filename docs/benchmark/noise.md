---
title: Noise in one image
description: Shot noise, solvent noise, and crowding, measured on the benchmark cell.
---

```{figure} ../assets/figures/noise-ribosome.jpg
:label: fig-noise-ribosome
:alt: Images and residuals of a ribosome with solvent noise and shot noise for six thicknesses

An 80S ribosome on the mid-plane of the cell. Top three rows: the image with no noise, with new water around the same proteins, and with new water and the shot noise of one tilt at 3 e/Å². Bottom two rows: what each noise adds. A 20 Å Gaussian filter is applied for display only.
```

Three things hide a molecule in one image of a cell.

- **Shot noise** comes from counting a finite number of electrons.
- **Solvent noise** is the contrast of the random water arrangement. It is different around every particle.
- **Crowding** is the contrast of all other molecules and membranes in the beam path.

```{figure} ../assets/figures/noise-scaling.png
:label: fig-noise-scaling
:alt: Noise power against lamella thickness in three resolution bands

Noise power against lamella thickness, in each resolution band. Shot noise grows as $\exp(t/L)$, with thickness $t$ and decay length $L$ = 280 nm. Solvent noise and crowding grow about in proportion to $t$.
```

## Solvent noise

We run the same proteins with two water seeds and compare. The solvent noise power, in % of the shot noise of one tilt, is:

| Lamella thickness (nm) | 25 | 50 | 100 | 200 | 400 | 800 |
|---|---|---|---|---|---|---|
| 20 Å shapes | 3.6% | 6.7% | 12% | 17% | 19% | 9.2% |
| 7 Å helices, sheets | 4.7% | 8.8% | 15% | 21% | 20% | 9.3% |
| 3 Å side chains | 10% | 18% | 29% | 38% | 31% | 11% |

It peaks near 200 to 400 nm, because beyond that the shot noise grows faster than the solvent noise.

The scene water has about twice the density fluctuations of liquid water at 8 to 25 Å, so the solvent noise for 20 Å shapes may be too high.

## Crowding

For 20 Å shapes, crowding reaches the shot noise of one tilt in lamellae of 200 to 400 nm. For 7 Å helices and 3 Å side chains it stays at or below 44% of it. Crowding is signal from other molecules. A forward model that contains those molecules can account for it, and one that treats them as random background cannot.

## A second target

```{figure} ../assets/figures/noise-proteasome.jpg
:label: fig-noise-proteasome
:alt: Images and residuals of a 20S proteasome with solvent noise and shot noise for six thicknesses

The same rows for a 20S proteasome. The solvent noise is the same over the proteasome as around it: its rms inside the outline is 0.92 to 1.08 of that outside, at every thickness.
```

## When more dose stops helping

```{figure} ../assets/figures/poisson-dose.jpg
:label: fig-poisson
:alt: Noiseless and Poisson sampled images of lamellae of 25, 100 and 400 nm
:width: 60%

Left: noiseless images of three lamellae. Right: the same images with Poisson noise for 3 e/Å² per tilt. The noise is added after the simulation, so one simulation gives every dose.
```

```{figure} ../assets/figures/crossover-dose.png
:label: fig-crossover
:alt: Crossover dose against lamella thickness
:width: 75%

Crossover dose, where the shot noise equals the solvent noise plus crowding. Above it, the sample sets the noise floor.
```

The crossover dose $D^* = 1/[\langle I \rangle\,(P_\mathrm{solvent} + P_\mathrm{crowding})]$, where $P$ is a noise power and $\langle I \rangle$ the mean zero-loss intensity, is lowest near 200 nm: 2.2 e/Å² for 20 Å shapes, 4.7 e/Å² for 7 Å helices, and 4.2 e/Å² for 3 Å side chains. A detector with a detective quantum efficiency (DQE) below one raises it by 1/DQE.

Damage, charging, and the detector are left out of this page.
