# icecore

`icecore` builds atomic models of a cellular lamella in vitreous ice and simulates transmission electron microscopy (TEM) images of them using forward models of increasing accuracy and cost.

We wrote it to answer a practical question for cryo-electron tomography (cryoET): how much physics does a forward model need at a given specimen thickness? We generate one atomic scene that is 800 nm thick, cut nested lamellae with thicknesses from 25 to 800 nm out of it, and image each lamella with models that range from a projected weak-phase approximation to full multislice. For each model we measure the error relative to the multislice reference, the noise from counting statistics and from the solvent, and the compute time.

## Layout

| Folder | Contents |
|---|---|
| `scene/` | Builds the atomic scene from a seed (macromolecules, membranes, DNA, and explicit water) and streams it slab by slab. |
| `forward/` | Slice potentials, the forward models, the noise analysis, and the figure scripts. |

Large files such as downloaded structures, caches, atom arrays, and saved simulations are kept outside the repository. The default location is `~/data/icecore/`, which can be changed by setting the `ICECORE_DATA` environment variable. Each stage writes to its own subdirectory (`scene/` and `forward/`).

## Conventions

- All lengths are in Angstroms. The beam travels along z, which runs from 0 to 8000 Å, with the mid-plane at z = 4000 Å.
- The scene is periodic in x and y. We use footprints of 512 Å for prototyping, 1024 Å for the benchmark, and 2048 Å for large images.
- A lamella of thickness t contains every atom with |z - 4000 Å| < t/2.

## Status and limitations

This code is under active development and the results have not been validated against experiments. The scene has a realistic composition and density, but the arrangement of the cellular components is procedural. We do not yet model beam damage, charging, beam-induced motion, or the damage layers left by focused ion beam milling.

The `README.md` in each folder describes how to run it.
