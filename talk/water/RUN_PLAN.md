# Run plan: water slides (heavy runs, on hold until Colin says go)

## Target: mallard (Linux, L40S 46 GB), as one queued job

Tested on mallard at 17:56 on 13 Dec through `run.sh` (GPU 3, 32 threads, a 50 nm version of job 1, 128 Å box): it runs on CUDA and gives the same transmission as the Mac (0.9797 at 25 nm). Measured there: water generation about 4 × 10⁵ molecules/s, multislice 2.7 ms per slice (explicit) and 1.8 ms (surrogate) at 512².

```bash
B=/data/users/cophus/icecore
rsync -a -e "ssh -o ControlPath=$HOME/.ssh/cm-mallard-b -o BatchMode=yes" ~/repos/icecore/talk/water/ cophus@mallard.stanford.edu:$B/repo/talk/water/
# job 1, about 20 to 25 min, under 4 GB GPU memory, about 10 GB host memory, 20 GB disk in $B/data/talk/water
ICE_CWD=$B/repo/talk/water $B/submit.sh water_surrogate_800nm bash run_full_water.sh
# afterwards, copy back the small result files and make the figure on the Mac
rsync -a -e "ssh -o ControlPath=$HOME/.ssh/cm-mallard-b -o BatchMode=yes" cophus@mallard.stanford.edu:$B/data/talk/water/surrogate/ ~/data/icecore/talk/water/surrogate/
python fig_surrogate.py --L 512 --n 2048 --thick 250 500 1000 2000 4000 8000      # writes fig_surrogate_L512.png
```

Estimate for job 1 on mallard: 3 boxes (6.6 × 10⁷ molecules per 800 nm box, about 3 min each), calibration at 2048² (about 2 min, CPU statistics), explicit runs at 2048² and 3200 slices (about 2 min each, scaled from 512²), 4 surrogate runs (about 1 min each). The water boxes (2.4 GB each) stay on mallard.

Order (13 Dec, after the Mac crashed from three GPU jobs at once): the forward session reruns the lost benchmark runs on mallard first, through the same queue. Water jobs wait for Colin's go. No water GPU job on the Mac while the forward runs are going. Connection: control socket `cm-mallard-b` (the old `cm-mallard` is dead).

Job 2 (below) needs a sample class in `forward/` first. On mallard its memory must fit in 46 GB per GPU: row (c) peaked at 69 GB on the Mac with six nested lamellae, so the forward session would need to split the lamellae over two runs or reduce what it keeps on the device.

Everything on the slides so far comes from saved forward runs and from short tests on a 128 Å box (each under a minute). The runs below would make the surrogate result a full-thickness result. None of them has been started.

Timings come from the forward session's measurements on the M3 Max (`runs/slice_cost_F1024.json`, `runs/cell1000s_rowc/seed1/summary.json`) and from the scene README (water generation about 3 × 10⁵ molecules/s on free cores). They are estimates.

## 1. Pure water through 800 nm (cheap; can run anywhere)

Question: does the Gaussian surrogate with neighbour correlation still give the solvent noise, transmission and exit-wave statistics of explicit water at 400 and 800 nm, and in the 20 Å band with enough samples?

| Job | Grid | Content | Time (GPU) | Memory |
|---|---|---|---|---|
| Water boxes, seeds 2 (100 nm), 3, 4 (800 nm) | 512 × 512 Å | 6.6 × 10⁷ molecules per 800 nm box | about 4 min per box at 3 × 10⁵ molecules/s (CPU, numba) | 2.4 GB host per box |
| Calibration (seed 2) | 2048² of 0.25 Å, 2.5 Å slices | slice statistics | under 1 min | under 2 GB |
| Explicit multislice, seeds 3 and 4 | 2048², 3200 slices | exit-wave statistics at 25 to 800 nm | about 45 s each (13 ms per slice at 2048² on MPS) | under 2 GB device, 3 GB host |
| Surrogate multislice, seeds 11 and 12, with and without `--rho` | 2048², 3200 slices | same | about 20 s each | under 1 GB |

