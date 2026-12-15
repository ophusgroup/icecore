---
title: Running the code
description: How to build the cell model, run the imaging models, and make the figures.
---

The repository has three parts:

| Folder | What it does |
|---|---|
| [`scene/`](https://github.com/ophusgroup/icecore/tree/main/scene) | builds the atomic cell model and streams its atoms, slab by slab |
| [`forward/`](https://github.com/ophusgroup/icecore/tree/main/forward) | the imaging models, the benchmark runs, and the golden tests |
| [`talk/`](https://github.com/ophusgroup/icecore/tree/main/talk) | one folder per topic with the scripts and numbers behind the figures on this site |

```bash
git clone https://github.com/ophusgroup/icecore.git
```

## Requirements

- Python 3.12.
- `scene/`: numpy, scipy, and numba. It runs on the CPU. matplotlib is needed for figures, and biotite and hydride to rebuild the templates.
- `forward/`: the same plus PyTorch. abTEM, ase, and pytest for the tests. It uses a GPU if there is one. Set `ICEFWD_DEVICE` to choose, for example `cuda:1`.
- The benchmark needs an NVIDIA GPU with memory for 4096² complex images. We used an L40S with 46 GB.

Data live outside the repository, in the folder named by `ICECORE_DATA` (default `~/data/icecore`).

```{admonition} Input data
:class: note
The molecule templates (about 20 MB) and the built benchmark scenes (110 MB) are not in the repository, and some of the tests read them. `scene/templates.py` rebuilds the templates from the PDB and lipid files. Rebuilding a scene on another machine does not give the same atoms, so the benchmark scene `cell1000` has to be copied, not rebuilt.
```

## The cell model

```bash
cd icecore/scene
python build_scene.py test1000 1000        # a new 1000 × 1000 × 8000 Å scene
python quicklook.py test1000               # projected mass of each lamella
```

From Python:

```python
from cellscene import Scene

sc = Scene.load("cell1000", water_cache=True)
z0, z1 = sc.lamella(1000.0)                # a 100 nm lamella about the mid-plane
for za, zb, pos, Z in sc.iter_slabs(z0, z1, dz=2.5):
    ...                                    # positions in Å and atomic numbers
```

The options of `iter_slabs` leave out the water, the hydrogens, or the lipids, or give new water around the same proteins (`water_seed`).

## The imaging models

Run these from inside `forward/`:

```bash
pytest tests -q                            # golden tests
python scripts/snapshot_scene.py cell1000  # freeze the scene and its code
python scripts/run_ladder.py --scene standin    # small test scene, needs no data
python scripts/run_ladder.py --scene cell1000 --scene-root <snapshot> \
    --n 4096 --seeds 1 2 --tag my_run      # the benchmark, two water seeds
python scripts/analyze_ladder.py my_run    # band errors and noise
```

Set `ICEFWD_BONDING=all` to turn on the [bonding correction](sample/mean-inner-potential.md), as in every benchmark result on this site. The default is isolated atoms.

One benchmark run takes about 14 min for one water seed: 8 min of making water on 32 CPU threads, and 6 min on one L40S GPU. The images of one run compare with each other only if their water was made on the same machine, since the water relaxation rounds differently on different processors.

The READMEs in each folder describe every option, every run, and the known limits.

## This site

The site is built with [MyST](https://mystmd.org) from [`docs/`](https://github.com/ophusgroup/icecore/tree/main/docs). Its README explains how to refresh the figures.
