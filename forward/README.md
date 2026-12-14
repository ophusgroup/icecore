# forward

This folder simulates transmission electron microscopy (TEM) images of the lamellae cut from the atomic cell model in `../scene`. We use it to fill a benchmark grid: for each way of representing the sample and each imaging model, we find the largest lamella thickness at which the image error stays acceptable, and what that simulation costs. All simulations are at 300 kV. Errors are measured relative to our most complete model, never relative to experiment.

## The benchmark grid

The columns of the grid are imaging models, from cheap to accurate:

| Column | Model | What it leaves out |
|---|---|---|
| Weak phase projection (rung 1) | I = 1 + 2σV ⊗ sin χ, from the projected potential | Multiple scattering, depth of field, amplitude loss |
| Strong phase projection (rung 2) | exp(iσV − A/2) of the projected potential, then the CTF | Depth of field (all scattering happens in one plane) |
| Single scattering with a CTF per slab (rung 3) | I = 1 + 2σ Σ_s V_s ⊗ sin(χ + πλq²(z_mid − z_s)) | Multiple scattering, amplitude loss |
| Multislice (rung 4) | 2.5 Å slices, band-limit absorptive term | Inelastic scattering |
| Multislice with inelastic attenuation (rung 5) | Rung 4 plus a zero-loss absorptive term | Energy-loss electrons (a perfect energy filter removes them) |

Rung 3 is not one of the columns in Colin's grid. We keep it because it sits between the projection models and multislice: it has the correct depth of field but no multiple scattering.

The rows are representations of the sample:

| Row | Sample | Status |
|---|---|---|
| (a) | Coarse-grained structures | Waiting for the residue-level bead export from the scene |
| (b) | Atomic proteins, continuum water | Done (`ContinuumWaterScene`) |
| (c) | Atomic proteins, atomic water | Done (`RealScene`); this row holds the reference |
| (d) | Atomic motion from damage and charging | Not part of this pass |

The reference is rung 5 of row (c): multislice with atomic water and the zero-loss attenuation. For every other cell we compute the contrast image (c = I/⟨I⟩ − 1) at each thickness, subtract the reference contrast, and average the power spectrum of the difference over a resolution band. We use a band near 20 Å (16–25 Å, typical cryoET resolution) and a band near 4 Å (3.2–5 Å, subtomogram averaging). A cell is acceptable while this error power stays below the shot-noise power at the dose per tilt, 1/(D⟨I_zlp⟩) with D = 3 e/Å² by default. The largest acceptable thickness, t_max, is interpolated on a log scale between the simulated thicknesses of 25, 50, 100, 200, 400, and 800 nm. The dose that sets the noise floor is a parameter, and `figs/grid/tmax_vs_dose_row*.png` shows t_max for every dose from one tilt to a full tilt series and beyond.

## Sample representations

**Row (c), atomic water.** `icefwd/realscene.py` streams `cellscene.Scene.iter_slabs` from the scene session, one 50 Å slab at a time, for one water seed. The scene code is imported read-only. A second water seed with the same solutes gives the solvent noise. `TargetOnlyScene` keeps only the reference target (the 20S proteasome on the mid-plane) and fills the rest of the volume with the same bulk water, carved only around the target. The difference between the full scene and the target-only scene cancels the water exactly and leaves the rest of the cell, which we report as rest-of-cell noise.

**Row (b), continuum water.** `ContinuumWaterScene` streams the solutes only and adds a uniform water density inside the solvent region. The solvent region is where the scene would allow a water oxygen: farther than the carve radius from every solute heavy atom and outside the hydrophobic cores of the membranes. We rasterize it on the simulation grid on planes 0.5 Å apart and average over each slice. The water potential is this density convolved with the orientation-averaged potential of one molecule, v_O(q) + 2 v_H(q) sinc(2πq r_OH), and it carries the same band-limit and inelastic absorption as atomic water. On a 50 Å slab through the mid-plane, the continuum water fraction (0.756) and the mean potential agree with the atomic water to 0.2%.

**Row (a), coarse-grained.** Not done yet. The plan is one bead per residue, nucleotide, or lipid, each a Gaussian that carries the summed scattering factor of its atoms, in continuum water.

**Scene snapshot.** The scene layout was still changing during this work, so `scripts/snapshot_scene.py` copies the scene files into `$ICECORE_DATA/forward/scene_snapshots/`, and every run of one benchmark reads the same copy (`--scene-root`).

