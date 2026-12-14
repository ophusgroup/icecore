# forward

This folder simulates transmission electron microscopy (TEM) images of the lamellae cut from the atomic cell model in `../scene`. We use it to fill a benchmark grid: for each way of representing the sample and each imaging model, we find the largest lamella thickness at which the image error stays acceptable, and what that simulation costs. All simulations are at 300 kV. Errors are measured relative to our most complete model, never relative to experiment.

## Results and status

Large outputs are under `$ICECORE_DATA/forward` (default `~/data/icecore/forward`) and figures are in `forward/figs`. Every benchmark run uses the scene `cell1000` (1000 × 1000 Å footprint) from the frozen copy `scene_snapshots/cell1000_0c86c335`, on 4096² pixels of 0.2441 Å with 2.5 Å slices, at 300 kV with 10 mrad, 3 µm underfocus at the mid-plane and C_s = 2.7 mm. The lamellae are 25, 50, 100, 200, 400 and 800 nm thick, nested about the mid-plane z = 4000 Å. Since 14 December the benchmark runs carry the bonding correction on water and on every organic atom (`ICEFWD_BONDING=all`, see Numerics), under the tags `cell1000mip_*`; the `cell1000m_*` and `cell1000s_*` runs use isolated atoms. Rung 5 is called absorptive multislice (it was inelastic multislice until the v04 review).

| Run (`runs/<tag>`) | Sample | Contents | Status |
|---|---|---|---|
| `cell1000mip_rowc` | Row (c), bonding correction, on the Linux workstation (L40S) | `seed1`, `seed2`, `target_seed1`, `images`, `analysis.npz`, `cost.json`, `grid.json` | Done 14 December, copied to the Mac. The reference for the grid and for the solvent and rest-of-cell noise |
| `cell1000mip_rowb` | Row (b), bonding correction, L40S | `seed1`, `images`, `analysis.npz`, `cost.json` | Done 14 December |
| `cell1000mip_rowa` | Row (a), bonding correction, L40S | `seed1`, `images`, `analysis.npz`, `cost.json` | Done 14 December |
| `coarse_pixel_mip` | Row (c), seed 1, at 2048², 1024² and 512², bonding correction | `metrics.json`, `images_<n>` | Done 14 December, compared with `cell1000mip_rowc` |
| `hydrogen_study_mip` | As `hydrogen_study`, bonding correction | as `hydrogen_study` | Done 14 December |
| `phonon_effect`, `phonon_effect_lit` | Row (c), seed 1, 100 and 200 nm, static atoms against frozen phonons | `phonon_effect.json`, `run.log`; copies in `figs/phonon_effect/` | Done, L40S, 14 December (GPU not shared) |
| `cell1000s_rowc` | Row (c), on this Mac | `seed1`, `images`, `analysis.npz` | Seed 1 done and analyzed. Seed 2 and the target-only run were lost in the 18:12 panic; use `cell1000m_rowc` for anything that needs them |
| `cell1000m_rowc` | Row (c), on the Linux workstation (L40S) | `seed1`, `seed2`, `target_seed1`, `images`, `analysis.npz`, `grid.json` | Done, copied to the Mac. Isolated atoms; the reference until 14 December |
| `cell1000s_rowb` | Row (b) | `seed1`, `images`, `analysis.npz` | Done |
| `cell1000s_rowa` | Row (a), on this Mac | | Lost in the 18:12 panic; empty |
| `cell1000m_rowa` | Row (a), on the Linux workstation (L40S) | `seed1`, `images`, `analysis.npz` | Done. Isolated atoms |
| `coarse_pixel` | Row (c), seed 1, at 2048², 1024² and 512² | `metrics.json` | Done (compared with `cell1000s_rowc`, made on this Mac from the same water) |
| `hydrogen_study` | Water alone, proteins and RNA alone, 25 and 100 nm | `<sample>_t<thickness in Å>.npz`: exit waves `ex` (explicit H) and `ua` (united atom), `info`; `summary.json` | Done |
| `pixel_study` | 64 Å stand-in column | `engine_dx*.npz`, `abtem_dx*.npz`, `metrics.json` | Done |
| `slice_convergence.json` | 64 Å stand-in column | Errors for 1.25, 2.5 and 5 Å slices | Done |
| `standin_F256_px0.25_dz2.5` | Small test scene, 1024² of 0.25 Å | Test of the pipeline only | Do not use on slides |
| `_stale` | Old scene layout | | Do not use |

A second snapshot, `scene_snapshots/cell2000_0ff6cc6a` (2000 × 2000 Å, the same scene build of 15:44, the same scene code and templates as `cell1000_0c86c335`), exists on the Linux workstation for large-field images. It has no water caches yet.

A run folder holds:

- `seed<k>/summary.json`: grid, thicknesses (Å), atom count, timings, and the hashes of the scene code and water settings.
- `seed<k>/exit_waves.npz`: `ms_<i>` (rung 4) and `ms_in_<i>` (rung 5), complex64 arrays of n × n for a unit incident wave, where i indexes the thicknesses in `summary.json`.
- `seed<k>/lamella.npz`: the half spectra (rfft2, n × (n/2 + 1), complex64) that rungs 1 to 3 use: projected potential `V_<i>`, depth-weighted sums `C_<i>` and `S_<i>`, and absorptive potentials `A_<i>` and `Ain_<i>`.
- `images/r<rung>_t<thickness in Å>.npy`: noise-free contrast image I/⟨I⟩ − 1 of the first seed, float32, n × n, periodic. The images are not centred: the reference target (the 20S proteasome) is at `analysis.npz["target"]` (x, y and radius in Å).
- `analysis.npz`: radial power spectra of the differences from the reference (`psd_err_r<rung>_<t>`), band errors against thickness (`band_20A_err_r<rung>`, `band_4A_err_r<rung>`), shot noise, solvent noise from the two water seeds, rest-of-cell noise from the target-only run, Fourier ring correlations and mean intensities. `scripts/analyze_ladder.py` defines every key.

| Study | Figure | Status |
|---|---|---|
| Pixel size and absorptive term | `figs/pixel_study_error.png`, `figs/pixel_study_transmission.png` | Done |
| Slice and pixel convergence | `figs/convergence.png` | Done |
| United-atom hydrogens | `figs/hydrogen_study_mip.png` (bonding correction), `figs/hydrogen_study.png` | Done |
| Coarse pixels with the absorptive term and add-back | `figs/coarse_pixel_mip.png` (bonding correction), `figs/coarse_pixel.png` | Done |
| Ladder against thickness, images, spectra, solvent and rest-of-cell noise | `figs/cell1000mip_rowc/` (bonding correction), `figs/cell1000m_rowc/` (isolated atoms) | Done |
| Benchmark grid, t_max against dose, cost table | `figs/grid_mip/` (bonding correction, all three rows on the L40S); `figs/grid/` (isolated atoms) | Done 14 December |
| Images of the three rows and their differences | `figs/grid_mip/rows_images.png` | Done 14 December |

