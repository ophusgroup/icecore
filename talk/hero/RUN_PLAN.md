# Hero run plan (cell2000 thickness sweep), not started

Written 2026-12-13 for the slide "Benchmark: Images of Thicker Lamellae". Nothing here has run. Timings are scaled from measured runs and are estimates.

## What we measured (cell1000, 4096² of 0.244 Å, Mac under load 75 to 250)

Row (c) seed 1 of the benchmark (`forward/runs/cell1000s_rowc/seed1/summary.json`, log `rowc_seed1.log`): 7.9e8 atoms, 3200 slices of 2.5 Å, six nested lamellae, rungs 4 and 5 plus the rung 1-3 accumulators.

| Step | Time |
|---|---|
| Water generation (numba, CPU), from the log: 50 slab steps of about 42 s | about 1800 s |
| Potential (deposit and FFTs) | 573 s |
| Transmission functions (two variants) | 141 s |
| Multislice, 12 waves, 12,600 wave steps | 129 s |
| Rung 1-3 accumulators, binning | 47 s |
| Wall | 2719 s (45 min) |

Water generation is two thirds of the wall time. MPS reported 68.7 GB of driver-allocated memory (a caching figure; the arrays themselves are about 4 GB), and peak host RSS was 11.9 GB. Per-slice GPU costs at 4096² and 8192² come from `forward/runs/slice_cost_F1024.json` (wave step 6.8 and 52.9 ms, transmission 11.6 and 88 ms).

## Jobs

All jobs use row (c), atomic water seed 1, the frozen scene code of the benchmark (cellscene.py `bdaefc153c88`, water.py `b5f615231a9e`), 2.5 Å slices, 300 kV, and lamellae of 25 to 800 nm about z = 4000 Å. `run_hero.py` keeps only rung 5 (`ms_in`, zero-loss, the reference) and skips the rung 1-3 accumulators. Its output folder has the same layout as `run_ladder.py`, so the slides are a re-render: `./make_all.sh <run folder>`.

| Job | Scene and grid | Device memory | This Mac, loaded / free | CUDA workstation (estimate) | Disk |
|---|---|---|---|---|---|
| **H1** hero, full resolution | cell2000, 8192² of 0.244 Å, 3.2e9 atoms | 11 GB on CUDA; on MPS likely over 100 GB of driver allocation, a real risk on the 128 GB Mac | about 3 h / about 1.5 to 2 h | 40 to 60 min (GPU 10 to 15 min, water 25 to 40 min on 32 to 64 cores) | exit waves 3.2 GB, images 1.6 GB, water cache 27 GB |
| **H2** hero, coarse pixels | cell2000, 4096² of 0.488 Å | 3 GB (MPS several times more) | about 2.5 h / about 1.3 h | 30 to 45 min | exit waves 0.8 GB, images 0.4 GB, water cache 27 GB |
| **M** smooth movie | cell1000, 4096² of 0.244 Å, 31 thicknesses 25 to 800 nm (6 per octave, includes the six benchmark ones) | 6 GB (31 waves of 0.13 GB at the mid-plane) | 20 to 30 min (water read from the existing cache) | 5 to 10 min | exit waves 4.2 GB, images 2.1 GB |

How the estimates scale from cell1000: water ×4 (four times the volume), potential ×4 (atoms and FFT area), transmission ×7.6 and multislice ×7.8 at 8192² (slice_cost ratios), halved for one wave variant. The free-machine water time uses the scene session's figure of 16 s per 127 Å chunk of cell1000. CUDA numbers assume an A100, H100 or 48 GB RTX card, 5 to 10 times the M3 Max FFT throughput (memory bandwidth); we have no CUDA measurement in this project.

Commands (on the machine that runs it):

```bash
python talk/hero/run_hero.py --scene cell2000 --scene-root $SNAP2000 --n 8192 --device cuda --tag cell2000_hero        # H1
python talk/hero/run_hero.py --scene cell2000 --scene-root $SNAP2000 --n 4096 --device cuda --tag cell2000_hero_n4096  # H2
python talk/hero/run_hero.py --scene cell1000 --scene-root $SNAP1000 --n 4096 --device mps --tag cell1000_movie \
  --thicknesses 25 28 31.5 35.5 39.5 44.5 50 56 63 70.5 79.5 89 100 112 126 141.5 158.5 178 200 224.5 252 283 317.5 356.5 400 449 504 565.5 635 712.5 800   # M
python talk/hero/run_hero.py ... --dry-run     # checks the inputs and prints memory and disk estimates
```

Then on any machine with the exit waves: `talk/hero/make_all.sh <run folder>`. Rendering 8192² images takes a few minutes on a CPU.

## Inputs the machine needs

1. The repository (`ophusgroup/icecore`, private) at the commit that has `talk/hero/`, for `forward/icefwd`, `forward/scripts/run_ladder.py` and `talk/hero/`.
2. A frozen snapshot of cell2000, made on this Mac with `python forward/scripts/snapshot_scene.py cell2000` (the forward session's script). It copies `scenes/cell2000/` (manifest, instances, actin templates: 72 MB), `templates/` (20 MB) and `code/` (cellscene.py, water.py). The code hashes must match the cell1000 snapshot above, so both scenes have the same water. Copy the folder (about 100 MB) to the machine. Job M uses the existing `scene_snapshots/cell1000_0c86c335` (with its 6.8 GB water cache, which saves the 30 min of water).
3. No water cache exists for cell2000. The run makes it from seed 1 and writes it into the snapshot (27 GB). Keep it if we may rerun cell2000.
4. Python with torch (CUDA build), numpy, scipy and numba. For the figures and movie: matplotlib, Pillow and ffmpeg, or copy the exit waves back here (3.2 GB for H1).
5. Free disk: 40 GB for H1, 30 GB for H2, 7 GB for M.

## Would a cheaper run look the same on a slide?

- The slide shows each 200 nm panel across about 1.6 inches and filters it to 20 Å, so it shows nothing finer than about 8 Å per screen pixel. The question is the accuracy of the physics at coarse pixels, not the display.
- At 0.49 Å pixels the band limit (0.68 1/Å) is still outside the 10 mrad aperture (0.51 1/Å). On the 64 Å stand-in column this pixel gave a transmission error of -5% at 800 nm and image errors near 20 Å of 1.7% to 26% rms from 25 to 800 nm (`forward/README.md`, pixel study). Errors of that size in a random cell texture are not visible in one panel, but they could change how far the vesicle seems to fade.
- The forward session's `coarse_pixel` run (cell1000 at 2048², the same 0.49 Å pixel, due about 19:00) answers this directly. If its 20 Å band error stays below about 10% at every thickness, H2 is enough for the wide view, and the zooms stay on the existing cell1000 run at 0.244 Å.
- H2 saves memory and disk more than time, because water generation dominates both jobs on this Mac. H2 fits this Mac safely; H1 should go to a CUDA machine.
- Job M is the cheapest of the three and gives a smooth movie. The present movie only cuts between the six simulated thicknesses. Job M uses the same water seed and cache as the benchmark, so its six benchmark thicknesses must reproduce `cell1000s_rowc/seed1` to float precision, which checks the run for free.

## Recommendation

Run M on this Mac when the benchmark queue is empty (20 to 30 min). For the wide view, run H1 on a CUDA workstation if one is free; otherwise run H2 here after checking `coarse_pixel`. Both cell2000 jobs need the cell2000 snapshot first.
