---
title: Bonding and charged residues
description: What neutral isolated atoms leave out, how large it is, and what it costs to include.
---

```{figure} ../assets/figures/charges.png
:label: fig-charges
:alt: Change in the image from bonding and from charged residues in three bands

Change in the image when bonding and charged residues are added, over the shot noise of one tilt. Bars: 200 nm lamella. Ticks: 100 nm. The unscreened case is an upper bound and is not physical.
```

Neutral isolated atoms miss two things. Bonding lowers the mean inner potential by about 8%. Charged residues add a long-range potential around each charge.

| Effect | 20 Å shapes | 7 Å helices, sheets | 3 Å side chains | Added GPU time | Fails for averages of | Include |
|---|---|---|---|---|---|---|
| Bonding correction | 0.87% | 0.23% | 0.12% | none | $N$ ≥ 12 | yes, always |
| Charged residues, screened | 5.5% | 2.6% | 0.33% | +4% (estimate) | $N$ ≥ 2 | yes, always |
| Poisson-Boltzmann screening | not run | not run | not run | not timed, CPU once per protein | | to test the screening |
| Real bonding, DFT | not run | not run | not run | 2,500 core-hours for a protein of 12,000 atoms [@gavini2023] | | no |

Values are the error of leaving the effect out, in % of the shot noise of one tilt, for a 200 nm lamella. An average of $N$ particles fails when that error exceeds 10% / $N$, which happens first for 20 Å shapes.

## Bonding

The bonding correction multiplies the tabulated scattering factors (see [](mean-inner-potential.md)). It adds no GPU time, and it is on in every benchmark run. It gets the mean right at low spatial frequency. The directional part of the bonding density needs density functional theory, or a transferable model of it. It is reported to change the calculated potential map of a protein by 5 to 15% at the atoms at 1 Å resolution, and by more at lower resolution and at charged groups [@kulik2025]. We have not tested it here.

## Charged residues

A charge $\Delta Q$ in units of $e$ changes the scattering factor by about $0.096\,\Delta Q/q^2$ Å, where $q$ is the spatial frequency in Å⁻¹. For one charge this is 38 Å for 20 Å shapes, against 2.0 to 2.5 Å for a neutral carbon, nitrogen, or oxygen atom. Scattering factors of ions are tabulated by @peng1998 and @yonekura2018. Positive and negative charges mostly cancel over 20 Å.

Water screens the rest. In vitreous ice the water dipoles are frozen in the arrangement they had around each charge. The water in our model has no dipoles, so we add the screening: bare charge within 3 Å, and beyond that a factor of 80 and a Debye length of 8 Å for 150 mM ions. With no screening at all the change would be 73× the shot noise of one tilt for 20 Å shapes.

The effect is seen in maps. Density of aspartate vanishes when low-resolution data are included [@yonekura2015], and glutamate and aspartate are weaker than their neutral relatives at 3.2 Å [@bartesaghi2014]. We found no published size for a 3 to 20 Å tomography image.

Include both. The bonding correction adds no GPU time, and the screened charges add about 4% to it. For one tomogram both errors stay under the 10% line, and averages need the two corrections.