## Numerics

- **Potential engine** (`icefwd/potential.py`). Atoms of one slice are spread onto the grid with a cubic B-spline (16 adds per atom). Each species then gets one real FFT, which we multiply by the Kirkland projected scattering factor divided by the B-spline transfer function. The cost per slice is one FFT per species present plus 16 adds per atom. On a 4096² grid the deposit runs at about 16 million atoms/s on the Apple GPU (MPS).
- **Projection.** Each atom sits wholly in the slice that holds its center (infinite projection, as in abTEM). The potential is band-limited to 2/3 of Nyquist.
- **Band-limit absorptive term.** A band-limited multislice cannot scatter beyond its band limit, so on a coarse grid it lets too many electrons through the objective aperture. We give each atom an imaginary potential a(r) = σ²[v(r)² − v_bl(r)²], whose integral is the elastic cross-section beyond the band limit.
- **Absorbed-electron add-back.** When the band limit lies inside the objective aperture (pixels coarser than about 0.65 Å at 10 mrad), some of the removed electrons would have reached the detector. With `loss_bin_A` set, the multislice records the intensity each slice removes, binned in depth. Image formation then adds the fraction that passes the aperture back as an incoherent background, blurred by r(q) = λq(C_s λ²q² − Δf + d), where d is the height of the bin above the mid-plane. Removed electrons do not scatter again coherently in this model.
- **Pixel 0.244 Å, slice 2.5 Å.** The benchmark uses 4096² pixels over 1000 Å (4096² FFTs run 3× faster than 4000² on MPS). Slices of 2.5 Å divide 125 Å, so every lamella face is a slice boundary.
- **Nested lamellae in one pass.** One pass from the top of the 800 nm lamella builds each slice once. Rungs 1 to 3 accumulate per shell, and the shells are summed into lamellae at the end. Rungs 4 and 5 carry one wave per lamella, each launched at its own top face. A golden test checks that this gives the same images as one run per lamella.
- **Optics** (`icefwd/optics.py`). Cs 2.7 mm, 3 µm underfocus at the mid-plane, a 10 mrad objective aperture, and coherent illumination. Focal spread and illumination angle are parameters that are off by default.

## Sample potential studies

**Pixel size and the absorptive term** (`scripts/pixel_study.py`, `figs/pixel_study_*.png`). A 64 × 64 Å column of water with ubiquitin at the mid-plane, compared with 0.05 Å pixels:

| Pixel (Å) | Transmission at 800 nm, no term | Transmission at 800 nm, with term | Image error, with term, 25 to 800 nm | Seconds per slice, 1024 Å field |
|---|---|---|---|---|
| 0.0625 | +1.5% | −0.09% | 0.01% to 0.19% | 0.95 |
| 0.125 | +5.7% | −0.06% | 0.11% to 1.4% | 0.20 |
| 0.25 | +21% | −0.22% | 0.8% to 8.7% | 0.034 |
| 0.5 | +63% | −5.1% | 3.9% to 30% | 0.013 |

Transmission is the intensity inside the 10 mrad aperture, and image error is the rms of the contrast difference over the rms of the reference contrast. The absorptive term fixes the transmission, but not the image error, which comes from the band limit on the elastic wave.

**Coarse pixels with the add-back** (`scripts/coarse_pixel.py`, `figs/coarse_pixel.png`). Results pending.

**United-atom hydrogens** (`scripts/hydrogen_study.py`, `figs/hydrogen_study.png`). Results pending.

**Convergence of the reference** (`scripts/fig_convergence.py`, `figs/convergence.png`). Against 0.625 Å slices, 2.5 Å slices change the image by 1.0% (25 nm) to 1.5% (800 nm), and 5 Å slices by 2.3% to 3.1%. Against 0.05 Å pixels, 0.25 Å pixels change it by 0.8% to 8.7%. In power, the 8.7% is less than 1% of the signal.

## Noise

- **Shot noise.** A white power spectrum of 1/(D⟨I_zlp⟩), with D the dose per tilt and ⟨I_zlp⟩ the mean zero-loss intensity. For a detector with DQE below one, divide by DQE(q) (`--dqe`).
- **Solvent noise.** The same solutes with two water seeds: the power spectrum of (c₀ − c₁)/√2.
- **Rest-of-cell noise.** The full scene minus the target-only scene, inside a window around the target.

