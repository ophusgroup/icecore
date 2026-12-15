---
title: Path length and defocus gradient
description: Tilting halves the electrons left in the image and spreads the defocus across the field.
---

## Longer path

```{figure} ../assets/figures/tilt-zero-loss.png
:label: fig-tilt-zero-loss
:alt: Zero-loss fraction against tilt angle for several lamellae
:width: 75%

Zero-loss electrons left in the image against tilt angle. Circles: simulated images of thickness $t$ at 0° and 2$t$ for 60°.
```

A lamella of thickness $t$ at tilt $\theta$ has a path of $t/\cos\theta$. At 60° a 200 nm lamella lets through half the zero-loss electrons it does at 0°, so the shot noise power of one tilt doubles (2.1×). For 400 nm it grows 4.2×.

Leaving the longer path out of the model costs 65%, 34%, and 30% of the shot noise of one tilt at 60°, for 20 Å shapes, 7 Å helices, and 3 Å side chains.

The decay length behind these numbers is $L$ = 280 nm, fitted to the benchmark cell at 10 mrad and a 15 eV slit. For pure ice at 14 mrad and a 20 eV slit the model gives 344 nm, 7% above the 322 nm measured by @rice2018. The uncertainty of their inelastic mean free path alone gives 325 to 362 nm.

## Defocus across the field

```{figure} ../assets/figures/tilt-defocus.png
:label: fig-tilt-defocus
:alt: Error of using one contrast transfer function per tilt against tilt angle
:width: 75%

Error of using one contrast transfer function (CTF) for the whole tilted field, over the shot noise of one tilt. Computed with isolated atoms, before the bonding correction.
```

At 60° the defocus of an 800 nm field spans 2.3 to 3.7 µm. One CTF per tilt stays under 10% of the shot noise of one tilt only below 24° for 20 Å shapes and 7° for 7 Å helices. Splitting the field into strips helps: at 60°, strips of 202, 55, and 12 nm pass for 20 Å shapes, 7 Å helices, and 3 Å side chains.

## Rotate the atoms

Rotating the atoms includes the path and the gradient without further work. Tilting the beam instead does not work with the usual small-angle propagator, which gives the wrong defocus along the path, 8 times too little across the tilt axis at 60°. An exact propagator with oblique slices would keep the slice count low. It is not tested.
