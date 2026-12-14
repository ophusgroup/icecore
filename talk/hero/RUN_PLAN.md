# Hero run plan (mallard), done

Updated 2026-12-13 18:20 for the slides "Example Benchmark: Thicker Lamellae" and "Example Benchmark: Thickness Sweep". Target: `mallard.stanford.edu`, one L40S (46 GB) through `$B/submit.sh`, 32 CPU threads, `B=/data/users/cophus/icecore`. Colin released the hold at about 19:50. Queued at 19:52: `hero_m`, `hero_m_render`; at 19:56: `hero_h1`, `hero_h1_render`, behind the forward session's reruns and other talks' jobs (one job at a time, first come, first served; `$B/status.sh` shows the order). Threads: the default 32, by Colin's choice. The connection from the Mac is the control socket `~/.ssh/cm-mallard-b` (opened 19:47 after the Mac crash); `cm-mallard` is dead. Times are estimates scaled from the short measurements below.

## Measured

| What | Where | Result |
|---|---|---|
| CUDA test of `run_hero.py`: cell1000, 25 nm lamella, 4096² of 0.244 Å, rung 5 only, water cached | mallard GPU 3, 17:56 | 23 s wall (about 14 s of setup and compilation), 24.7 million atoms. Per slice: potential 27 ms, transmission 6.4 ms; per wave step 4.6 ms. GPU peak 5.4 GB, host RSS 5.5 GB |
| Same test against the Mac benchmark (`cell1000s_rowc/seed1`, 25 nm) | rendered on mallard with `--bin 2` | contrast correlation 0.99990 (0.99999 after the 20 Å filter), rms difference 1.4% (0.5%), mean intensity equal to 1e-5 |
| Water generation (orchestrator, 17:45) | mallard, 32 threads | about 9 s per 12.7 nm chunk of cell1000 |
| Full benchmark run (row c, all rungs, six lamellae) | Mac under load | 45 min, of which about 30 min is water generation |

For cell2000 we scale by four for atoms per slice and for pixels per slice (8192²), and by 4.4 for the FFT-bound steps. Water scales with the volume (four times cell1000). The scene session estimates about 17 GB of CPU memory per cell2000 water chunk. Nothing at 8192² has run on mallard yet.

## Jobs (in the order to submit)

| Job name | What | GPU memory | Time | Outputs on mallard | Copied back |
|---|---|---|---|---|---|
| `hero_m` | cell1000, 4096², 31 thicknesses 25 to 800 nm (6 per octave, includes the six benchmark ones), rung 5 | about 10 GB | 13 to 15 min: water 9 min (60 uncached chunks), GPU 4 min (3200 slices, 28,510 wave steps) | exit waves 4.2 GB | images, binned by 2: 0.5 GB |
| `hero_m_render` | `render_images.py --bin 2` on `hero_m` | 1 GB | 1 min | | |
| `hero_h1` | cell2000, 8192² of 0.244 Å, six thicknesses, rung 5 | about 25 GB of 46 | about 50 min: water 38 min (63 chunks of about 36 s), GPU 10 min (potential 6 min, transmission 1.5 min, 6300 wave steps 2 min) | exit waves 3.2 GB, water cache 27 GB in the snapshot | images, binned by 2: 0.4 GB |
| `hero_h1_render` | `render_images.py --bin 2` on `hero_h1` | 2 GB | 1 to 2 min | | |

Jobs run one at a time, so each render job starts after its run. Host memory is not a limit (503 GB). Disk on `/data` (3.3 TB free): about 36 GB in all, 27 GB of it the cell2000 water cache. Keep that cache if we may rerun cell2000.

Commands, as they would be passed to `submit.sh` in a bash shell on mallard (after syncing `talk/hero/` to `$B/repo/talk/hero/`):

```bash
B=/data/users/cophus/icecore
export XDG_CACHE_HOME=$B/data/talk/hero/.cache MPLCONFIGDIR=$B/data/talk/hero/.cache/mpl
export ICE_CWD=$B/repo/talk/hero
TH="25 28 31.5 35.5 39.5 44.5 50 56 63 70.5 79.5 89 100 112 126 141.5 158.5 178 200 224.5 252 283 317.5 356.5 400 449 504 565.5 635 712.5 800"
$B/submit.sh hero_m python run_hero.py --scene cell1000 --scene-root $B/data/forward/scene_snapshots/cell1000_0c86c335 \
    --n 4096 --device cuda --tag cell1000_movie --out $B/data/talk/hero/runs/cell1000_movie --thicknesses $TH
$B/submit.sh hero_m_render python render_images.py $B/data/talk/hero/runs/cell1000_movie --device cuda --bin 2 --tag cell1000_movie
$B/submit.sh hero_h1 python run_hero.py --scene cell2000 --scene-root $B/data/forward/scene_snapshots/cell2000_0ff6cc6a \
    --n 8192 --device cuda --tag cell2000_hero --out $B/data/talk/hero/runs/cell2000_hero
$B/submit.sh hero_h1_render python render_images.py $B/data/talk/hero/runs/cell2000_hero --device cuda --bin 2 --tag cell2000_hero
```

These are bash commands on mallard. Then on the Mac:

