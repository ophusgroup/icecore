---
title: Incoherence
description: Energy spread and illumination angle are small on a modern microscope, and far too large in some simulators.
---

```{figure} ../assets/figures/incoherence.png
:label: fig-incoherence
:alt: Error spectra for energy spread, illumination angle and focus through the lamella

Error of leaving out each effect against resolution, over the shot noise of one tilt, for a 200 nm lamella: energy spread of two electron sources, illumination angle as measured and as set in two simulators, and focus through the lamella.
```

A finite energy spread and a finite illumination angle damp the contrast at spatial frequency $q$ by

$$
E_t(q) = \exp\!\left[-\tfrac{1}{2}(\pi\lambda\Delta q^2)^2\right], \qquad
E_s(q) = \exp\!\left[-\left(\frac{\pi\alpha}{\lambda}\right)^2\left(C_s\lambda^3 q^3 - \Delta f\,\lambda q\right)^2\right],
$$

where $\lambda$ is the wavelength, $\Delta$ is the focal spread, $\alpha$ is the illumination semi-angle at 1/e, $C_s$ is the spherical aberration, and $\Delta f$ is the defocus. The focal spread is 33 Å for a 0.7 eV energy spread and 15 Å for 0.3 eV.

- **Measured values are small.** Energy spreads of 0.71 and 0.28 eV [@nakane2020] and angles of 1 to 2 µrad [@glaeser2021] stay under the 10% line in every band. The energy spread costs at most 0.06% of the shot noise of one tilt for 3 Å side chains.
- **Simulator defaults are large.** Angles of 30 µrad to 100 µrad, as in the InSilicoTEM code and in Parakeet [@parkhurst2021], cost 18% to 53% of the shot noise of one tilt for 3 Å side chains at 200 nm.
- **Focus through the lamella is the large term.** The depth of a 200 nm lamella spreads the focus by 58 nm rms and crosses the 10% line for 7 Å helices and 3 Å side chains. Multislice includes it, and a projection leaves it out.

## Envelope or sum

Multiplying the wave by an envelope is not the same as summing images over the angles. At 20 µrad the envelope gives 57 to 388 times the error of the sum for 20 Å shapes, because it also damps the interference between scattered beams. The sum needs 3 defocus values and 3 × 3 angles at 2 µrad, or 15 × 15 angles at 20 to 100 µrad. Each image takes 4 ms at 4096² pixels on one L40S GPU, from the same exit wave.

```{include} ../parts/isolated-atoms.md
```
