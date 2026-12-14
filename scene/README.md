# scene

This folder builds a seeded atomic model of an 800 nm thick slab of a cell and streams it slab by slab to a forward simulation. The scene contains a nuclear envelope, chromatin, cytoplasm with ribosomes, a microtubule, actin filaments, vesicles, soluble proteins, and explicit vitreous water. It was built quickly to make figures for a talk. The composition and density are realistic, but the arrangement is procedural and the limitations listed at the end are real.

![Overview of cell1000](figs/cell1000_slide.png)

*`cell1000`, 100 x 100 x 800 nm, beam from left to right. Top: atomic model of a 30 nm section, coloured by component (water not drawn). Middle: projected mass of the same section. Bottom: 21 slices along the beam, each projected and viewed at an angle; slice 11 holds the mid-plane.*

## Quick start

```bash
uv venv ~/data/icecore/env/scene --python 3.12                     # once
uv pip install --python ~/data/icecore/env/scene numpy scipy numba matplotlib biotite hydride
PY=~/data/icecore/env/scene/bin/python
cd ~/repos/icecore/scene
$PY build_scene.py test1000 1000            # build a new 1000 x 1000 x 8000 A scene (about 1 min)
$PY quicklook.py cell1000                   # projected mass of each lamella and side views, solutes only
$PY quicklook.py cell1000 --water           # the same with water (about 25 min, fills the water cache)
$PY slide_figure.py cell1000                # 2:1 overview figure for a slide (model, projected mass, slices)
$PY validate_water.py                       # water structure checks
```

The input data are not in the repository. Building a scene needs `$ICECORE_DATA/scene/templates/` (20 MB); copy it from a machine that has it, or rebuild it from the PDB and lipid files with `$PY templates.py ~/data/icecore/scene` (see "Using a scene on another machine" below). Built scenes are `cell1000` (1000 A footprint, the benchmark) and `cell2000` (2000 A footprint, for large images). Do not rebuild them under the same names, since that overwrites the benchmark samples. `build_scene.py NAME LX [SEED]` builds any footprint. Below about 900 A the compartments become too narrow for the large objects and the build drops what does not fit.

## Using a scene from Python

```python
import os, sys
sys.path.insert(0, os.path.expanduser("~/repos/icecore/scene"))
from cellscene import Scene

sc = Scene.load("cell1000", water_cache=True)
z0, z1 = sc.lamella(1000.0)                  # 100 nm lamella centred on the mid-plane
for za, zb, pos, Z in sc.iter_slabs(z0, z1, dz=2.5):
    ...                                      # pos: float32 (N, 3) in A, Z: uint8 (N,)
```

`iter_slabs(z_min, z_max, dz, ...)` yields consecutive slabs that cover `[z_min, z_max)`. Each slab holds the solute and water atoms together, with x and y wrapped into `[0, Lx)` and `[0, Ly)`. Importing `cellscene` needs only numpy, scipy, and numba.

| Argument | Default | Effect |
|---|---|---|
| `solutes` | `True` | `False` gives the water only. |
| `water` | `True` | `False` gives the solutes only. |
| `water_seed` | scene seed | Another integer gives new water. The solutes and the carved volume do not change. |
| `lipids`, `macromolecules` | `True` | Leave out one class of solutes. |
| `instances` | `None` | Keep only these macromolecules (manifest ids), for example one ribosome. |
| `hydrogens` | `True` | `False` leaves out every explicit hydrogen. The heavy atoms do not move. |
| `attached_h` | `False` | `True` yields a fifth item, the number of hydrogens attached to each atom (uint8). A water oxygen has 2 and a hydrogen has 0. |

The water is always carved by the full scene, whichever solutes are returned. A united-atom stream is `hydrogens=False, attached_h=True`. `sc.atoms(z_min, z_max, ...)` returns the same atoms for one z range without slicing.

A lamella of thickness t is `sc.lamella(t)`, which is every atom with |z - 4000 A| < t/2. Solutes are cut atom by atom at the lamella faces. Waters are cut by the position of their oxygen, so a hydrogen of a water at a face can lie up to 1 A outside the lamella. These hydrogens are given to the first or last slab.

### Ground truth