```bash
rsync -a -e "ssh -o ControlPath=$HOME/.ssh/cm-mallard-b -o BatchMode=yes" cophus@mallard.stanford.edu:/data/users/cophus/icecore/data/talk/hero/cell2000_hero/ ~/data/icecore/talk/hero/cell2000_hero/
SCENE_ROOT=~/data/icecore/scene ./make_all.sh cell2000_hero 50       # figures, movie, pptx (1 to 2 min)
HOLD=0.3 ./make_all.sh cell1000_movie                                # smooth movie from hero_m
```

Figures are made on the Mac, because mallard has no Arial and the deck needs it. On the Mac everything runs on the CPU (`DEVICE=cpu`, the default; `make_all.sh` refuses a GPU device there): the Mac crashed out of memory with three GPU jobs at once. The CUDA output is not bit-identical to the Mac (correlation 0.9999), so `hero_m` must reproduce the six benchmark thicknesses of `cell1000s_rowc/seed1` to that level. That check comes free with the run.

## Inputs that must exist on mallard

1. `talk/hero/` synced to `$B/repo/talk/hero/` (done 18:00; resync after any change). `forward/` there is kept current by the forward-ladder session; `run_hero.py` imports `icefwd` and `scripts/run_ladder.py` read-only.
2. For `hero_m`: the benchmark snapshot `$B/data/forward/scene_snapshots/cell1000_0c86c335` (there). Its water cache holds only the 25 nm chunks so far; the run fills the rest from seed 1.
3. For `hero_h1`: the cell2000 snapshot `$B/data/forward/scene_snapshots/cell2000_0ff6cc6a`, made by the forward-ladder session at 19:53 from the same scene build as cell1000 (instances sha1 0ff6cc6a) and the same scene code (cellscene.py `bdaefc153c88`, water.py `b5f615231a9e`) and templates. It has no water cache; `hero_h1` makes and caches the water for seed 1 inside it. Dry run at 19:56: inputs present, device about 11 GB, host about 51 GB, 3.2 GB of exit waves.
4. The environment `$B/env/icefwd` (torch with CUDA, numpy, scipy, numba): enough, nothing to install. ffmpeg is at `/usr/bin/ffmpeg` but not needed there.

## Would a cheaper run look the same on a slide?

- The slide shows each 200 nm panel across about 1.6 inches, filtered to 20 Å. It cannot show anything finer than about 8 Å per screen pixel, so the question is the accuracy of the physics at coarse pixels, not the display.
- On mallard, water generation (38 min) dominates `hero_h1`, and the GPU part is about 10 min. Coarser pixels for cell2000 (4096² of 0.49 Å) would save about 8 min and add the band-limit error of the pixel study (transmission -5% at 800 nm, 1.7% to 26% near 20 Å on the stand-in column). That is not worth it on mallard, so we recommend full resolution.
- The zooms stay on the existing cell1000 run (0.244 Å, already on the slides). The cell2000 run gives the wide view and its own mid-plane targets.
- `hero_m` is the cheapest job and gives a smooth movie. The present movie only cuts between the six simulated thicknesses.

## Results

- `hero_m`: done 21:47, exit 0, 382 s wall (water already cached by the forward rerun of row c): scene binning 14 s, potential 79 s, transmission 20 s, multislice 114 s; 790 million atoms at 800 nm. `hero_m_render`: done 21:48, 31 images binned by 2.
- `hero_h1`: done 23:37, exit 0, 3500 s wall (most of it water generation for cell2000, cached in the snapshot): scene binning 54 s, potential 354 s, transmission 104 s, multislice 109 s; 3.15 billion atoms at 800 nm. `hero_h1_render`: done 23:38, six images binned by 2, about 5 s each; zero-loss means equal to cell1000 to 1e-4 (0.914 at 25 nm, 0.057 at 800 nm).
- Copied back 2026-12-14 05:25 (connection reopened 05:24): `cell1000_movie` (504 MB) and `cell2000_hero` (387 MB) in `~/data/icecore/talk/hero/`.
- `compare_runs.py cell1000_movie cell1000s_rowc` at 0.488 A pixels: contrast correlation 1.00000 at all six benchmark thicknesses; rms difference 0.01% at 25 nm rising to 0.20% at 800 nm (0.30% after the 20 A filter); mean intensity equal to 1e-4. The mallard run reproduces the Mac benchmark.
- Slides rebuilt 05:26 from `cell1000_movie` (`SCENE_ROOT=~/data/icecore/forward/scene_snapshots/cell1000_0c86c335 HOLD=0.3 ./make_all.sh cell1000_movie`, CPU, 25 s): the sweep and zoom figures are unchanged in content; the movie now steps through all 31 thicknesses (354 frames, 11.8 s) instead of cutting between six.
- The 200 nm field (`cell2000_hero`) is not on the slides: its sweep is in `Talks/2026_CZI_cryoET/hero/cell2000/fig_sweep_cell2000.png` (50 nm scale bar) for Colin to choose. `make_all.sh cell2000_hero 50` (with `SCENE_ROOT=~/data/icecore/scene`, where cell2000 is built) would put it on the slides, but it also moves the zooms and the movie to cell2000, whose movie has only six thicknesses.

## Recommendation

Done: `hero_m` and `hero_m_render` first, then `hero_h1` and `hero_h1_render`, all at the default 32 threads. Expected finish from the queue at 19:56: `hero_m_render` about 22:00, `hero_h1_render` about 23:30.