## Running

Large outputs go to `$ICECORE_DATA/forward` (default `~/data/icecore/forward`). Run scripts from inside `forward/`, or with `forward/` on `PYTHONPATH`.

```bash
pytest tests -q
python scripts/snapshot_scene.py cell1000
python scripts/run_ladder.py --scene cell1000 --scene-root <snapshot> --n 4096 --seeds 1 2 --tag cell1000s_rowc
python scripts/run_ladder.py --scene cell1000 --scene-root <snapshot> --n 4096 --seeds 1 --target-only --tag cell1000s_rowc
python scripts/run_ladder.py --scene cell1000 --scene-root <snapshot> --n 4096 --seeds 1 --row b --tag cell1000s_rowb
python scripts/analyze_ladder.py cell1000s_rowc
python scripts/analyze_ladder.py cell1000s_rowb
python scripts/fig_ladder.py cell1000s_rowc
python scripts/cost_benchmark.py --scene cell1000 --scene-root <snapshot> --n 4096 --seed 1 --tag cell1000s_rowc
python scripts/grid.py --ref cell1000s_rowc --rows c=cell1000s_rowc b=cell1000s_rowb
python scripts/coarse_pixel.py --scene-root <snapshot> --ref cell1000s_rowc
python scripts/hydrogen_study.py --scene-root <snapshot>
python scripts/pixel_study.py && python scripts/fig_pixel_study.py
python scripts/slice_convergence.py && python scripts/fig_convergence.py
```

`scripts/run_ladder.py --scene standin` runs the same ladder on a small stand-in scene (`icefwd/standin.py`) that needs no scene data.

## Golden tests (`tests/test_golden.py`)

| Test | Result |
|---|---|
| Kirkland tables, tempest vs abTEM | Identical |
| Potential vs an exact structure-factor sum (0.125 Å) | 2e-4 to half the band limit, 3e-3 to 3/4, 2e-2 to the band limit |
| Potential vs abTEM in the imaging band (q < 0.51/Å, 0.05 Å) | 9e-4 (infinite projection), 2e-3 (finite) |
| Exit wave vs abTEM, 20 Å of water and protein, 0.05 Å | 1e-3 for q < 0.5/Å, 5e-3 for 0.5 to 1/Å |
| Weak-phase limit and defocus sign | Pass |
| Nested lamellae in one pass vs one run per lamella | Identical to 1e-5 |
| Exit intensity plus tracked absorbed intensity | Equals the incident flux to 1% of the absorbed part |

We found that abTEM's infinite projection loses potential power at high spatial frequency on coarse grids. In `abtem/integrals.py`, `sinc()` divides by sin(k)/k with k in cycles per pixel, so the factor of π is missing, and the bilinear spreading is not corrected. At 0.125 Å pixels its power at 2/3 Nyquist is 0.55 of the exact value. The tests therefore compare with abTEM inside the imaging band and with an exact sum across the whole band.

## Limitations

- **Independent neutral atoms.** We use Kirkland scattering factors with no bonding or charge transfer. Atoms are frozen in one configuration per frame, with no thermal smearing beyond the positional jitter of the scene.
- **The reference is converged, not exact.** See the convergence numbers above, which come from a 64 Å column and not from the full scene. abTEM agreement was checked only on 24 × 24 × 20 Å boxes.
- **Inelastic model.** The mean free path of 395 nm comes from one measurement (Rice et al. 2018, bioRxiv 10.1101/302018) that agrees with Yonekura et al. 2006. The Z^0.5 scaling of the cross-section and the 10 Å delocalization are assumptions. The energy filter is perfect.
- **Mean free path cross-check.** Our multislice gives an elastic mean free path for scattering outside 10 mrad of about 1.2 µm in the stand-in. Rice et al. report 322 nm for "objective scattering" at 300 kV, which is shorter than the total elastic mean free path of ice (645 nm for independent atoms at 0.94 g/cm³). We have not resolved this difference.
- **Optics and detector.** Illumination is coherent and the detector is ideal unless set otherwise.
- **Not modeled.** Beam damage, beam-induced motion, drift, charging, the FIB damage layer, and platinum or support films. One frame is one forward run, so motion can be added later as one call per frame.
- **Rest-of-cell noise** is measured around one target only.