- `sc.manifest()` returns one entry per macromolecule: `type` (template name), `t` (position of its centre of mass), `R` (3 x 3 rotation), `region` (0 nucleus, 1 perinuclear space, 2 cytoplasm, 3 + k inside vesicle k), and `role` (`reference`, `microtubule`, `actin`, `bound`, `soluble`, and others). An atom of an instance is `R @ template_atom + t`. The arrays behind it are `sc.inst_type`, `sc.inst_R`, `sc.inst_t`, and `sc.inst_role`.
- `sc.instances_of(type=..., role=...)` returns manifest ids. The reference ribosome is `sc.instances_of("ribosome_80S", "reference")`.
- Lipids are stored as arrays (`sc.lipid_origin`, `sc.lipid_rot`, `sc.lipid_conf`, `sc.lipid_membrane`) and are numbered after the macromolecules wherever an instance id is returned.
- `sc.ves` lists the vesicles as (x, y, z, radius of the bilayer mid-surface) and `sc.ne_X(y, z)` is the centre surface of the nuclear envelope.
- The same data are on disk in `$ICECORE_DATA/scene/scenes/<name>/` as `manifest.json` and `instances.npz`.

### Coarse-grained model

`sc.beads(z_min, z_max)` returns one bead per residue, nucleotide, and lipid, computed from the same instances as the atoms. It returns a dict with `pos` (centre of mass, wrapped in x and y), `name_id` with the list `names` (residue names such as `ALA`, `G`, `DA`, `POPC`), `kind` (0 protein, 1 nucleic acid, 2 lipid, 3 other), `mass` in Da, `n_heavy`, and `instance`. Beads are selected whole by the z of their centre. The residue tables are in `templates/<name>_residues.npz`.

### Water cache

Water is generated when a slab is first requested, at about 3 x 10^5 molecules per second on 8 to 16 free cores. With `water_cache=True` each carved chunk (127 A of z) is saved in the scene folder and later passes read it from disk. The cache folder name contains the water seed and a hash of the water settings and the solutes, so a rebuilt scene never reads stale water. The cache takes about 7 GB per seed for `cell1000` and about 27 GB for `cell2000`.

## Conventions

- All lengths are in Angstroms. The beam travels along +z, which runs from 0 to 8000 A, with the mid-plane at z = 4000 A.
- The scene is periodic in x and y and is not periodic in z.
- The nucleus is at low x and the cytoplasm at high x. They meet without a membrane at the periodic boundary in x.
- The scene is stored as instances, each a template with a rigid transform. Atoms are generated on request.
- Everything is reproducible from the seed in the scene configuration (`sc.cfg`).

## What is in the scene

| Component | Model | Source |
|---|---|---|
| Nuclear envelope | Two POPC bilayers separated by a 20 to 30 nm perinuclear space, curved along z with a shallow wave along y and z | CHARMM36 POPC bilayer (Klauda lab), 72 conformers, 65.2 A^2 per lipid |
| Vesicles | POPC spheres, 40 to 70 nm outer diameter, one centred on the mid-plane | same |
| Ribosomes | Free in the cytoplasm and bound to the outer nuclear membrane with the exit tunnel facing the membrane | PDB 6QZP |
| Proteasomes | 26S and 20S | PDB 5GJR, 5LE5 |
| Microtubule | One finite segment of 13 protofilaments built from tubulin dimers, tilted out of the lamella plane and bent on a 600 nm radius | PDB 3JAR |
| Actin filaments | Straight helical filaments of 27 to 54 protomers | PDB 8A2T |
| Chromatin | Tetranucleosomes with linker DNA and mononucleosomes | PDB 1ZBB, 1KX5 |
| Soluble proteins and tRNA | A pool of common proteins from 8.6 to 170 kDa placed at random | PDB 1UBQ and others, listed in `templates.py` |
| Water | Explicit H2O at 0.94 g/cm^3 | generated, see below |

All macromolecules have hydrogens, added with `hydride`. The default concentrations are 250 mg/mL of macromolecules in the cytoplasm, 100 mg/mL of protein plus 120 mg/mL of chromatin in the nucleus, and 80 mg/mL of small proteins in the perinuclear space and the vesicles. They are set in `default_config` in `cellscene.py`.

The mid-plane holds the objects that every lamella should contain: a vesicle, a reference ribosome, a 20S proteasome, and a nucleosome. In `cell2000` the middle of the microtubule is also on the mid-plane.

Solutes are placed by random sequential insertion on a 3.5 A occupancy grid, which keeps the heavy atoms of different instances at least about 3.5 A apart.

## Water

We do not tile a simulated water box. The oxygens start on a grid with one molecule per cell, which gives the exact density and suppresses density fluctuations at long wavelengths. Each oxygen is displaced from its cell centre by a sum of four uniform random numbers per axis (up to two cells). A short relaxation (20 steps of damped dynamics under a Stillinger-Weber potential of the mW form) then removes close contacts and builds the first coordination shell. Two hydrogens are added to each oxygen with the correct geometry (0.98 A, 106 degrees) and a random orientation.

