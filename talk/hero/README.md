# Hero slides: one lamella imaged through increasing thickness

Slides "Example Benchmark: Thicker Lamellae", "Example Benchmark: Noise on a Ribosome", "Example Benchmark: Noise on a Proteasome", "Example Benchmark: Thickness Sweep" and the backup "Beam Effects: Objective Aperture" (v05 layout after Colin's review of v04: text at the top or beside the figure, one take-home line at the bottom; text follows `talk/deck/CONVENTIONS.md` and `FEEDBACK.md`) in `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_hero_v01.pptx`. Figures and the movie are in `Talks/2026_CZI_cryoET/hero/`.

`HOLD=0.3 ./make_all.sh [RUN] [BAR_NM]` rebuilds everything in under a minute: the movie from `RUN` (default `cell1000_movie`, 31 thicknesses rendered on mallard), the sweep from water seed 1 and the noise grids from water seeds 1 and 2 of `NOISE_RUN` (default `cell1000mip_rowc`). `ONLY=noise ./make_all.sh` redraws the noise grids and the pptx and leaves the sweep and movie files alone. A better run is a re-render, nothing else. Rendering runs on the CPU (`DEVICE=cpu`); the script refuses a GPU device on the Mac.

| Script | Does |
|---|---|
| `render_images.py` | Zero-loss images (rung 5) from the saved exit waves, with `icefwd.optics` as in `forward/icefwd/ladder.py`; `--bin 2` saves block means (for runs on mallard) |
| `target_models.py` | Projected atomic model of each reference target alone (model column and outline of the noise grids) |
| `panels.py`, `common.py` | Binning, Poisson noise (fixed seeds), 20 Å display filter, crops, grey scales |
| `fig_sweep.py` | Full field at six thicknesses: no noise and 3 e/Å² (one tilt); every column labelled with the defocus |
| `fig_targets.py` | Noise grid per target: images with no noise, solvent noise (new water) and solvent + shot noise; residuals against no noise on one diverging scale |
| `fig_zoom.py` | Ribosome and 20S proteasome crops, with `--alone` for the target-only run (v04; not in the piece now) |
| `make_movie.py` | mp4 of the sweep (ffmpeg, libx264) and the still for the slide |
| `build_slides.py` | The pptx piece from a copy of the v02 deck; the movie is not embedded; copies the forward session's `figs/aperture_effect/aperture_backup.png` to `hero/fig_aperture.png` for the aperture slide |
| `compare_runs.py` | Mean intensity, correlation and rms difference of two rendered runs at their shared thicknesses (mallard rerun against the Mac benchmark) |
| `run_hero.py` | Portable driver for the hero runs (`--device`, `--scene-root`, `--out`, `--dry-run`); tested on CUDA on mallard; see `RUN_PLAN.md` |

## Where every panel comes from (v01, 2026-12-13)

- All image panels: `forward/runs/cell1000s_rowc/seed1/exit_waves.npz` (written 17:28), keys `ms_in_0` to `ms_in_5`. Row (c) of the benchmark: atomic water seed 1 (`water_seed1_8571670c`), scene snapshot `cell1000_0c86c335`, 4096² of 0.2441 Å, 2.5 Å slices, 300 kV, 10 mrad aperture, C_s 2.7 mm, 3 µm underfocus at the mid-plane, zero-loss attenuation with a 395 nm inelastic mean free path. Our images agree with the forward session's `images/r5_t*.npy` to 2e-6 rms.
- Noise: Poisson counts at 3 e/Å² (one tilt) drawn from the noise-free intensity binned to 1.95 Å (sweep, movie) or 0.49 Å (zooms). Every panel is filtered with a Gaussian whose transfer is 1/2 at 20 Å. One grey scale per row: ±the 99.5th percentile of |contrast| over the row. The summed tilt-series dose (about 120 e/Å²) is not shown, by Colin's choice; it is in the speaker notes only. Every image panel and the movie carry the defocus ("3 µm underfocus", read from the run's optics; measured from the lamella mid-plane).
- Model column of the zooms: `templates/ribosome_80S.npz` (PDB 6QZP) and `templates/proteasome_20S.npz` (PDB 5LE5) from the same snapshot, placed with the manifest rotation and centre, atomic number summed per 0.5 Å pixel.
- Zero-loss intensity inside the aperture (incident = 1): 0.915, 0.836, 0.699, 0.488, 0.238 and 0.057 for 25, 50, 100, 200, 400 and 800 nm.

