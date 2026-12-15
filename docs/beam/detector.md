---
title: Detector
description: The transfer function blurs the image, and the quantum efficiency raises the noise.
---

```{figure} ../assets/figures/detector.png
:label: fig-detector
:alt: DQE and estimated MTF of the Falcon 4i against spatial frequency

Detective quantum efficiency (DQE) of the Falcon 4i from its [datasheet](https://assets.thermofisher.com/TFS-Assets/MSD/Datasheets/falcon-detector-datasheet-ds0371.pdf), and a modulation transfer function (MTF) estimated from it. We found no published MTF. Dotted: an ideal pixel. Triangle: lower bound for the K3.
```

The detector acts on the image spectrum $I(q)$ at spatial frequency $q$ in two ways:

$$
I_\mathrm{det}(q) = \mathrm{MTF}(q)\,I(q) + \text{noise}, \qquad
P_\mathrm{noise}(q) = \frac{P_\mathrm{shot}}{\mathrm{DQE}(q)}, \qquad
\mathrm{DQE}(q) = \frac{\mathrm{MTF}(q)^2}{\mathrm{NPS}(q)}
$$

Here $P_\mathrm{shot}$ is the shot noise power of one tilt, $P_\mathrm{noise}$ is the noise power on the detector referred back to the image, and NPS is the noise power spectrum in units of $P_\mathrm{shot}$. The MTF multiplies the image. The DQE changes only the noise.

With 1 Å pixels, 3 Å sits at 0.67 of the Nyquist frequency, where the DQE is about 0.65. The noise power there is 1.5 times higher. Leaving out the MTF costs 1.5% of the shot noise of one tilt for 3 Å side chains and 0.08% for 20 Å shapes, at 200 nm.

Two electrons that land close together in one frame count as one. This scales the contrast down, by 17% at 8 electrons per pixel per second in the Falcon 4i [application note](https://sites.bu.edu/cryoem/files/2024/09/Falcon4i_Apps_Note_v1.6.pdf), and by about 9% at 4 (our estimate).

```{admonition} Assumption
:class: note
The MTF is taken as the square root of DQE($q$)/DQE(0), which assumes a flat noise power spectrum.
```

Both are one multiplication in Fourier space, 4 ms at 4096² pixels on one L40S GPU.

```{include} ../parts/isolated-atoms.md
```