This Mac stopped at 18:12 on 13 December with a kernel panic (watchdog timeout) while three of our runs and other jobs shared its memory, and the runs in progress were lost. We reran rows (a) and (c) on a Linux workstation with an L40S GPU under new tags (`cell1000m_*`), with all three runs of row (c) on that one machine, since water made on two machines differs by about 1% of the wave's fluctuating part and the solvent and rest-of-cell noise come from differences of runs. The coarse-pixel run stays on this Mac, alone, with the MPS memory pool capped (`PYTORCH_MPS_HIGH_WATERMARK_RATIO=0.7`, `PYTORCH_MPS_LOW_WATERMARK_RATIO=0.5`) so that a run that needs too much fails instead of stalling the machine. It compares with `cell1000s_rowc`, made on this Mac from the same water. Run one large GPU job at a time on this Mac. `runs/cell1000s_rowc/grid.json` now holds a provisional grid of rows (b) and (c), without costs; it will be rewritten when row (a) and the cost benchmark are done. We expect all of these to be done tonight, and we will update this section as they finish. Not done by Monday midday: row (d), a model of the energy-loss electrons for imaging without an energy filter, side views of the lamellae, and images of `cell2000`.

**14 December reruns with the bonding correction.** All three rows, the coarse-pixel study and the hydrogen study were rerun on the L40S with `ICEFWD_BONDING=all` from the same snapshot and water seeds, under new tags (`*_mip`), so the isolated-atom runs stay as they were. nvidia-smi, logged every minute, showed no other process on the GPU during any of the three rows (128 CPU cores at load 10 to 34 from other users). Against the new reference, at the 10% pass line, t_max for row (c) at 20 Å is 100 nm (weak phase), 155 nm (strong phase) and 102 nm (single scattering), up from 85, 141 and 87 nm with isolated atoms; at 7 Å it is 91, 101 and 134 nm (was 82, 95, 113), and at 3 Å 35, 36 and 149 nm (was 34, 35, 131). Multislice passes to 800 nm in every band. Row (b) passes to 58 to 83 nm at 20 Å (was 48 to 70) and 48 to 60 nm at 7 Å (was 41 to 50), row (a) to 40 to 51 nm at 20 Å (was 32 to 42); both fail at 25 nm at 3 Å, and row (a) also at 7 Å. A full 25 to 800 nm pass with all rungs took 350 s for row (c), 324 s for row (b) (98 s of it the continuum water) and 630 s for row (a) (261 s turning 11.6 million beads into the potential, 193 s streaming), with the water cache in place. `figs/grid_mip/grid_table.md` has the tables.

## The benchmark grid

The columns of the grid are imaging models, from cheap to accurate:

| Column | Model | What it leaves out |
|---|---|---|
| Weak phase projection (rung 1) | I = 1 + 2σV ⊗ sin χ, from the projected potential | Multiple scattering, depth of field, amplitude loss |
| Strong phase projection (rung 2) | exp(iσV − A/2) of the projected potential, then the CTF | Depth of field (all scattering happens in one plane) |
| Single scattering with a CTF per slab (rung 3) | I = 1 + 2σ Σ_s V_s ⊗ sin(χ + πλq²(z_mid − z_s)) | Multiple scattering, amplitude loss |
| Multislice (rung 4) | 2.5 Å slices, band-limit absorptive term | Inelastic scattering |
| Absorptive multislice (rung 5) | Rung 4 plus an absorptive potential that removes the electrons a zero-loss filter rejects | Thermal diffuse scattering (atoms are static); the energy-loss electrons themselves (a perfect filter removes them) |

Rung 5 was called inelastic multislice until the v04 review. An absorptive potential handles only the energy losses a zero-loss filter removes (plasmon and valence, about 20 eV in ice). Phonon losses of a few meV pass the filter and stay in the zero-loss image as thermal diffuse scattering, which rung 5 does not model (see Thermal vibration below).

Rung 3 is not one of the columns in Colin's grid. We keep it because it sits between the projection models and multislice: it has the correct depth of field but no multiple scattering.

The rows are representations of the sample:

| Row | Sample | Code |
|---|---|---|
| (a) | Coarse-grained structures (residue beads, continuum water) | `BeadScene` |
| (b) | Atomic proteins, continuum water | `ContinuumWaterScene` |
| (c) | Atomic proteins, atomic water; this row holds the reference | `RealScene` |
| (d) | Atomic motion from damage and charging | Not part of this pass |

The reference is rung 5 of row (c): absorptive multislice with atomic water. For every other cell we compute the contrast image (c = I/⟨I⟩ − 1) at each thickness, subtract the reference contrast, and average the power spectrum of the difference over a resolution band. We use three bands, each spanning 1.25× either side of its nominal resolution: 20 Å (16–25 Å, whole structures), 7 Å (5.6–8.75 Å, helices and β sheets) and 3 Å (2.4–3.75 Å, residues), set in Colin's review of 13 December. They replace the earlier bands near 20 Å and near 4 Å (3.2–5 Å); the analysis files still carry the 4 Å band (`band_4A_*`) for older readers, and the versions with only the old bands are kept as `analysis_bands_v1.npz`. The shot noise power of one tilt is 1/(D⟨I_zlp⟩) with D = 3 e/Å² by default. It is not flat with thickness, because the contrast is normalized by the mean zero-loss intensity, which falls as exp(−t/L). The pass line is an error power below 10% of the shot noise power of one tilt (`metrics.PASS_FRACTION`), the threshold proposed in the review: an error at 10% of the shot noise power costs the same as 10% less dose. `grid.json` gives t_max at that line (`t_max_nm`; `t_max_10pct_nm` is the same value under its older name) and at the full shot noise power of one tilt (`t_max_1x_nm`). The largest acceptable thickness, t_max, is interpolated on a log scale between the simulated thicknesses of 25, 50, 100, 200, 400, and 800 nm. The dose that sets the noise floor is a parameter, and `figs/grid/tmax_vs_dose_row*.png` shows t_max for every dose from one tilt to a full tilt series and beyond.

## Sample representations

