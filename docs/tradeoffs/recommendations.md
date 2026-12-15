---
title: Recommendations
description: What we would put in a forward model today, what we would leave out, and what has to be measured.
---

```{figure} ../assets/figures/recommendations.png
:label: fig-recommendations
:alt: Error of forward models and protein models over the shot noise of one tilt, with their times

Left: imaging models for a 200 nm lamella, against absorptive multislice. Right: models of one 20S proteasome behind 100 nm of ice, against all atoms with hydrogen. Dashed line: 10% of the shot noise of one tilt. Dotted line: 10% / 100, for an average of 100 particles.
```

These follow from one example cell and from simulation only.

## Use

- **Absorptive multislice.** At 200 nm no simpler model passes. For 3 Å side chains the projections already fail above 36 nm.
- **Atomic water**, or [surrogate water](../surrogates/water.md) once its border with proteins is tested.
- **Atomic proteins with hydrogen** for averages. A 3 Å density map is enough for averages of up to about 70 proteasomes.
- **The bonding correction and screened charges** always. The correction adds no GPU time, and the charges add about 4% to it.
- **The aperture and slit of the experiment**, the CTF, magnification, and the true tilt geometry for every detail. Spherical aberration and astigmatism for 3 Å side chains.
- **A damage envelope** at every tilt.
- **1 Å pixels with the add-back** when 20 Å shapes and 7 Å helices are enough. This brings a 41-tilt series to about 14 h on one L40S GPU.

## Leave out, for now

- Energy spread and illumination angle of a modern microscope.
- Full density functional theory.

Charging is in neither list, because the charge of a lamella is not known. [](../motion/charging.md) shows that a small fraction of trapped charges would be enough to matter.

## Measure

| Quantity | What exists |
|---|---|
| Mean inner potential | liquid water, 4.48 ± 0.19 V [@yesibolati2020]; one value for vitreous ice, 3.5 ± 1.2 V [@harscher1998], as quoted by @duninborkowski2019; none found for protein |
| Electrons lost outside the aperture | one study, with a 100 µm aperture of about 14 mrad [@rice2018] |
| Inelastic mean free path in ice, 300 kV | 395 nm for a 15 eV slit and 435 nm for a 20 eV slit [@rice2018] |
| Tilt and drift of a lamella during one exposure | none found |
| Charge on a lamella | none found |
| Tilt series of a known particle in ice of measured thickness | none found |

The last one would test a whole forward model at once.

## How to judge an error

Model errors should be less than 10% of the noise left after averaging: 10% of the shot noise of one tilt for one tomogram, and 10% / $N$ of it for an average of $N$ particles. The 10% is a proposal. See [](../benchmark/scoring.md).
