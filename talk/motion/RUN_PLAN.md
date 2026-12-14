# Run plan: atom-level motion against an image-level envelope

Status 2026-12-14 00:50: both jobs ran on mallard after Colin released the hold (motion_first done 21:24, motion_late 21:40, exit 0), with `compare.py` already on the 20, 7 and 3 Å bands. The results are not copied back yet: the mallard connection closed. The first-tilt numbers for damage, water and charging were read from the end of the job log and are in `~/data/icecore/talk/motion/mallard/cell1000_t1000_first_log/compare.json`; tilt 2 and 10 mrad and "all" are only in the full `compare.json` on mallard (copy command below). `motion_late` is not usable for damage: the random walk restarts at the start of its tilt, so its atoms carry one tilt of damage while the envelope carries the 60 e/Å² before it. A correct later tilt needs the walk run over the earlier dose first, in steps small enough for the jump process (at most two jumps per step), and a rerun.

## What the run answers

For one 100 nm lamella of `cell1000`, we compare the dose-fractionated image computed from moved atoms (one exit wave per frame) with the static image times the damage envelope of Grant and Grigorieff (2015). We split the difference by term (damage of the solutes, motion of the water, bending of the lamella, charging) and report it as N_max = P_noise / P_err (counting noise of one tilt over error power) in the bands near 20 Å and 4 Å, the noise session's definition.

## Target machine

mallard (`mallard.stanford.edu`), through `$B/submit.sh` with `B=/data/users/cophus/icecore`: one free NVIDIA L40S (46 GB), 32 CPU threads, low priority, one job at a time. Colin has not released the hold yet. Nothing below has been submitted.

## Jobs

| Job (`submit.sh` name) | Dose before this tilt | Motion models in the pass | States | Expected time | GPU memory |
|---|---|---|---|---|---|
| `motion_first` | 0 e/Å² (first tilt) | damage, water, bend2, bend10, charge, all | 1 + 6 × 10 = 61 | about 23 min | about 11 GB |
| `motion_late` | 60 e/Å² (about tilt 21 of 41) | damage, water, random, charge | 1 + 4 × 10 = 41 | about 16 min | about 9 GB |

Both: `cell1000`, 100 nm about the mid-plane (z = 3500 to 4500 Å), 4096² pixels over 1000 Å (0.2441 Å), 2.5 Å slices, 300 kV, rung 5 of `forward/` (band-limit absorptive term and zero-loss attenuation), water seed 1, 3 e/Å² per tilt in 10 frames (10 frames per tilt as in Tuijtel et al. 2024). The models are the presets in `frames.py:motion_preset`, with the magnitudes and sources in `magnitudes.md`:

- damage: proteins jump so that their mean amplitude follows the critical exposure of Grant and Grigorieff (2015).
- water: 0.37 Å² per e/Å² per axis (McMullan et al. 2015).
- bend2, bend10: the plate tilts by 2 or 10 mrad and drifts 10 Å, mostly in the first 2 e/Å² of the tilt. This is our estimate from domes of 10 to 50 Å in 2 µm holes (Naydenova et al. 2020); no measurement exists for lamellae.
- charge: the parabolic phase of 9e-6 e/Å² net charge, the lens of f = 60 mm measured by Russo and Henderson (2018), constant over the tilt.
- all: damage, water, bend10 and charge.

The late tilt has no bending, since the dome forms in the first few e/Å² (Naydenova et al. 2020; Russo and Passmore 2014).

## Commands (as they would be passed to `submit.sh`)