**Row (c), atomic water.** `icefwd/realscene.py` streams `cellscene.Scene.iter_slabs` from the scene session, one 50 Å slab at a time, for one water seed. The scene code is imported read-only. A second water seed with the same solutes gives the solvent noise. `TargetOnlyScene` keeps only the reference target (the 20S proteasome on the mid-plane) and fills the rest of the volume with the same bulk water, carved only around the target. The difference between the full scene and the target-only scene cancels the water exactly and leaves the rest of the cell, which we report as rest-of-cell noise.

**Row (b), continuum water.** `ContinuumWaterScene` streams the solutes only and adds a uniform water density inside the solvent region. The solvent region is where the scene would allow a water oxygen: farther than the carve radius from every solute heavy atom and outside the hydrophobic cores of the membranes. We rasterize it on the simulation grid on planes 0.5 Å apart and average over each slice. The water potential is this density convolved with the orientation-averaged potential of one molecule, v_O(q) + 2 v_H(q) sinc(2πq r_OH), and it carries the same band-limit and inelastic absorption as atomic water. On a 50 Å slab through the mid-plane, the continuum water fraction (0.756) and the mean potential agree with the atomic water to 0.2%.

**Row (a), residue beads.** `BeadScene` replaces every residue and nucleotide by one bead at its center of mass (`cellscene.Scene.beads`). Each bead type carries the orientation-averaged potential of its own atoms, hydrogens included, about the bead center: Σ_j v_j(q) sinc(2πq r_j), averaged over all beads of that type in the scene. The 20 amino acids and 8 standard nucleotides are separate types, and modified residues are pooled by kind. One bead per lipid was a poor model of a membrane, since it puts each leaflet's mass in a thin sheet and gave 7 to 10 times the atomic power at 20 to 30 Å. We therefore split each POPC into 7 beads of 3 to 11 heavy atoms, about the size of a residue. Compared with the atomic solutes on a 50 Å slab, the bead potential has an error power of 5% of the signal at 20 Å, 9% at 15 Å, 35% at 10 Å, and 83% at 4 Å. The water is continuous as in row (b), but the solvent region comes from the beads alone: spheres of radius c m^(1/3) for a bead of mass m in Da, plus the membrane cores. We fit c = 0.70 so that the solvent fraction of the lamella matches the atomic carve.

**Scene snapshot.** The scene layout and code were still changing during this work, so `scripts/snapshot_scene.py` copies the scene files and the scene code (`cellscene.py`, `water.py`) into `$ICECORE_DATA/forward/scene_snapshots/`. Every run of one benchmark reads the same copy (`--scene-root`), and each run records the hashes of the code and of the water settings. The benchmark uses the scene code of 16:41 on 13 December (scene commit 5bc0f16), whose water has no memory of its seeding grid. Our first runs used earlier water, which kept a weak 3.16 Å lattice that added up coherently through thick lamellae; we discarded them.

## Numerics

- **Potential engine** (`icefwd/potential.py`). Atoms of one slice are spread onto the grid with a cubic B-spline (16 adds per atom). Each species then gets one real FFT, which we multiply by the Kirkland projected scattering factor divided by the B-spline transfer function. The cost per slice is one FFT per species present plus 16 adds per atom. On a 4096² grid the deposit runs at about 16 million atoms/s on the Apple GPU (MPS).
- **Projection.** Each atom sits wholly in the slice that holds its center (infinite projection, as in abTEM). The potential is band-limited to 2/3 of Nyquist.
- **Bonding correction (mean inner potential).** Isolated Kirkland atoms give water a mean inner potential of 4.87 V at 0.997 g/cm³, against 4.48 ± 0.19 V measured by holography in a liquid cell (Yesibolati et al., PRL 124, 065502, 2020). Bonding moves valence electrons, which changes the scattering factor at low q only. We scale each species' potential by f(q) = 1 − 0.079 exp(−(q/0.42 Å⁻¹)²), q = 1/d, which gives 4.48 V for liquid water and 4.22 V for vitreous ice at 0.94 g/cm³. The factor is 0.92 at 20 Å, 0.93 at 7 Å, 0.96 at 3 Å and 1.00 at 1 Å, so the cores and high q stay isolated-atom; the absorptive and inelastic terms are unchanged. Water atoms carry their own species codes (110 and 111) so the factor can differ by species. `$ICEFWD_BONDING` picks `none` (isolated atoms, the default when unset), `water`, or `all`. The benchmark runs use `all`: the same factor on water and on the H, C, N, O, P and S of proteins, RNA and lipids (and their united-atom hydrogens and coarse-grained beads), with ions and metals left isolated-atom. The protein factor is an assumption, 0.92 ± 0.04: no protein mean inner potential has been measured, and organic and covalent solids measured or computed against isolated atoms fall 8 to 14% low (`talk/mip/literature.md`). The ±0.04 is ±9% in protein contrast against ice. With water corrected alone, protein contrast would rise 11%; with both, it falls 8% (15% in power). `run_ladder.py` writes the mode to each `summary.json`. On 25 to 100 nm of the cell (`scripts/mip_effect.py`, runs/mip_effect), `all` lowers the rung-5 signal power by 15% near 20 Å, 13% near 7 Å and 8% near 3 Å, changes the transmission by less than 0.1%, and lowers the ladder errors by 10 to 25% (the weaker potential is more linear). `all` scales every organic atom, so the signal power falls by 0.921² = 0.85. `water` alone raises the 20 Å signal power by only 5%, well below the 23% estimated for a protein in ice, because the cell image also holds water texture, RNA and lipids.
- **Band-limit absorptive term.** A band-limited multislice cannot scatter beyond its band limit, so on a coarse grid it lets too many electrons through the objective aperture. We give each atom an imaginary potential a(r) = σ²[v(r)² − v_bl(r)²], whose integral is the elastic cross-section beyond the band limit.
- **Absorbed-electron add-back.** When the band limit lies inside the objective aperture (pixels coarser than about 0.65 Å at 10 mrad), some of the removed electrons would have reached the detector. With `loss_bin_A` set, the multislice records the intensity each slice removes, binned in depth. Image formation then adds the fraction that passes the aperture back as an incoherent background, blurred by r(q) = λq(C_s λ²q² − Δf + d), where d is the height of the bin above the mid-plane. Below their bin, the added electrons leave the aperture at the same rate as the main beam of that run. Removed electrons do not scatter again coherently in this model, and none return into the aperture by plural scattering. On the 64 Å stand-in column at 1 Å pixels, the add-back moves the transmission error at 800 nm from −26% to −5.0%, the same as 0.5 Å pixels with the term alone (−4.9%).
- **Pixel 0.2441 Å, slice 2.5 Å.** The benchmark uses 4096² pixels over the 1000 Å footprint of `cell1000`, so the pixel is 1000/4096 = 0.2441 Å. We use 4096² rather than 4000² since its FFTs run 3× faster on MPS. Slices of 2.5 Å divide 125 Å, so every lamella face is a slice boundary.
- **Nested lamellae in one pass.** One pass from the top of the 800 nm lamella builds each slice once. Rungs 1 to 3 accumulate per shell, and the shells are summed into lamellae at the end. Rungs 4 and 5 carry one wave per lamella, each launched at its own top face. A golden test checks that this gives the same images as one run per lamella.
- **Optics** (`icefwd/optics.py`). Cs 2.7 mm, 3 µm underfocus at the mid-plane, a 10 mrad objective aperture, and coherent illumination. Focal spread and illumination angle are parameters that are off by default.

