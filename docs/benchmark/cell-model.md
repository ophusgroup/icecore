---
title: The cell model
description: An atomic model of an 800 nm thick piece of a cell, with explicit water, built from PDB structures and a random seed.
---

```{figure} ../assets/figures/cell-model.jpg
:label: fig-cell
:alt: Atoms, projected mass and slices of the benchmark cell

The benchmark cell `cell1000`, beam from left to right. Top: atoms of a 30 nm section, colored by component, water not drawn. Middle: projected mass of the same section. Bottom: 21 slices along the beam, each projected and seen at an angle.
```

The benchmark is one atomic model, 100 × 100 nm across and 800 nm along the beam, with about 800 million atoms. It contains a nuclear envelope, chromatin, cytoplasm with ribosomes, proteasomes, a microtubule, actin filaments, vesicles, a pool of soluble proteins, and explicit water. Making the 800 nm of atoms takes about 10 min on 32 CPU threads.

It is an example, and we do not propose it as a standard sample. Any atomic model of a cell would serve the same purpose, which is to give every imaging model the same realistic object.

## What is in it

| Component | Model | Source |
|---|---|---|
| Nuclear envelope | two lipid bilayers, 24 nm apart | POPC bilayer simulated with the CHARMM36 force field [@klauda2010] |
| Vesicles | lipid spheres, 40, 42, and 44 nm outer diameter | same |
| Ribosomes | free, and bound to the outer nuclear membrane | PDB 6QZP [@natchiar2017] |
| Proteasomes | 26S and 20S | PDB 5GJR [@huang2016] and 5LE5 [@schrader2016] |
| Microtubule | 13 protofilaments, bent on a 600 nm radius | PDB 3JAR [@zhang2015] |
| Actin | straight helical filaments | PDB 8A2T [@oosterheert2022] |
| Chromatin | tetranucleosomes and mononucleosomes | PDB 1ZBB [@schalch2005] and 1KX5 [@davey2002] |
| Soluble proteins, tRNA | common proteins from 8.6 to 170 kDa, placed at random | PDB 1UBQ [@vijaykumar1987] and 11 others, listed in the [references](../references.md) |
| Water | explicit H₂O at 0.94 g/cm³ | generated from a seed |

The atomic models come from the Protein Data Bank [@berman2000]. The membranes have about 561,000 POPC lipids at 65 Å² each, drawn at random from 72 shapes. The bilayer is the equilibrated one of the Klauda lab at 303 K.

The cytoplasm holds 250 mg/mL of macromolecules. The nucleus holds 100 mg/mL of protein and 120 mg/mL of chromatin. All macromolecules carry hydrogens.

The mid-plane holds a vesicle, a reference ribosome, a 20S proteasome, and a nucleosome, so every lamella cut about the mid-plane contains them.

## Water

Water is never tiled from a small simulated box, because a repeated box gives lattice spots in thick samples. Each molecule starts in its own grid cell, is displaced by a random amount, and is then relaxed for 20 steps to remove close contacts. Every random number is a hash of the seed and the molecule index, so any 13 nm chunk can be made on its own and joins its neighbors without a seam. A second seed gives new water around the same proteins, which is how we measure solvent noise.

## Limitations

- The layout is procedural. It does not come from a tomogram, and the soluble proteins do not follow a proteome.
- The water is a fast approximation. Its density fluctuations at wavelengths of 8 to 25 Å are about twice those of liquid water, its hydrogens point in random directions, and there are no hydration shells [@shang2012], ions, or small metabolites.
- Membranes are pure POPC, with no proteins or cholesterol. There are no nuclear pores.
- The model has no damage layer from ion beam milling, no radiation damage, no charging, and no motion. Those are treated apart in [](../motion/motion.md).

The generator is in [`scene/`](https://github.com/ophusgroup/icecore/tree/main/scene). See [](../running.md) to use it.