```bash
B=/data/users/cophus/icecore
SNAP=$B/data/forward/scene_snapshots/cell1000_0c86c335
ICE_CWD=$B/repo/talk/motion $B/submit.sh motion_first bash -c "python frames.py --scene cell1000 --scene-root $SNAP --device cuda:0 --n 4096 --thickness 1000 --frames 10 --dose-per-tilt 3 --dose-before 0 --motion damage,water,bend2,bend10,charge,all --out $B/data/talk/motion/cell1000_t1000_first && python compare.py $B/data/talk/motion/cell1000_t1000_first"
ICE_CWD=$B/repo/talk/motion $B/submit.sh motion_late bash -c "python frames.py --scene cell1000 --scene-root $SNAP --device cuda:0 --n 4096 --thickness 1000 --frames 10 --dose-per-tilt 3 --dose-before 60 --motion damage,water,random,charge --out $B/data/talk/motion/cell1000_t1000_late && python compare.py $B/data/talk/motion/cell1000_t1000_late"
```

Then copy back only the small outputs (the exit waves stay on mallard):

```bash
rsync -a -e "ssh -o ControlPath=$HOME/.ssh/cm-mallard-b -o BatchMode=yes" --include '*/' --include 'summary.json' --include 'compare.json' --include 'images.npz' --exclude '*' cophus@mallard.stanford.edu:/data/users/cophus/icecore/data/talk/motion/ ~/data/icecore/talk/motion/mallard/
```

## Time and memory

Measured on mallard at 17:53 with `run.sh` (one L40S, 32 threads), `frames.py` on 50 Å of `cell1000` at 4096², 3 states: per slice and state 0.031 s for the potential, 0.0065 s for the transmission and 0.0040 s for the wave step; moving and sorting the atoms 43 ns per atom and state on the CPU. For 100 nm (400 slices, 9.9e7 atoms) that is about 21 s per state. The water is generated at about 9 s per 127 Å chunk (orchestrator's measurement), 9 chunks for 100 nm, so streaming the scene once takes about 1.5 minutes.

- `motion_first`: 61 × 21 s + 1.5 min ≈ 23 min, plus about 5 min for `compare.py`.
- `motion_late`: 41 × 21 s + 1.5 min ≈ 16 min, plus about 4 min.
- GPU: one wave of 4096² complex64 is 128 MiB; 61 waves are 7.6 GiB, plus about 3 GiB for the slice builder and FFT buffers.
- Host: about 4 GB while running; the exit waves (7.6 GiB and 5.1 GiB) are held in memory once at the end and written to `frames.npz` on mallard.
- Copied back: `compare.json`, `summary.json` and `images.npz` (contrast images, about 0.9 GB per job).

The same jobs on this Mac would take about 1.1 to 1.5 hours each at the load of 13 December.

## Inputs (already on mallard)

- `$B/repo/talk/motion` (synced from the Mac with rsync, no `--delete`), `$B/repo/forward` and `$B/repo/scene` (kept current by the forward session).
- `$B/data/forward/scene_snapshots/cell1000_0c86c335` (frozen scene and code). The water of seed 1 is generated on first use and cached there.
- `$B/env/icefwd` (torch with CUDA, numpy, scipy, numba). No new packages.

## Tested on mallard

- `test_motion.py` and `test_motion.py --numba`: all pass (numba walk 4 ns per atom and frame).
- `frames.py --scene tiny` on CUDA: 21 states in 2 s; `compare.py` gives the same numbers as on the Mac to the third digit.
- 18:04, after the last sync: `frames.py --scene tiny --frames 10` with all six presets of the jobs below (61 states) and `compare.py` on CUDA: 4.3 s for the frames, 16 s in all. Pipeline test only; the test box numbers are not results.
- `frames.py --scene cell1000 --no-water-cache`, 50 Å at 4096², 3 states: 11.5 s wall, of which 8.2 s is water generation.

## Known approximations

- An atom whose moved z leaves its 50 Å slab stays in the nearest slice of that slab. The random motion is a few Å, so this affects a few atoms at slab faces.
- Hydrogens move independently of the heavy atom they belong to (the stream has no molecule identity).
- The bending field is not periodic across the 1000 Å field. Leave out a margin when the tilt or curvature terms are large.
- Charging is a phase at the mid-plane only. The ice's dielectric response and image charges are left out; both reduce it.