## Sample potential studies

**Pixel size and the absorptive term** (`scripts/pixel_study.py`, `figs/pixel_study_*.png`). A 64 × 64 Å column of water with ubiquitin at the mid-plane, compared with 0.05 Å pixels:

| Pixel (Å) | Transmission at 800 nm, no term | Transmission at 800 nm, with term | Image error | Error near 20 Å | Error near 4 Å |
|---|---|---|---|---|---|
| 0.0625 | +1.5% | −0.09% | 0.01% to 0.19% | 0.01% to 0.17% | 0.01% to 0.18% |
| 0.125 | +5.7% | −0.06% | 0.11% to 1.4% | 0.07% to 0.87% | 0.11% to 1.3% |
| 0.25 | +21% | −0.22% | 0.8% to 8.7% | 0.5% to 7.5% | 0.9% to 7.9% |
| 0.5 | +63% | −5.1% | 3.9% to 30% | 1.7% to 26% | 3.9% to 29% |
| 1.0 | +91% | −26% | 75% to 86% | 6.7% to 49% | 12% to 64% |

Transmission is the intensity inside the 10 mrad aperture. The errors are the rms of the contrast difference over the rms of the reference contrast, for the whole image or inside a band, from 25 to 800 nm. The absorptive term fixes the transmission down to 0.25 Å pixels, but not the image error, which comes from the band limit on the elastic wave. At 1 Å the band limit (0.33/Å) sits inside the aperture (0.51/Å): the term then removes electrons that should reach the detector, which is what the add-back below is for. abTEM at 0.05 Å agrees with our 0.05 Å reference to 0.15% to 1.9%.

**Coarse pixels with the add-back** (`scripts/coarse_pixel.py`, `figs/coarse_pixel.png`). We reran row (c), seed 1, at 2048², 1024² and 512² over the same 1000 Å field, each with no absorptive term, with the term, and with the term and the add-back, and compared the images with the 0.2441 Å multislice of `cell1000s_rowc` (rung 4, no zero-loss attenuation). The shot noise here is that of one tilt at 3 e/Å² on the elastic transmission, 1/(3⟨I⟩), which is smaller than the zero-loss shot noise of the grid, so these limits are conservative. t_max is where the error power in the band crosses the shot noise, interpolated on log axes.

| Pixel (band limit) | Mean intensity at 800 nm: no term, term, add-back | Error / shot noise at 800 nm, 20 Å and 4 Å (add-back) | t_max at 40 tilts, 20 Å and 4 Å (add-back) | Time per pass on the Mac |
|---|---|---|---|---|
| 0.49 Å (0.67/Å) | +67%, −3.9%, −3.9% | 0.10, 0.09 | 360 nm, 340 nm | 14 min, with other runs on the GPU |
| 0.98 Å (0.34/Å) | +96%, −29%, −7.7% | 0.54, 0.48 | 100 nm, 99 nm | 2.4 min |
| 1.95 Å (0.17/Å) | +102%, −44%, −8.2% | 0.74, not resolved | 73 nm, not resolved | 2.5 min |

At 0.49 Å the band limit lies outside the aperture, so the add-back adds nothing and the term alone fixes the transmission. At 1 and 2 Å the term alone removes too much, and the add-back brings the mean intensity back to within 8% at 800 nm. In the bands the add-back matters only for thick samples: at 2 Å pixels near 20 Å, without it the error crosses the shot noise of one tilt at 510 nm, and with it stays below to 800 nm. At one tilt every pixel size passes to 800 nm in every band it resolves. At 40 tilts the coarse pixels limit the thickness: about 100 nm at 1 Å pixels and about 350 nm at 0.5 Å. The 2048² grid ran before the 18:12 panic with other runs sharing the GPU, so its time is not clean; the other two ran alone. The 1024² and 512² passes take the same time, because building the potential (binning 7.9 × 10⁸ atoms for 800 nm) costs more than the FFTs at these sizes; the reference 4096² pass takes about 45 min on the same Mac. These are differences from our own fine multislice, with water from one machine, not from experiment.

With the bonding correction (`runs/coarse_pixel_mip`, `figs/coarse_pixel_mip.png`, compared with `cell1000mip_rowc`, all on the L40S) the band errors fall by 10 to 15%. Here, as in the grid, the shot noise is that of one tilt on the zero-loss image, 1/(3⟨I_zlp⟩), and the figure shows the 10% pass line. With the add-back, 0.49 Å pixels stay at 1.0 to 1.2% of the shot noise in all three bands to 800 nm. 0.98 Å pixels peak at 7.6% (20 Å) and 7.5% (7 Å) at 400 nm, so they pass both bands to 800 nm; without the add-back they reach 10.2% at 20 Å at 400 nm. 1.95 Å pixels reach 11.4% at 20 Å at 400 nm, so they pass to about 330 nm. The table above uses the elastic transmission instead, 1/(3⟨I⟩) of rung 4, which is 1.7× smaller at 200 nm, 3.0× at 400 nm and 8.7× at 800 nm, so its limits are stricter.

**United-atom hydrogens** (`scripts/hydrogen_study.py`, `figs/hydrogen_study.png`). We cut two samples from the cell scene about the mid-plane, atomic water alone and the proteins and RNA alone, and ran multislice with explicit hydrogens and with united atoms. In the united-atom model a water molecule is one scatterer at its oxygen with the orientation-averaged potential v_O(q) + 2 v_H(q) sinc(2πq r_OH). The hydrogens bonded to a heavy atom add n_H v_H(q) sinc(2πq r) at that atom, all in one channel with r = 1.06 Å, the mean X–H bond length of the scene. The table gives the error power of the exit wave over the power of the sample alone, which for water is its own solvent noise, and the Fourier ring correlation between the two exit waves:

