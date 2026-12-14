# icecore

`icecore` builds atomic models of a cellular lamella in vitreous ice and simulates transmission electron microscopy (TEM) images of them using forward models of increasing accuracy and cost.

We wrote it to answer a practical question for cryo-electron tomography (cryoET): how much physics does a forward model need at a given specimen thickness? We generate one atomic scene that is 800 nm thick, cut nested lamellae with thicknesses from 25 to 800 nm out of it, and image each lamella with models that range from a projected weak-phase approximation to full multislice. For each model we measure the error relative to the multislice reference, the noise from counting statistics and from the solvent, and the compute time.

![The benchmark sample cell1000](scene/figs/cell1000_slide.png)

*The benchmark sample `cell1000`, 100 x 100 x 800 nm, with the beam from left to right. Top: atomic model of a 30 nm section, coloured by component (water not drawn). Middle: projected mass of the same section. Bottom: 21 slices along the beam.*

## Quick start

The data are not in the repository. A new machine needs `$ICECORE_DATA/scene/templates/` and the built scenes in `$ICECORE_DATA/scene/scenes/` (130 MB in all), copied from a machine that has them. The scene code needs Python 3.12 with numpy, scipy, and numba, and the forward models also need torch. `scene/README.md` and `forward/README.md` list the versions we used.

Stream the atoms of a 100 nm lamella of `cell1000`, from inside `scene/`:

```python
from cellscene import Scene

sc = Scene.load("cell1000")
z0, z1 = sc.lamella(1000.0)                   # 100 nm, centred on the mid-plane z = 4000 A
for za, zb, pos, Z in sc.iter_slabs(z0, z1, dz=2.5):
    ...                                       # pos: float32 (N, 3) in A, Z: uint8 (N,)
```

Make the figure above with `python slide_figure.py cell1000` (about 1 min). Do not rebuild `cell1000` or `cell2000`: they are the benchmark samples, and a rebuild on another machine does not give the same atoms. The forward simulations are run from `forward/`, and its README lists the commands for the benchmark and the golden tests.

## Layout

| Folder | Contents |
|---|---|
| `scene/` | Builds the atomic scene from a seed (macromolecules, membranes, DNA, and explicit water) and streams it slab by slab. |
| `forward/` | Slice potentials, the forward models, the noise analysis, and the figure scripts. |

Large files such as downloaded structures, caches, atom arrays, and saved simulations are kept outside the repository. The default location is `~/data/icecore/`, which can be changed by setting the `ICECORE_DATA` environment variable. Each stage writes to its own subdirectory (`scene/` and `forward/`).

## Conventions

- All lengths are in Angstroms. The beam travels along z, which runs from 0 to 8000 Å, with the mid-plane at z = 4000 Å.
- The scene is periodic in x and y. We use footprints of 500 Å for prototyping, 1000 Å for the benchmark, and 2000 Å for large images.
- A lamella of thickness t contains every atom with |z - 4000 Å| < t/2.

## Status and limitations

This code is under active development and the results have not been validated against experiments. The scene has a realistic composition and density, but the arrangement of the cellular components is procedural. We do not yet model beam damage, charging, beam-induced motion, or the damage layers left by focused ion beam milling.

The `README.md` in each folder describes how to run it.