## Noise grids (v19, 2026-12-15, bonding-corrected run)

- Source: `forward/runs/cell1000mip_rowc/seed1` and `seed2` (both made on the L40S, same scene snapshot and water caches as `cell1000m_rowc`; proteins identical, waters differ only by the seed), rendered here to `cell1000mip_rowc_s1` and `_s2`. Up to v18 the grids used the isolated-atom run `cell1000m_rowc`.
- Solvent noise as on the noise slide: power of (c_seed1 - c_seed2)/sqrt 2. The residual row shows c_seed2 - c_seed1, twice that power. Solvent over shot noise power of one tilt (1/(3 <I>)) at 25, 50, 100, 200, 400, 800 nm, from `talk/synthesis/error_table.json` (the numbers on the slide): 20 Å band 0.036, 0.067, 0.122, 0.175, 0.186, 0.092. A separate check from the rendered images, averaging over all pixels in the band, gives 0.034, 0.065, 0.118, 0.171, 0.186, 0.092. The isolated-atom run gave 0.196 at 200 nm by the same check.
- Over each target the solvent residual has the same rms as around it (proteasome: ratio 0.92 to 1.08, ribosome 0.95 to 1.03).
- Scales, 99.5th percentile of |contrast| pooled over the 18 image panels and the 12 residual panels: ribosome ±0.48 and ±0.37, proteasome ±0.49 and ±0.36. Shot noise: Poisson counts at 0.49 Å pixels, seed fixed per dose and thickness.
- The sweep (`fig_sweep.png`) comes from the corrected run too, seed 1 (since v19, 2026-12-15). Against the isolated-atom sweep it replaced: filtered contrast correlates 0.998 to 1.000, 5 to 8% lower rms up to 400 nm, same transmitted fractions to the percent (0.915, 0.489, 0.057 at 25, 200, 800 nm). The backup movie is still `cell1000_movie`, isolated atoms (said in its notes); it needs a new 31-thickness run on mallard.
- Cost of one pass, one water arrangement through all six thicknesses (`cost.json`, mallard): 795 and 828 s wall per seed for 790 M atoms at 800 nm; 188 s of it the timed GPU steps on the L40S (binning 14 s, potential 79 s, transmission 37 s, multislice 50 s), the rest making the water on 32 CPU threads. Slides since v07 use forward's "HPC times" table (`forward/README.md`): "14 min per run: 8 min making water (32 CPU threads), 6 min for all five models (one L40S)"; a run is one water arrangement, all five models, every thickness to 800 nm; the aperture slide quotes 6 min on one L40S with the water already made. The thickness sweep (`hero_m`, 31 thicknesses, water read from disk): 382 s wall, 227 s of timed GPU steps.
- v06 wording (deck-wide rules, 2026-12-14): band names as on the scoring slide ("20 Å shape band"); "of one tilt" after every "shot noise", in the figures too; the field is "100 nm"; one take-home line, Wingdings square bullet, not bold, left-aligned. Aperture (from the orchestrator's literature check and forward's re-imaging, `forward/README.md`, "Objective aperture"): slide 1 says "10 mrad objective aperture (70 µm on a Krios); cryoET mostly uses 70 or 100 µm", the display filter moved into the sweep figure's header; slide 5 is the backup "Beam Effects: Objective Aperture" with forward's six-panel figure. Sources in the notes: `talk/deck/LITERATURE.md`, "Objective aperture in practice".

## Findings

- The vesicle on the mid-plane is sharp at 25 nm and fades out by 200 nm, even without noise (dropped from the slide by Colin: a single projection says little about tomography). The nuclear envelope crosses every slice, so it gets stronger with thickness.
- Neither reference target stands out from its neighbors in one projection, even at 25 nm, in this cytoplasm (250 mg/mL). Both are clear in the projected potential at 25 nm. At 3 µm underfocus the transfer is below 0.2 for features larger than 100 Å. 5 µm underfocus looked the same (tested, not kept).

## Runs on mallard

`RUN_PLAN.md` lists the jobs and their `submit.sh` commands. Runs and images stay under `/data/users/cophus/icecore/data/talk/hero/` there; only the binned images come back to `~/data/icecore/talk/hero/<tag>/`, and `make_all.sh <tag>` builds the figures here (mallard has no Arial). A 25 nm CUDA test matches the Mac benchmark to a correlation of 0.99990.