| Sample | 20 Å | 8 Å | 4 Å | Correlation at 4 Å | Potential speedup |
|---|---|---|---|---|---|
| Water, 25 and 100 nm | 0.3% | 3.4% | 5.6% | 0.97 | 1.3 to 1.4× (3× fewer atoms) |
| Proteins and RNA, 25 and 100 nm | 0.02% | 0.4% | 2.0% | 0.996 | 1.45 to 1.5× (2× fewer atoms) |

United atoms are accurate at 20 Å for both samples. For water the error at 4 Å is about 6% of the solvent noise, so it changes the noise but not the signal. For the macromolecules the error is 2% of the signal power at 4 Å and 5% at 2 Å. This error is systematic, since the hydrogens of a protein sit at fixed positions, and averaging does not remove it. The speedup applies only to building the potential: the cost per slice is set mostly by the FFTs, which do not change. The rerun with the bonding correction (`runs/hydrogen_study_mip`, L40S) changes every error in the table by less than 2% of its value. On the L40S, building the potential of the water takes 0.95 s with explicit hydrogens and 0.34 s with united atoms for 25 nm (3.1 s and 1.3 s for 100 nm), 2.4 to 2.8× faster; for the macromolecules the two cost the same (1.0×).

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
python scripts/run_ladder.py --scene cell1000 --scene-root <snapshot> --n 4096 --seeds 1 --row a --tag cell1000s_rowa
python scripts/analyze_ladder.py cell1000s_rowc
python scripts/analyze_ladder.py cell1000s_rowb
python scripts/analyze_ladder.py cell1000s_rowa
python scripts/fig_ladder.py cell1000s_rowc
python scripts/cost_benchmark.py --scene cell1000 --scene-root <snapshot> --n 4096 --seed 1 --tag cell1000s_rowc
python scripts/grid.py --ref cell1000s_rowc --rows c=cell1000s_rowc b=cell1000s_rowb a=cell1000s_rowa
python scripts/fig_rows.py --ref cell1000s_rowc --rows c=cell1000s_rowc b=cell1000s_rowb a=cell1000s_rowa
python scripts/coarse_pixel.py --scene-root <snapshot> --ref cell1000s_rowc
python scripts/hydrogen_study.py --scene-root <snapshot>
python scripts/pixel_study.py && python scripts/fig_pixel_study.py
python scripts/slice_convergence.py && python scripts/fig_convergence.py
```

`scripts/run_ladder.py --scene standin` runs the same ladder on a small stand-in scene (`icefwd/standin.py`) that needs no scene data.

## Running on another machine

**Device.** `icefwd` uses `$ICEFWD_DEVICE` if it is set (for example `cuda:1`), and otherwise the first of CUDA, the Apple GPU (MPS) and the CPU that is available (`icefwd.potential.default_device`). Until 13 December the code knew only MPS and the CPU: a CUDA machine would have run on its CPU, GPU timings were synchronized only on MPS, and `coarse_pixel.py` asked for MPS by name. These are fixed, and `icefwd` now runs on a Linux workstation with an NVIDIA L40S GPU (46 GB); see the numbers below.

**Precision.** Every GPU array is float32 or complex64, on any device, since MPS has no float64. A CUDA run uses the same precision and the same algorithm, so it should differ from an MPS run only by FFT round-off, about 1e-6 relative to the incident wave. `scripts/smoke_device.py` measures this: on this Mac the MPS and CPU exit waves differ by 3e-6. The golden tests run on the CPU against abTEM in float64 and pass at tolerances of 1e-3 to 3e-2, far above this round-off.

**What the remote machine needs.**

- This repository (`forward/`, and `scene/` only to rebuild a snapshot).
- Python 3.12 with torch (a CUDA build), numpy, scipy, numba and matplotlib, plus pytest, abTEM and ase for the golden tests and the pixel study. We used torch 2.12, numpy 2.5, scipy 1.18, numba 0.67, matplotlib 3.11, abTEM 1.1 and ase 3.29. The Kirkland table comes from `tempest` if it is installed and from abTEM otherwise; the golden tests check that both agree.
- `$ICECORE_DATA` (default `~/data/icecore`) holding `scene/templates/` (20 MB; the tests and the smoke test read `ubiquitin.npz` from it) and the scene snapshot `forward/scene_snapshots/cell1000_0c86c335/` without its water caches (60 MB: instances, manifest, templates and a copy of the scene code).
- Water for each seed. Each run writes a cache inside the snapshot (`scenes/cell1000/water_seed<k>_<hash>/`, 6.8 GB per seed for cell1000) or reads it if present. The water is generated from the seed in chunks, so a new machine can make it again: inside our row (c) run, generating and carving the water for one seed took most of the 1830 s of scene streaming. The water kernels are compiled with numba's `fastmath` and run in parallel, so another CPU gives slightly different water. We checked this on the Linux workstation: the exit wave of the 25 nm lamella of row (c), seed 1, made there from its own water, has a correlation of 0.99992 with the one made on this Mac, and the difference is 1.3% of the fluctuating part of the wave (rms 2.8e-3 against 0.21). That is the same sample for every purpose of this benchmark, but not bit for bit. Run all the rungs of one comparison on the same machine, or copy the water cache.
- `NUMBA_CACHE_DIR` set to a writable folder, since the scene code compiles numba kernels on first use.

**Smoke test** (under a minute). On the Linux workstation both pass: `smoke_device.py` gives 2.4e-6 between CUDA and the CPU, and the golden tests pass in 13 s with abTEM 1.0.12 from PyPI.

```bash
cd forward
pytest tests -q                       # physics against abTEM on the CPU, about 20 s
python scripts/smoke_device.py        # the same small multislice on the GPU and the CPU; PASS below 1e-4
```

**Time and memory on this Mac** (MacBook Pro, Apple M3 Max, 128 GB unified memory, MPS). One `run_ladder.py` pass computes all six nested thicknesses of one seed, 3200 slices of 2.5 Å on 4096² pixels of 0.2441 Å. Other heavy jobs shared the machine (load averages of 70 and more), so these times are pessimistic.

| Run | Scatterers | Scene streaming | Potential | Continuum water | Multislice, 12 waves | Wall |
|---|---|---|---|---|---|---|
| Row (c), atomic water, seed 1 (water generated in the run) | 7.9e8 atoms | 1829 s | 590 s | | 270 s | 2719 s |
| Row (b), continuum water | 2.0e8 atoms | 92 s | 756 s | 1643 s | 245 s | 2759 s |
| Stand-in, 1024² pixels of 0.25 Å, 256 Å field | 4.9e7 atoms | 49 s | 24 s | | 14 s | 90 s |
| Row (a), beads | pending | | | | | |

Per 2.5 Å slice at 4096², row (c) spends about 0.57 s streaming the scene (mostly making the water), 0.18 s building the potential and 0.02 s per exit wave on transmission and propagation. A single lamella of thickness t costs about t/800 nm of a full pass. The scene code runs on the CPU (numba), so a workstation with more CPU cores will make the water faster; the rest runs on the GPU.

**Time on a Linux workstation with an L40S GPU** (46 GB, 32 of its CPU threads, other users on its other GPUs). The 25 nm lamella of row (c), seed 1, at 4096²: 55 s wall, of which about 25 s is numba compiling the scene code on first use and about 18 s is making the water (about 9 s for each 12.7 nm of water). For its 100 slices: potential 2.8 s, transmission 1.3 s, multislice 0.9 s for two waves. Peak GPU memory was 5.7 GB.

| Per 2.5 Å slice at 4096², row (c) full pass | This Mac | L40S | Ratio |
|---|---|---|---|
| Scene streaming (mostly making the water, CPU) | 0.57 s | 0.19 s | 3× |
| Potential | 0.18 s | 0.025 s | 7× |
| Transmission | 0.044 s | 0.012 s | 4× |
| Multislice, per exit wave | 0.010 s | 0.0040 s | 2.5× |

A full pass of row (c) (six thicknesses, 3200 slices, seed 1 of `cell1000m_rowc`) took 13 minutes on the L40S with nothing else on its GPU: 10 minutes making the water on the CPU, 14 s binning the atoms, and 3 minutes on the GPU (potential 79 s, rungs 1 to 3 8 s, transmission 37 s, multislice 50 s). It peaked at 8.7 GB of GPU memory. The same pass takes 45 minutes on this Mac. With a water cache copied in, the L40S pass should take about 3 to 4 minutes. The Mac numbers come from a busy machine, so the ratios favour the L40S by an unknown amount.

**Clean times on this Mac** (`runs/cost_mac/cost_table.json`, `scripts/cost_benchmark.py`; Apple M3 Max, 40-core GPU, nothing else on the GPU). Row (c), seed 1, 4096². Each rung runs alone for each lamella, with device syncs and kernels warmed up. The atoms are already in memory: reading the 7.9 × 10⁸ atoms of the 800 nm lamella from the water cache took 98 s and is not included. Seconds for one image:

| Thickness | Weak phase projection | Strong phase projection | Single scattering, CTF per slab | Multislice | Absorptive multislice |
|---|---|---|---|---|---|
| 25 nm | 0.70 | 0.60 | 3.6 | 13.7 | 16.4 |
| 50 nm | 1.26 | 1.08 | 7.6 | 24.5 | 28.2 |
| 100 nm | 2.19 | 1.99 | 14.0 | 48.9 | 58.2 |
| 200 nm | 4.48 | 4.12 | 28.3 | 99.4 | 109 |
| 400 nm | 8.67 | 8.09 | 56.0 | 200 | 230 |
| 800 nm | 18.0 | 18.1 | 118 | 372 | 630 (see below) |

Every rung scales linearly with thickness. Multislice costs 0.116 s per 2.5 Å slice, half the 0.23 s of the busy full pass above, so the busy numbers overstate the Mac's time about 2× and the L40S is about 3× faster than this Mac on the GPU work, not 7×. Below 800 nm the absorptive multislice costs 1.1 to 1.2× the multislice; at 800 nm it took 1.7×, with 64 GB of GPU memory held, close to the 75 GB cap. We are rerunning 25 and 800 nm alone (`runs/cost_mac_check`) to see whether that point repeats.

GPU memory: a short probe of row (c) at 4096² held 2.8 GB of arrays at the end of each slab for the 25 nm lamella alone and 3.4 GB for 25 and 50 nm together. The full six-thickness pass keeps 12 exit waves (1.6 GB) and the spectra of rungs 1 to 3 (2 GB), and building each slice adds the deposit grids of each element and their FFTs, about 1 to 3 GB. On CUDA the full pass of row (c) peaked at 8.7 GB, so a 24 GB card holds it. We have not measured row (b), whose continuum-water raster is larger. The `peak_device_GB` in `summary.json` means different things on the two machines: on MPS it is the memory the driver holds, cache included (69 GB for row (c), 99 GB for row (b)), and on CUDA it is the true peak of allocated arrays (`torch.cuda.max_memory_allocated`).

## HPC times

These are the times to quote. The Mac runs were for testing only. All numbers are for one NVIDIA L40S GPU (46 GB) with nothing else on that GPU, plus 32 CPU threads for the scene code. No new timing runs were made for this table: `scripts/hpc_times.py` takes the clean L40S stage times of the row (c) pass with the bonding correction (`runs/cell1000mip_rowc/cost.json`, two seeds, water cache in place) and divides them per slice and per atom. It writes `hpc_times.json`. Rows marked *estimate* were never timed on the L40S.

One 200 nm image of the benchmark cell: 4096² pixels of 0.244 Å, 800 slices of 2.5 Å, 2.0 × 10⁸ atoms, atoms already made.

| Step | L40S | How | M3 Max (testing) |
|---|---|---|---|
| 1 Weak phase | 1.4 s | estimate | 4.5 s |
| 2 Strong phase | 1.3 s | estimate | 4.1 s |
| 3 Single scattering | 9 s | estimate | 28 s |
| 4 Multislice | 31 s | estimate | 99 s |
| 5 Absorptive multislice | 34 s | from L40S stage times | 109 s |
| Potential from the lookup table (part of rung 5) | 23 s, 29 ms per slice | from L40S stage times | |
| Binning the atoms into slices (part of rung 5) | 3 s, 16 ns per atom | from L40S stage times | |
| Transmission and propagation (part of rung 5) | 8 s, 10 ms per slice | from L40S stage times | |
| Making the atomic water (32 CPU threads) | about 2 min | from L40S pass wall times | |
| Reading the water and turning the scene into atoms (CPU) | up to 36 s | from L40S pass wall times | |
| Making the scene (placing the macromolecules) | about 20 s | timed on the Mac CPU only | |

Rung 5 costs 43 ms per slice in all, of which 39 ms is work on the 4096² grid (potential 29 ms, transmission 6 ms, propagation 4 ms). The propagation step includes our bookkeeping of lost electrons, so it is an upper bound. Rungs 1 to 4 take the Mac time times the L40S/Mac ratio of rung 5 (1/3.2). Their ratios to each other are therefore the Mac ratios: single scattering costs 6× a projection, multislice 22× and absorptive multislice 24×. The Mac table used isolated atoms, and on the L40S the bonding correction makes the potential 18% slower; like for like (isolated atoms on both), the L40S is 3.5× faster than the Mac for rung 5. Expect about 2× either way for rungs 1 to 4.

The water time is the wall time of the isolated-atom pass that made its own water (`cell1000m_rowc`, 795 and 828 s) minus that of the bonding-corrected pass that read it from the cache (346 s on average), 480 s for 800 nm, scaled to 200 nm. The 25 nm test on the same machine (18 s of water) scales to 140 s. The 36 s of other CPU work is the untimed part of the cached pass scaled to 200 nm, and it also includes start-up and saving. A full 25 to 800 nm pass (all five rungs, 12 exit waves, one water arrangement) takes 6 min with the water cached and about 14 min with the water made in the run. Times scale linearly with thickness.

Explicit hydrogens against united atoms: 17% more time per slice on the L40S. This is an estimate. The L40S slice potentials were timed separately in the hydrogen study (`runs/hydrogen_study_mip`): water 7.9 ms with explicit H against 3.3 ms with united atoms, macromolecules 16.4 against 16.2 ms. Each was given a 9.2 ms transmission and propagation step from the water timing: 33.5 against 28.7 ms per slice, 17% more. Set against the 43 ms of the full rung 5 slice above, the same 4.8 ms saving gives 13% more. Neither number comes from a whole run with united atoms on the L40S. On the Mac GPU a whole multislice run was timed both ways (100 nm, 4096²): 83.3 against 82.3 ms per slice, 1% more.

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
- **Thermal vibration.** Atoms are static: one configuration, isolated-atom Kirkland factors, no Debye-Waller factor, so there is no thermal diffuse scattering (TDS). `scripts/phonon_effect.py` measures what this leaves out: rungs 4 and 5 of row (c) at 100 and 200 nm, static atoms against the mean of 12 frozen-phonon configurations with every atom displaced by a Gaussian of rms u = 0.05 or 0.1 Å per axis (Einstein model). It reports the error power over the shot noise of one tilt in the three bands, split into the part that stays as the number of configurations grows and the configuration-to-configuration scatter, and the change in transmission inside the 10 mrad aperture. A third case uses literature amplitudes, u = 0.12 Å for every atom but hydrogen and 0.16 Å for hydrogen (Herrero and Ramírez 2011, Phys. Rev. B 84, 224112). Results (`figs/phonon_effect/phonon_effect.json` and `phonon_effect_lit.json`, with the run logs), rung 5, as error power over the shot noise power of one tilt at 20 / 7 / 3 Å; rung 4 gives the same numbers to two figures:

| u | Thickness | Static against the thermal average (bias) | One configuration about the thermal average (var) | Transmission change |
|---|---|---|---|---|
| 0.05 Å | 100 nm | 0.000015 / 0.000013 / 0.000026 | 0.00092 / 0.0018 / 0.0043 | −0.02% |
| 0.05 Å | 200 nm | 0.000035 / 0.000032 / 0.000049 | 0.0023 / 0.0033 / 0.0062 | −0.04% |
| 0.1 Å | 100 nm | 0.00018 / 0.00017 / 0.00036 | 0.0034 / 0.0069 / 0.017 | −0.07% |
| 0.1 Å | 200 nm | 0.00047 / 0.00045 / 0.00067 | 0.0084 / 0.012 / 0.024 | −0.14% |
| 0.12 / 0.16 Å | 100 nm | 0.00037 / 0.00036 / 0.00083 | 0.0050 / 0.010 / 0.025 | −0.13% |
| 0.12 / 0.16 Å | 200 nm | 0.00098 / 0.00093 / 0.0015 | 0.012 / 0.018 / 0.035 | −0.25% |

Leaving out thermal vibration costs at most 0.15% of the shot noise of one tilt, 1.5% of the pass line. Three checks say the number is right. The transmission inside 10 mrad hardly moves: in an amorphous solid the static disorder already scatters out of the aperture what the thermal diffuse scattering would (the static elastic loss is 8.3% per 100 nm). At 3 Å the bias is the Debye-Waller damping of the contrast: (1 − DW)² over the band is 0.0012 of the signal power for u = 0.12 Å and 0.0038 for 0.16 Å, and we measure 0.0021 (100 nm) and 0.0029 (200 nm). The bias grows by 14 from u = 0.05 to 0.1 Å, close to the u⁴ of Debye-Waller damping. At 20 and 7 Å the bias is above Debye-Waller damping alone but stays under 0.001.

The mean of N configurations sits var / N from the thermal average, so frozen phonons only get closer than static atoms once N passes var / bias: 24 to 30 at 3 Å, 20 to 29 at 7 Å, 12 to 14 at 20 Å, for the literature amplitudes. On the L40S the static run takes 97 s and each configuration 101 s (both thicknesses in one pass), so that is 25 times the cost to remove an error already far below the shot noise. One configuration on its own is 24 to 30 times further from the thermal average than the static atoms at 3 Å. Each atom moves on its own (Einstein model), on one seed and one 1000 Å field.
- **Objective aperture.** The benchmark uses a 10 mrad aperture (70 µm on a Krios). `scripts/aperture_effect.py` re-images the saved rung 5 exit waves of `cell1000mip_rowc` (seeds 1 and 2) with 14.3 mrad (100 µm) and with no aperture, which here means everything up to the 26.5 mrad band limit. The electrons the run scatters past the band limit (removed by the band-limit absorptive term) are 0.6, 1.2, 2.5, 5.1, 10.7 and 22% of the zero-loss electrons at 25 to 800 nm. Without an aperture they still reach the camera, so a second no-aperture case adds them back. An electron scattered at height d above the mid-plane to angle θ lands displaced by r = θ(C_s θ² − Δf + d). The median displacement is 450 Å, but r passes through zero near √(Δf / C_s) = 33 mrad, so 3% land within 25 Å and 13% within 100 Å. Averaged over the ring of displacements and the depth of the slab, this landing kernel passes 0.4% of the 20 Å band and 0.1% of the 7 and 3 Å bands. A structured add-back (the map of where the electrons were lost, exp(−A_in)(1 − exp(−A)) from the projected band-limit and inelastic absorption, blurred by that kernel) differs from a flat background by under 2 × 10⁻⁹ of the shot noise, so the table uses the flat one. Results, coherent imaging (`figs/aperture_effect/`):

| Aperture | Zero-loss kept, 25 / 100 / 400 / 800 nm | L | Difference from 10 mrad / shot noise, 400 nm, 20 / 7 / 3 Å | Contrast scale, 400 nm | Left after the scale, 400 nm |
|---|---|---|---|---|---|
| 10 mrad | 0.915 / 0.700 / 0.239 / 0.057 | 280 nm | | | |
| 14.3 mrad | 0.920 / 0.717 / 0.263 / 0.069 | 300 nm | 0.016 / 0.014 / 0.017 | 0.91 | 0.008 / 0.011 / 0.014 |
| None, to 26.5 mrad | 0.929 / 0.744 / 0.303 / 0.089 | 331 to 340 nm | 0.052 / 0.032 / 0.035 | 0.79 | 0.011 / 0.013 / 0.017 |
| None, rest added back | 0.935 / 0.763 / 0.339 / 0.115 | 370 nm | 0.089 / 0.047 / 0.049 | 0.71 | 0.008 / 0.010 / 0.013 |

In the three bands the aperture only sets how many scattered electrons sit under the image as a flat background. The best-fit contrast scale equals the ratio of the mean intensities, ⟨I_10 mrad⟩ / ⟨I⟩, to three figures and is the same in every band; what is left after it stays under 0.017 of the shot noise of one tilt at every thickness. Every difference stays under the pass line, the largest being 0.089 at 400 nm and 20 Å with the add-back. At a fixed dose the open aperture keeps the band signal and adds background electrons, so the signal over shot noise of one tilt drops by the same scale: 0.92, 0.84, 0.71 and 0.50 of the 10 mrad value at 100, 200, 400 and 800 nm. With every elastic electron kept, L is the inelastic length of the cell, 370 nm, shorter than the 395 nm of ice because protein and membrane are denser. A Gaussian focal spread of 40 Å rms changes the aperture differences by under 15% at 20 Å and lowers what is left after the scale at 3 Å (0.013 to 0.008 at 400 nm); it also lowers the 3 Å signal power of the 10 mrad image by 8 to 10%, which the coherent benchmark leaves out. The aperture costs nothing on the GPU: one run serves every aperture up to the band limit, and re-imaging takes about 0.5 s per image on the Mac CPU (under 5 min for all 72 cases, with both add-backs). Following the electrons past 26.5 mrad explicitly needs finer pixels; raising the band limit to 0.95 of Nyquist does not work with this potential engine, because the aliased copy of the B-spline spreading grows from 6% of the amplitude at 2/3 of Nyquist to 67% at 0.95. The coherent differences are an upper bound on the 40 Å focal-spread ones in every case (the largest ratio of the two is 0.9985). `figs/aperture_effect/aperture_backup.png` is the slide version: the fraction kept, L, and the contrast relative to 10 mrad, above the band error against 10 mrad.

  `scripts/grid_aperture.py` reruns the whole grid without an aperture (seed 1 of rows (a), (b) and (c), every rung, 86 s on the Mac CPU). The electrons lost past the band limit are added back flat to the rungs that lose them (rungs 2, 4 and 5); the linear rungs 1 and 3 keep every electron by construction. The 10 mrad columns reproduce `grid.json`. At the pass line (10% of the shot noise of one tilt) three cells move by more than 10%: single scattering with a CTF per slab in row (c) drops from 134 to 120 nm at 7 Å and from 149 to 130 nm at 3 Å, and the two multislice rungs of row (b) move from under 25 nm to 25 nm at 3 Å. The linear models get worse without an aperture because they miss the flat background that dilutes the contrast of the real image: their error power in row (c) grows by 1.04 to 2.2 times at 200 to 800 nm, most at 800 nm. The rungs that lose electrons and get them back (strong phase projection and both multislice rungs) change by 0.53 to 1.3 times. Multislice in row (c) passes to 800 nm in every band at both apertures. At 30% of the shot noise the linear models of row (c) cross 12 to 23% earlier (at 3 Å, 348 to 268 nm for single scattering), and the multislice rungs of row (b) at 3 Å cross later (104 to 137 nm). Three more crossings move further: the strong phase projection of row (c) at 3 Å (100%: 187 nm to beyond 800 nm), the weak phase projection of row (c) at 7 Å (100%: beyond 800 nm to 396 nm) and the strong phase projection of row (b) at 20 Å (30%: beyond 800 nm to 385 nm). In these three the error changes by under 15%, but its curve runs nearly flat along the threshold, so the crossing itself is poorly defined. The tables are in `figs/aperture_effect/grid_aperturenone.md` and `grid_aperturenone.json`.
- **Inelastic model.** The mean free path of 395 nm comes from one measurement (Rice et al. 2018, bioRxiv 10.1101/302018) that agrees with Yonekura et al. 2006. The Z^0.5 scaling of the cross-section and the 10 Å delocalization are assumptions. The energy filter is perfect.
- **Mean free path cross-check.** For scattering outside 10 mrad, our multislice gives an elastic mean free path of 1.20 to 1.23 µm (the 64 Å column of water with ubiquitin, 0.05 Å pixels, 25 to 800 nm, two water seeds). First Born scattering with the interference between water molecules gives 1.21 µm (`talk/golden_tests/anchors.md`), and independent atoms give 1.13 µm at 0.94 g/cm³. So multislice agrees with first Born, and the structure of the water makes the path about 7% longer than for independent atoms. Rice et al. report 322 nm for "objective scattering" at 300 kV, which is shorter than even the total elastic mean free path of ice (645 nm for independent atoms). We have not resolved that difference.
- **Optics and detector.** Illumination is coherent and the detector is ideal unless set otherwise.
- **Not modeled.** Beam damage, beam-induced motion, drift, charging, the FIB damage layer, and platinum or support films. One frame is one forward run, so motion can be added later as one call per frame.
- **Rest-of-cell noise** is measured around one target only.
- **Water lattice, fixed.** The scene seeds its water on a grid of 3.16 Å cells (316 × 316 across 1000 Å) and then relaxes it. The first versions kept a weak memory of that grid with the same phase everywhere, so the grid reflections added up coherently through a thick lamella: in a 25 nm lamella the (316, 0) reflection was 30 times the diffuse level of its ring. Since scene commit 5bc0f16 (16:41 on 13 December), every row of the grid is shifted as a whole by a random fraction of a cell, so the phase of each reflection changes at random from row to row and nothing adds up. We checked the water of `cell1000` (seed 1, 25 nm about the mid-plane, oxygen positions binned on the 4096² grid). At (316, 0), (0, 316), (316, ±316), (632, 0) and (0, 632) the power is 0.1 to 5.3 times the median of its ring, within the scatter of a random speckle field, where single pixels reach about 10 times the median. The strongest spots left are at 125 Å and longer, and they come from the solutes, not the water. Every benchmark run uses the fixed water.
