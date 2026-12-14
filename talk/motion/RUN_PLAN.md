# Run plan: atom-level motion against an image-level envelope (on hold)

Status 2026-12-13: not run. Waiting for Colin to choose the machine. Everything below was tested on a 64 Å test box on a CPU (`frames.py --scene tiny`, 21 states in 6 s).

## What the run answers

For one 100 nm lamella of `cell1000`, we compare the dose-fractionated image computed from moved atoms (one exit wave per frame) with the static image times the damage envelope of Grant and Grigorieff (2015). We split the difference by term (damage of the solutes, motion of the water, bending of the lamella, charging) and report it as N_max = P_noise / P_err (counting noise of one tilt over error power) in the bands near 20 Å and 4 Å, the noise session's definition.

## Jobs

Each job is one pass through the scene with five motion models carried at once (`--motion damage,water,bend,charge,all`), 8 frames each, plus the static lamella: 41 exit waves per pass.

| Job | Dose before this tilt | Tilt dose | Frames | States | Output |
|---|---|---|---|---|---|
| A, first tilt | 0 e/Å² | 3 e/Å² | 8 | 41 | `~/data/icecore/talk/motion/cell1000_t1000_first/` |
| B, late tilt | 60 e/Å² | 3 e/Å² | 8 | 41 | `~/data/icecore/talk/motion/cell1000_t1000_late/` |

Grid: 4096² pixels over 1000 Å (0.2441 Å), 2.5 Å slices, 300 kV, multislice with the band-limit absorptive term and zero-loss attenuation (rung 5 of `forward/`), 100 nm about the mid-plane z = 4000 Å, water seed 1. The motion magnitudes are the defaults in `frames.py:motion_preset` and are set from `magnitudes.md` before the run.

## Memory

- Device: 41 waves of 4096² complex64 (128 MiB each) is 5.2 GiB, plus about 3 GiB for the slice builder and FFT buffers. About 9 GiB in all.
- Host: one 50 Å slab holds about 5 million atoms; the walk of one model for 8 frames is 1 GB (float64). About 4 GB peak.
- Disk: `frames.npz` is 5.2 GiB per job.

## Time

Per state (one potential build, transmission and wave step for 400 slices, about 1.0e8 atoms):

| Machine | Per state | Source |
|---|---|---|
| This Mac (M3 Max), loaded as on 13 December | about 85 s | `forward/runs/cell1000s_rowc/seed1/summary.json`: 573 s potential, 141 s transmission, 129 s multislice for the 800 nm pass, scaled to 100 nm and one wave |
| This Mac, free | about 13 s | `forward/runs/slice_cost_F1024.json`, 0.25 Å pixels: 15 ms potential, 11.6 ms transmission, 6.8 ms wave step per slice of 247,000 atoms |
| Linux GPU workstation | not measured | expected no slower than the free Mac |

Displacing the atoms costs 22 ns per atom and frame (numba, measured on the loaded Mac), about 2 s per frame. Streaming the 100 nm of scene once takes about 4 minutes when the water cache exists (one eighth of the 1830 s of streaming in the row (c) pass).

| Job | Loaded Mac | Free Mac |
|---|---|---|
| A or B | about 1 hour | about 13 minutes |
| A and B | about 2 hours | about 26 minutes |

Analysis (`compare.py`, 41 images of 4096² on the CPU) takes a few minutes.

## Inputs on the machine that runs it

- The repository at the current commit: `scene/`, `forward/` (package `icefwd`) and `talk/motion/`.
- The frozen scene: `~/data/icecore/forward/scene_snapshots/cell1000_0c86c335/` with `code/`, `templates/` (20 MB), `scenes/cell1000/instances.npz`, `manifest.json` and the actin templates (40 MB in all), and `snapshot.json`.
- The water of seed 1 for z = 3500 to 4500 Å: the chunk files `scenes/cell1000/water_seed1_8571670c/chunk_+0027.npy` to `chunk_+0035.npy` (9 files of 110 MB, about 1.0 GB). Without them the scene generates the water (about 2.4e7 molecules, a few minutes on 16 free cores), with the same result.
- Python with torch (CUDA or MPS), numpy, scipy and numba. numba is already needed by the scene code.
- Set `ICECORE_DATA` if the data root is not `~/data/icecore`.

## Commands

```bash
cd ~/repos/icecore/talk/motion
SNAP=$ICECORE_DATA/forward/scene_snapshots/cell1000_0c86c335
python test_motion.py && python test_motion.py --numba
python frames.py --scene cell1000 --scene-root $SNAP --device cuda --n 4096 --thickness 1000 \
    --frames 8 --dose-per-tilt 3 --dose-before 0 --motion damage,water,bend,charge,all \
    --charge <from magnitudes.md> --out $ICECORE_DATA/talk/motion/cell1000_t1000_first
python frames.py ... --dose-before 60 ... --out $ICECORE_DATA/talk/motion/cell1000_t1000_late
python compare.py $ICECORE_DATA/talk/motion/cell1000_t1000_first
python compare.py $ICECORE_DATA/talk/motion/cell1000_t1000_late
```

On this Mac use `--device mps`, with `PYTHONPATH` set as for the forward runs (abTEM venv site-packages for numba).

## Known approximations

- An atom whose moved z leaves its 50 Å slab stays in the nearest slice of that slab. The random motion is a few Å, so this affects a few atoms at slab faces.
- Hydrogens move independently of the heavy atom they belong to (the stream has no molecule identity).
- The bending field is not periodic across the 1000 Å field. Leave out a margin when the tilt or curvature terms are large.
- Charging is a phase at the mid-plane only. The ice's dielectric response and image charges are left out; both reduce it.
