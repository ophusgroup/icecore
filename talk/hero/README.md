# Hero slides: one lamella imaged through increasing thickness

Slides "Example Benchmark: Thicker Lamellae", "Example Benchmark: Mid-Plane Targets" and "Example Benchmark: Thickness Sweep" (titles after Colin's review of v03; text follows `talk/deck/CONVENTIONS.md` and `FEEDBACK.md`) in `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_hero_v01.pptx`. Figures and the movie are in `Talks/2026_CZI_cryoET/hero/`.

`./make_all.sh [RUN] [BAR_NM]` rebuilds everything from one forward run folder (default `cell1000s_rowc`) in about one minute. A better run is a re-render, nothing else. Rendering runs on the CPU (`DEVICE=cpu`); the script refuses a GPU device on the Mac. The "alone in ice" row comes from `<RUN>/target_seed1`, or from `TARGET_RUN=<run> TARGET_SEED=<seed>` when the target-only run lives elsewhere.

| Script | Does |
|---|---|
| `render_images.py` | Zero-loss images (rung 5) from the saved exit waves, with `icefwd.optics` as in `forward/icefwd/ladder.py`; `--bin 2` saves block means (for runs on mallard) |
| `target_models.py` | Projected atomic model of each reference target alone (guide outline for the zooms) |
| `panels.py`, `common.py` | Binning, Poisson noise (fixed seeds), 20 Å display filter, crops, grey scales |
| `fig_sweep.py` | Full field at six thicknesses: no noise and 3 e/Å² (one tilt); every column labelled with the defocus |
| `fig_zoom.py` | Ribosome and 20S proteasome crops, with `--alone` for the target-only run |
| `make_movie.py` | mp4 of the sweep (ffmpeg, libx264) and the still for the slide |
| `build_slides.py` | The pptx piece from a copy of the v02 deck; the movie is not embedded |
| `compare_runs.py` | Mean intensity, correlation and rms difference of two rendered runs at their shared thicknesses (mallard rerun against the Mac benchmark) |
| `run_hero.py` | Portable driver for the hero runs (`--device`, `--scene-root`, `--out`, `--dry-run`); tested on CUDA on mallard; see `RUN_PLAN.md` |

## Where every panel comes from (v01, 2026-12-13)

- All image panels: `forward/runs/cell1000s_rowc/seed1/exit_waves.npz` (written 17:28), keys `ms_in_0` to `ms_in_5`. Row (c) of the benchmark: atomic water seed 1 (`water_seed1_8571670c`), scene snapshot `cell1000_0c86c335`, 4096² of 0.2441 Å, 2.5 Å slices, 300 kV, 10 mrad aperture, C_s 2.7 mm, 3 µm underfocus at the mid-plane, zero-loss attenuation with a 395 nm inelastic mean free path. Our images agree with the forward session's `images/r5_t*.npy` to 2e-6 rms.
- Noise: Poisson counts at 3 e/Å² (one tilt) drawn from the noise-free intensity binned to 1.95 Å (sweep, movie) or 0.49 Å (zooms). Every panel is filtered with a Gaussian whose transfer is 1/2 at 20 Å. One grey scale per row: ±the 99.5th percentile of |contrast| over the row. The summed tilt-series dose (about 120 e/Å²) is not shown, by Colin's choice; it is in the speaker notes only. Every image panel and the movie carry the defocus ("3 µm underfocus", read from the run's optics; measured from the lamella mid-plane).
- Model column of the zooms: `templates/ribosome_80S.npz` (PDB 6QZP) and `templates/proteasome_20S.npz` (PDB 5LE5) from the same snapshot, placed with the manifest rotation and centre, atomic number summed per 0.5 Å pixel.
- Zero-loss intensity inside the aperture (incident = 1): 0.915, 0.836, 0.699, 0.488, 0.238 and 0.057 for 25, 50, 100, 200, 400 and 800 nm.

## Findings

- The vesicle on the mid-plane is sharp at 25 nm and fades out by 200 nm, even without noise (dropped from the slide by Colin: a single projection says little about tomography). The nuclear envelope crosses every slice, so it gets stronger with thickness.
- Neither reference target stands out from its neighbors in one projection, even at 25 nm, in this cytoplasm (250 mg/mL). Both are clear in the projected potential at 25 nm. At 3 µm underfocus the transfer is below 0.2 for features larger than 100 Å. 5 µm underfocus looked the same (tested, not kept).

## Runs on mallard

`RUN_PLAN.md` lists the jobs and their `submit.sh` commands. Runs and images stay under `/data/users/cophus/icecore/data/talk/hero/` there; only the binned images come back to `~/data/icecore/talk/hero/<tag>/`, and `make_all.sh <tag>` builds the figures here (mallard has no Arial). A 25 nm CUDA test matches the Mac benchmark to a correlation of 0.99990.
