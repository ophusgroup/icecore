---
title: Explicit or united-atom hydrogen
description: Merging each hydrogen into its heavy atom halves the atom count and hardly changes the image.
---

```{figure} ../assets/figures/hydrogens.png
:label: fig-hydrogens
:alt: Error of united atoms in three bands, and time per slice with and without explicit hydrogen

Left: error of united atoms against explicit hydrogen, over the shot noise of one tilt, for water alone and for proteins and RNA alone. Right: time per 2.5 Å slice of the whole cell.
```

A united atom replaces a heavy atom and its hydrogens by one scatterer. Averaged over all orientations, a heavy atom X with $n$ hydrogens has the scattering factor

$$
f_\mathrm{X}(q) + n\,f_\mathrm{H}(q)\,\mathrm{sinc}(2\pi q\,r_\mathrm{XH}),
$$

where $f_\mathrm{X}$ and $f_\mathrm{H}$ are the scattering factors of the heavy atom and of hydrogen, $q$ is the spatial frequency, and $r_\mathrm{XH}$ is the bond length. A PDB model then needs only the number of hydrogens on each heavy atom.

- The largest error is 1.3% of the shot noise of one tilt, for water in a 100 nm lamella in the band of 3 Å side chains. It is below the pass line for one tomogram.
- Explicit hydrogen takes about 17% more GPU time per slice, 33.5 against 28.7 ms. This is an estimate from two runs and was not timed as one.
- Water gains the most, since it has 2.7× fewer atoms with united atoms. Proteins and RNA gain almost nothing, because their cost is one Fourier transform per element.
- The hydrogens of a protein sit at fixed positions, so their error is the same in every particle. For averages of 10,000 particles it exceeds 10% / $N$ for 3 Å side chains. Keep explicit hydrogen there.