Total: about 15 minutes on one GPU. On CPU only, the multislice at 2048² is about 1 s per slice, so about 1 hour per run.

```bash
# scene environment (numpy, numba) for the water boxes
SCENE_PY=~/data/icecore/env/scene/bin/python
CODE=<path to scene_snapshots/cell1000_0c86c335/code>        # frozen water.py of the benchmark
for s in 3 4; do $SCENE_PY make_water_box.py --code $CODE --L 512 --thick 8000 --seed $s --out <data>/boxes; done
$SCENE_PY make_water_box.py --code $CODE --L 512 --thick 1000 --seed 2 --out <data>/boxes
# torch environment for the multislice (icefwd from ../../forward, read-only)
PY=<python with torch, numpy, scipy>
T="250 500 1000 2000 4000 8000"
$PY surrogate_test.py calibrate --box <data>/boxes/water_L512_s2.npz --n 2048 --device cuda --out <data>/surrogate
$PY surrogate_test.py explicit  --box <data>/boxes/water_L512_s3.npz --n 2048 --thick $T --device cuda --out <data>/surrogate
$PY surrogate_test.py explicit  --box <data>/boxes/water_L512_s4.npz --n 2048 --thick $T --device cuda --out <data>/surrogate
for s in 11 12; do
  $PY surrogate_test.py surrogate --calib <data>/surrogate/calib_water_L512_s2_n2048_dz2.5.npz --n 2048 --thick $T --seed $s --rho --device cuda --out <data>/surrogate
  $PY surrogate_test.py surrogate --calib <data>/surrogate/calib_water_L512_s2_n2048_dz2.5.npz --n 2048 --thick $T --seed $s --device cuda --out <data>/surrogate
done
$PY surrogate_test.py continuum --calib <data>/surrogate/calib_water_L512_s2_n2048_dz2.5.npz --n 2048 --thick $T --out <data>/surrogate
```

`fig_surrogate.py` reads the 128 Å file names; the file names for 512 Å differ by `L512` and `n2048` (one edit).

Inputs needed on the machine: this folder, `forward/icefwd` (imported read-only), the frozen scene code folder (`water.py`), Python with numba (boxes) and with torch, numpy, scipy (multislice). No scene data.

## 2. Surrogate water inside the benchmark (needs code in `forward/`)

Question: with atomic solutes, a shell of explicit water of width w around every solute, and the Gaussian field everywhere else in the solvent, how close is the image to row (c) at 25 to 800 nm? This is the validation the slide asks for.

- New sample class, like `ContinuumWaterScene` (row b): explicit water within w of a solute heavy atom (w = 3 and 6 Å), the seeded field elsewhere, masked by the same solvent region. This belongs in `forward/` and is for the forward session to write (or for me, if that session agrees).
- Runs: `cell1000`, 4096² of 0.2441 Å, 2.5 Å slices, seed 1, the six nested lamellae, for each w. Compare with row (c) seeds 1 and 2 using `continuum_error.py` (same split into solvent noise and contrast error).
- Cost per run: about the same as row (b) or (c), about 45 min wall on the loaded M3 Max (row c seed 1: 2719 s). Peak memory as run on MPS: 69 GB device (row c), 99 GB (row b, mask raster), so a Linux GPU needs about 80 GB or a smaller batch of nested lamellae.
- Inputs: the frozen scene snapshot `scene_snapshots/cell1000_0c86c335` (instances and code) and its water cache for seed 1 (about 7 GB), or time to regenerate it.
- The scene's water generator makes all the water and then carves, so this run tests accuracy, not the cost saving. Making only the shell water would need a change in `scene/water.py` (scene session).

## 3. No compute needed

- Row (c) seed 2 (running now in the forward session): `python continuum_error.py` then `python fig_continuum.py` switches the slide 1 split to the two-seed estimate (solvent noise and contrast error measured directly).
- Forward cost table (`cost_benchmark.py`, due tonight): replace the per-slice times in `build_slides.py` (`COST`).