The width of the initial displacement matters. With a displacement of one cell, the relaxation pulls each molecule back towards its cell centre and the water keeps 14% of the Bragg amplitude of the 3.17 A seeding grid, which shows up as sharp spots in projection. With the four-cell-wide displacement 0.13% survives. That is below the diffuse scattering of a thin slab, but it has the same phase everywhere and adds coherently through a thick sample.

We therefore also displace every row of the grid as a whole by a random fraction of a cell along its own axis (rows along x, along y, and along z). A row stays an evenly spaced line of sites, which keeps the long-wavelength suppression, and the phase of every grid reflection becomes random from row to row. Measured on 6.5 million molecules, the grid reflections are then at the level of the diffuse scattering and their phase is random along z (`tests/lattice_coherence.py`).

Every random number is a hash of the seed and the molecule index, and the relaxation is local. A chunk can therefore be generated on its own and it joins its neighbours without a seam. The hydrogens are added in a separate step, so the oxygen positions are the same with and without explicit hydrogens.

Water is removed where its oxygen is within 2.15 A of a protein or lipid heavy atom or 1.95 A of a nucleic acid heavy atom, and inside the hydrophobic core of every membrane. We chose these distances so that the displaced water volume matches the partial specific volume of protein (0.73 cm^3/g) and nucleic acid (0.55 cm^3/g).

## Checks

The scene has not been validated beyond these checks.

- Water (`validate_water.py`, `figs/validation_water.png`): density 0.940 g/cm^3, first O-O peak at 2.8 A with height 3.0, 4.0 neighbours within 3.25 A, smallest O-O distance 2.3 A. The pair distribution is close to liquid water and is less ordered than a low-density amorphous network made with ATOMODE (first peak height 4.1, 96% of molecules four-coordinated).
- The structure factor S(q) is 0.03 at q = 0.08 1/A and 0.11 to 0.17 for q between 0.25 and 0.8 1/A. Liquid water is about 0.06 in this range and a Poisson gas is 1.
- Regenerating the molecules near a chunk boundary with a different chunk grid moves them by less than 0.001 A.
- The projection of a 25 nm water layer shows no grid (`tests/water_projection_check.py`, `figs/water_projection_check.png`).
- On 6.5 million molecules and two seeds, the amplitude at the grid reflections was 0.1 to 1.7 times the rms diffuse amplitude in 17 of 18 measurements. One reflection, (1,1,0) for one seed, read 2.9. The second seed showed no consistent phase along z for any reflection.
- In the water of `cell1000` (seed 1, 25 nm at the mid-plane, oxygen positions on a 4096 grid), no grid reflection stands out from the diffuse ring. Before the row offsets the (1,0,0) reflection was 30 times the ring level over the same 25 nm, with a fixed phase.
- `figs/validation_water.png` was made before the changes to the seeding. The pair distribution numbers above are from the current water; its S(q) curve in that figure is lower than the current one.
- A slab of `cell1000` at the mid-plane has a density of 1.01 to 1.02 g/cm^3 and about 0.1 atoms per cubic Angstrom, which is 2.5 million atoms per 25 A of z.

`validate_scene.py` and `stream_benchmark.py` compute the density, composition, overlap, and timing numbers for a scene. They have not been run on the final scenes.

## Using a scene on another machine

The scene code runs on CPU cores only (numpy and numba). It does not use a GPU.

### What it needs

- Python 3.12 with `numpy`, `scipy`, and `numba`. `matplotlib` is needed for the figures only, and `biotite` and `hydride` for rebuilding the templates only. We used numpy 2.5.5, scipy 1.18.1, numba 0.68.1, biotite 2.0.0, and hydride 1.2.3.
- The data folder. Set `ICECORE_DATA` to its location (default `~/data/icecore`); the scene files are in `$ICECORE_DATA/scene/`.

| Folder in `$ICECORE_DATA/scene/` | Size | Needed for |
|---|---|---|
| `templates/` | 20 MB | every scene (molecule templates, lipid conformers, residue tables) |
| `scenes/cell1000/` | 38 MB | the scene: instances, lipids, manifest, actin filaments |
| `scenes/cell2000/` | 72 MB | the same for the larger scene |
| `pdb/`, `lipid/` | 16 MB | rebuilding the templates |
| `ref/` | 9 MB | `validate_water.py` |
| `scenes/<name>/water_seed<k>_<hash>/` | about 7 GB (`cell1000`) or 27 GB (`cell2000`) per seed | optional water cache; the sizes are estimates from the atom counts |

