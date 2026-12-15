---
title: icecore
short_title: icecore
description: Forward simulation of cryo electron tomography, from an atomic model of a cell lamella to a tilt series, with the error and the cost of every approximation.
site:
  hide_outline: true
  hide_title_block: true
---

# icecore: from atomic model to tilt series

A digital twin of a cryo electron tomography experiment needs a forward model: given the atoms of a cell lamella, what does the microscope record? Full physics is accurate and slow, approximations are fast, and the useful question is which approximations change the answer by less than the shot noise already does.

`icecore` is a set of simulation tools and tests that answers this for one example benchmark, an atomic model of a cell from 25 to 800 nm thick. Each step of the forward model is replaced by cheaper versions, and each replacement is scored by its error against the shot noise of one tilt and by its compute time.

**Slides:** [From Atomic Model to Tilt Series: A Tractable Forward Model](https://docs.google.com/presentation/d/1qIdIj_VBZ9iFl9mGi977QE8j_3c7dmYi/edit?usp=sharing&rtpof=true&sd=true), Colin Ophus, Biohub workshop on a digital twin for cryo electron tomography, 15 December 2026.

```{figure} assets/figures/cell-model.jpg
:alt: Atomic model of a cell lamella, its projected mass, and slices along the beam

The benchmark cell, 100 × 100 nm across and 800 nm along the beam, with the beam from left to right. Top: atoms of a 30 nm section, colored by component, water not drawn. Middle: projected mass of the same section. Bottom: 21 slices along the beam.
```

## Main results

All numbers are simulations of this one example cell, at 300 kV, 3 µm underfocus, and 3 e/Å² per tilt. The pass line is our proposal: the model error must stay under a tenth of the noise that is left. For one tomogram that is 10% of the shot noise of one tilt. For an average of $N$ particles it is 10% / $N$.

- **Thickness sets the noise.** A 200 nm lamella keeps 49% of the electrons in the zero-loss image, so its shot noise power is 2.0× that of no sample. At 800 nm it is 17.5×. [](benchmark/scoring.md)
- **Projection models work for shapes in thin lamellae.** For 20 Å shapes, one strong phase screen passes up to 155 nm. For 3 Å side chains, the same model passes only to 36 nm, while multislice passes at every thickness tested. [](physics/errors.md)
- **Multislice is affordable.** One 200 nm image of 4096² pixels takes about 34 s on one NVIDIA L40S GPU once the atoms are made. A 41-tilt series of an 800 nm field takes about 14 GPU hours with 1 Å pixels. [](tilt/geometry.md)
- **Water needs its noise, from atoms or from a random field.** Continuum water misses solvent noise worth 4 to 19% of the shot noise of one tilt for 20 Å shapes. A Gaussian field with the right spectrum replaces it. [](surrogates/water.md)
- **Proteins need atoms, or maps made from atoms.** Density maps and stamped templates reproduce atomic proteins well below the pass line for one tomogram. [](sample/proteins.md)
- **Motion and damage come first on the list of what is missing.** By tilt 41, leaving damage out costs 46% of the shot noise of one tilt for 20 Å shapes. Motion can cost more than 10% for 3 Å side chains from the first tilt. Neither is part of the benchmark images, and the tilt of a lamella during an exposure has not been measured. [](motion/motion.md)

## Where to start

| If you want | Read |
|---|---|
| the test problem and how errors are scored | [Benchmark](benchmark/cell-model.md) |
| the imaging models, from weak phase to absorptive multislice | [Forward physics](physics/methods.md) |
| atoms, water, proteins, mean inner potential | [Sample model](sample/potentials.md) |
| aperture, aberrations, energy filter, detector | [Beam and detection](beam/priorities.md) |
| beam-induced motion, charging, radiation damage | [Motion and damage](motion/motion.md) |
| what to use at each thickness and resolution | [Accuracy against cost](tradeoffs/grids.md) |
| reference problems to check another code | [Golden tests](golden-tests.md) |
| the code | [Running the code](running.md) and [GitHub](https://github.com/ophusgroup/icecore) |

```{admonition} Status
:class: note
This is work in progress by the [Ophus group](https://colab.stanford.edu/) at Stanford, prepared for the Biohub workshop on a digital twin for cryo electron tomography in December 2026. It is simulation only, on one example cell. Numbers marked *estimate*, *not tested*, or *not measured* are just that.
```