The atom stream itself is never stored. `cell1000` has about 8 x 10^8 atoms over the full 800 nm and `cell2000` about 3 x 10^9.

### The same sample on two machines

- Solutes: copy `templates/` and `scenes/<name>/` (130 MB for both scenes) and do not rebuild. The build uses seeded random numbers, but it accepts or rejects each placement with floating-point arithmetic, and one different decision changes every molecule placed after it. We have not tried a rebuild on Linux. With the copied files the solute atoms are the stored transforms applied to the stored templates, which is the same on both machines up to rounding in the last digit of the float32 positions.
- Water: it is regenerated from the seed. The random numbers are integer hashes and are identical on every machine. On this Mac a chunk is bit for bit identical with 2 and with 7 threads. The relaxation is compiled with numba's `fastmath`, so another processor gives slightly different water. The forward session measured this on a Linux workstation: the exit wave of the 25 nm lamella of `cell1000` (seed 1) made there from its own water has a correlation of 0.99992 with the one made on this Mac, and the difference is 1.3% of the fluctuating part of the wave. This is the same sample for the benchmark, but runs that are subtracted from each other (two water seeds, or a target-only run) must use water made on one machine.
- For water that is identical bit for bit, generate it once with `Scene.load(name, water_cache=True)` and copy the cache folder. Its name contains a hash of the scene and of the water settings, so it is only read if both match.
- Use the same commit of `scene/` on both machines. A change to the water seeding changes every water position.

### Time

Measured on an Apple M3 Max (16 cores, 128 GB), mostly while other jobs were running.

| Step | `cell1000` | `cell2000` |
|---|---|---|
| Build the templates (once) | 23 s | the same templates |
| Build the scene | 74 s | 243 s |
| Stream the solutes, full depth | 22 s (2.1 x 10^8 atoms) | not measured |
| Generate one 12.7 nm chunk of water | 15 to 18 s on a quiet machine, 54 s under load | not measured, expect 4 times longer |
| Water for the full depth (63 chunks) | 25 min, including the projection, with an earlier version of the seeding | not measured, expect 1.5 to 4 h |
| Memory for one chunk during the relaxation | about 4 GB | about 17 GB |

The memory numbers are computed from the array sizes and are not measured. The water of `cell2000` has never been generated over the full depth.

## Limitations

- The water is a fast approximation. Its O-O pair distribution is close to liquid water (first peak at 2.8 A, about 4 neighbours within 3.25 A) and is less ordered than low-density amorphous ice. Its density fluctuations at wavelengths of 8 to 25 A are about twice those of liquid water. The hydrogens have random orientations and do not follow the ice rules, so there is no hydrogen-bond network.
- Water is carved by distance. There are no hydration shells, ions, or small metabolites.
- The membranes are pure POPC with no proteins or cholesterol. Lipid conformers are drawn at random from a library, so neighbouring tails can overlap.
- There are no nuclear pores. The nucleus and the cytoplasm also meet without a membrane across the periodic boundary in x.
- The ribosome is the resolved part of PDB 6QZP (3.2 MDa). The unresolved rRNA expansion segments are missing.
- The soluble proteins are a generic pool placed at random within each compartment. Their identities and copy numbers do not follow a proteome.
- The microtubule is built from rigid copies of one tubulin dimer on an idealised lattice. Along the outside of the bend the dimers are up to 4% further apart than in the straight lattice.
- Chromatin is a random packing of rigid tetranucleosomes and nucleosomes with no connecting DNA between them.
- We do not model beam damage, charging, beam-induced motion, or the damage layers left by focused ion beam milling. The lamella faces are clean cuts.

## Files

| File | Purpose |
|---|---|
| `cellscene.py` | The scene: layout, placement, membranes, water carving, `iter_slabs`, beads |
| `water.py` | The water generator |
| `templates.py` | Builds the hydrogenated templates and residue tables from the PDB files |
| `build_scene.py`, `quicklook.py`, `slide_figure.py` | Build a scene and render quick-look images and the slide overview |
| `validate_water.py`, `validate_scene.py`, `stream_benchmark.py` | Checks and timings |
| `calibrate_carve.py` | Calibration of the water carving distances |
| `analysis.py` | g(r), S(q), and coordination helpers |
| `tests/` | Development scripts |
| `figs/` | `<name>_slide.png` (overview above), `<name>_lamellae.png` (projected mass of the six lamellae), `<name>_side_xz.png` (side views), and the water checks |

Data are kept outside the repository in `$ICECORE_DATA/scene/` (default `~/data/icecore/scene/`): `pdb/` and `lipid/` (downloaded structures), `templates/`, `ref/` (reference water networks), and `scenes/`.
