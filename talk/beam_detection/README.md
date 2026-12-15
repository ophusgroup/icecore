# Beam and detection slides

Scripts for the main slide "Beam and Detection: Effects by Priority" and the backup slides "Beam Effects: Coherent Wave Aberrations", "Beam Effects: Incoherence and CTF Variation", "Sample: Scan and Tilt Geometry" and "Detection: Detector Response Function" of the Biohub digital twin talk (Dec 15 2026).

Every effect is sized the same way. We take the saved rung 5 exit waves of the `cell1000` benchmark (`forward/runs/cell1000s_rowc/seed1`: absorptive multislice, that is multislice plus an absorptive potential that removes the electrons a zero-loss filter rejects; atomic water, 300 kV, 0.244 Å pixels), form the image with the reference optics of the forward runs (3 µm underfocus at the mid-plane, Cs 2.7 mm, 10 mrad aperture, coherent), then form it again with one effect switched on. The error is the power spectrum of the difference in contrast, averaged over the deck bands 20 Å (16 to 25 Å), 7 Å (5.6 to 8.75 Å) and 3 Å (2.4 to 3.75 Å), and reported as error power / shot noise power of one tilt, with the shot noise P_shot = 1/(D⟨I⟩) and D = 3 e/Å² (deck convention, `talk/deck/CONVENTIONS.md` and `FEEDBACK.md`). The 3 Å band lies inside the 10 mrad aperture (0.42 against 0.51 Å⁻¹).

All parameters are in `common.py`, with a source or the word ESTIMATE next to each.

| Script | What it does | Output |
|---|---|---|
| `prep_waves.py` | Crops each saved exit wave to 2048² in Fourier space (all frequencies to 20 mrad), referenced to the mid-plane, so the aperture-limited intensity is exact and each image takes under a second | `$ICECORE_DATA/talk/beam_detection/waves/` |
| `effects.py --t <Å>` | Optical effects on one thickness: CTF left out, defocus errors, Cs, astigmatism, beam tilt, energy spread at 0.7 and 0.3 eV (3-point sum over defocus, equal to 7 points, and the envelope), illumination angle from 2 to 100 µrad (3 × 3 sum over tilts, within 0.5% of 7 × 7, and the envelope) | `effects/effects_t<t>.json` |
| `depth_of_field.py` | Focus change through the thickness: rung 1 against rung 3 from the saved slice spectra | `dof.json` |
| `geometry.py` | Defocus gradient across a tilted 1 µm field (field and ±60° series average) and the longer path at 60° (lamella 2t against t) | `geometry.json` |
| `effects_table.py` | Adds the image-level effects (detector MTF, magnification distortion, coincidence loss, aperture, filter slit) and collects every row; `mag_particle` is the magnification error left after aligning each 30 nm particle | `effects_table.json` |
| `check_spatial_nodes.py` | Convergence of the sum over illumination angles with the number of Gauss-Hermite nodes, on the saved 200 nm wave | printed |
| `check_spare.py` | Spare width of every wrapping line in the piece, each run in its own font (Cambria Math from PowerPoint), and the smallest text per slide | printed |
| `energy_filter.py` | Slit width sweep (no filter, 30, 20, 15, 10, 5 eV) and shifted windows (ZLP drift, non-isochromaticity) on one saved wave, about 7 s per thickness | `energy_filter_t<t>.json` |
| `chromatic_distortion.py` | Energy filter chromatic distortion of a 20 eV slit image: smearing by the ZLP width and shift of the passed losses (ESTIMATE) | `chromatic_distortion_t<t>.json` |
| `check_onset.py` | Slit sweep with the losses starting at 6 to 7.5 eV | `energy_onset_t<t>.json` |
| `fig_energy_filter.py` | Energy filter slide figure: error and signal over the shot noise of one tilt against slit width | `fig_energy_filter.png` |
| `spatial_sum.py` | The sum over illumination angles with 15 × 15 nodes for 20 to 100 µrad, one thickness and angle per call (about 23 s each) | `effects/spatial_t<t>.json` |
| `fig_ranked.py` | Main figure | `fig_ranked.png` |
| `fig_aberrations.py`, `fig_incoherence.py`, `fig_detector.py` | Backup figures. The first two share one axes layout (`common.error_figure`): error spectrum over shot noise against resolution, each point the mean over ±25% in frequency, the band width, so the curves at 20, 7 and 3 Å equal the band values | `fig_*.png` |
| `fig_tilt.py` | Tilt backup figure of v03 (N_max version). Slide 4 now belongs to the slide-tilt session; this script still expects the old 4 Å band and is not rerun | `fig_tilt.png` |
| `build_slides.py` | Copies the five slides of the v02 deck and adds figures, equations, sketches, bullets and notes | `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_beam_detection_vNN.pptx` |
| `render.sh`, `one_slide.py` | Quick Look renders of each slide | |

Slide text follows the v04 review (`talk/deck/FEEDBACK.md`, rules 11 to 20): two plain sentences under the title (the tier definition on the main slide, the compute cost on every slide), figures and equations in the middle, and one take-home line at the bottom. Notes are short fragments without empty lines. v06 (accuracy review): every time names its GPU and what it counts; "of one tilt" after every "shot noise"; real subscripts (C_s) in slide text and figures, words in the notes; band names as on the scoring slide (20 Å shape, 7 Å helices, sheets, 3 Å side chains); plain numbers in the notes. v07 (Colin's v06 notes): CTF, MTF and C_s defined at first use, the tier line says pixel by pixel, the take-home on the main slide is two lines, slides named by title in the notes, no Mac numbers.

Figures go to `Talks/2026_CZI_cryoET/beam_detection/`. Run the numerical scripts with any Python that has numpy, scipy and matplotlib (we used `/Users/cophus/repos/tempest/.venv/bin/python`), and `build_slides.py` with python-pptx (`/Users/cophus/miniconda3/bin/python3`). Nothing needs a GPU. Data paths follow `ICECORE_DATA` or the command line arguments. The whole chain runs in about three minutes on one CPU.

```bash
python prep_waves.py --index 0 1 2 3 4 5
for t in 1000 2000 4000; do python effects.py --t $t; done
python depth_of_field.py && python geometry.py && python effects_table.py
for a in 0.02 0.03 0.05 0.1; do python spatial_sum.py --t 2000 --alpha $a; done
for t in 1000 4000; do python spatial_sum.py --t $t --alpha 0.02; done
python fig_ranked.py && python fig_aberrations.py && python fig_incoherence.py && python fig_detector.py
python build_slides.py v01
```

## Findings

Error power / shot noise power of one tilt, 200 nm lamella, in the 20 / 7 / 3 Å bands; the figure bars span 100 to 400 nm. Pass line (a proposal): 10%, and 10% / N when N particles are averaged.

| Tier (proposal) | Effect | 20 Å | 7 Å | 3 Å |
|---|---|---|---|---|
| Above 10% at 20 Å | Magnification distortion, 0.5% over 1 µm | 3.1 | 1.1 | 1.1 |
|  | Defocus and CTF left out | 1.6 | 0.98 | 1.1 |
|  | Longer path at 60° | 0.65 | 0.34 | 0.30 |
|  | Defocus gradient, 1 µm field, ±60° mean | 0.33 | 0.83 | 1.0 |
| Above 10% at 7 Å | Focus through the lamella | 0.024 | 0.33 | 1.1 |
| Above 10% at 3 Å | Cs 2.7 mm left out | 0.056 | 0.080 | 1.3 |
|  | Astigmatism 50 nm | 0.0074 | 0.062 | 0.73 |
| Below 10% in all bands | Beam tilt 0.2 mrad | 6.8e-4 | 0.0042 | 0.089 |
|  | Detector blur, MTF (Falcon 4i, estimate) | 0.0008 | 0.0026 | 0.015 |
|  | Objective aperture 10 mrad | 0.038 | 0.015 | 0.014 |
|  | Coincidence loss 9% | 0.012 | 0.0046 | 0.0043 |
|  | Energy spread 0.7 eV (X-FEG) | 1.1e-7 | 5.3e-6 | 6.0e-4 |
|  | Energy filter slit 15 eV | 3.2e-4 | 1.3e-4 | 1.2e-4 |
|  | Illumination angle 2 µrad | 1.3e-8 | 3.4e-7 | 8.1e-6 |

Tier rule (a proposal): the coarsest band where the error at 200 nm reaches the 10% line. Signal over shot noise of one tilt (full field) is 1.45 / 0.57 / 0.53 at 200 nm, so the 10% line sits a decade below the signal at 20 Å and five times below it at 7 and 3 Å.

- At 20 Å only magnification distortion, the CTF, the longer path at high tilt and the defocus gradient reach 10%. Magnification is above the line for any distortion above 0.1% (0.30 at 0.1%).
- Beam tilt is borderline at 3 Å (0.089, 0.069 to 0.074 at 100 and 400 nm). The 3 Å values of the CTF, magnification and gradient near 1 are the error of leaving the effect out completely.
- Energy spread: X-FEG 0.0006 at 3 Å, cold FEG 0.00003. The measured illumination angle, 2 µrad, gives 0.000008. Simulators often assume 30 to 100 µrad (InSilicoTEM code, Parakeet): 0.18 / 0.43 / 0.53 at 3 Å for 30 / 50 / 100 µrad, and 0.39 at 7 Å for 100 µrad (200 nm).
- The 3 × 3 node sum over illumination angles in `effects.py` is converged at 2 µrad (same as 7 × 7) and at 20 µrad (within 1%), but not at 3 Å for 30 to 100 µrad, where the phase changes by several radians between nodes: at 100 µrad it gave 0.15 against 0.53 with 15 × 15 or 19 × 19 nodes (`check_spatial_nodes.py`). The v07 slides and the incoherence figure use the 15 × 15 values from `spatial_sum.py`; the 3 × 3 values stay in `effects_t<t>.json`. The ranked chart uses 2 µrad and did not change.
- Multiplying the wave by a partial coherence envelope overstates the 20 Å error 57 / 122 / 388 times (100 / 200 / 400 nm, at 20 µrad) and understates the 3 Å error by 13 / 24 / 42%, against the converged sum over angles, because it also damps the interference between scattered beams. At 30 to 100 µrad the envelope and the sum agree within 15% at 3 Å (200 nm). Summing images over illumination angles and 3 defocus values costs one FFT pair per image: 9 images at the measured angle, more at the large angles.
- The error compares images pixel by pixel, so it counts rigid shifts. 0.5% magnification anisotropy (±0.25% per axis) moves features up to 18 Å at the corners of the 1 µm field. Aligning each 30 nm particle removes the shift and leaves 0.007 / 0.022 / 0.11 of the shot noise of one tilt at 20 / 7 / 3 Å (200 nm), still at the line at 3 Å.
- Defocus error at the 10% line: 95 nm at 20 Å, 27 nm at 7 Å, 6 nm at 3 Å (interpolated from the defocus scan of `effects.py`).
- Phase error δ uniform over a band at the 10% line: δ < 0.26 / 0.42 / 0.43 rad at 20 / 7 / 3 Å (δ² P_sig / P_shot = 0.1).
- Isolated atoms. All the errors here come from the `cell1000s_rowc` exit waves, made before the bonding correction, and were not rerun. Between the forward runs `cell1000s_rowc` and `cell1000mip_rowc` (100 to 400 nm, 20 / 7 / 3 Å bands, over the shot noise of one tilt) the errors of rungs 1 to 3 fall by 5 to 23% and the signal power by 5 to 14%. At 200 nm a 25% rise would move two rows up a tier: beam tilt at 3 Å (0.089 to 0.111) and spherical aberration at 7 Å (0.0805 to 0.1006); a 25% fall moves none. The correction lowers the errors: scaled by the signal power (ESTIMATE), beam tilt is 0.084 and spherical aberration at 7 Å 0.071, so no tier changes.
- Onset of the losses (check_onset.py). The Selectris application note v2.1 says the plasmon peak starts around 6 to 7 eV; the sweep uses 7.5 eV. With 7 to 6 eV a 20 eV slit costs 0.0018 to 0.0029 at 200 nm and 0.0048 to 0.0076 at 400 nm (7.5 eV: 0.0013 and 0.0035), so the slide says "under 1%", which holds for a centered slit at every onset and thickness (100 to 400 nm). With the window off by the 1.5 eV drift limit a 20 eV slit costs up to 0.0058 at 200 nm and 0.014 at 400 nm (6 eV onset). The plots use 7.5 eV. A 15 eV slit then passes a few losses, at most 0.0011 at 400 nm; a centered 10 eV slit passes none.
- Chromatic distortion (chromatic_distortion.py, ESTIMATE). The application note defines it as electrons of different energies landing at different positions on the camera; neither document gives the energy range of the percentage. Taken as a fraction of the distance from the center of a 1 µm field, 200 nm, 3 Å, X-FEG: Selectris 0.039 if reached over 10 eV, 0.0041 over 20 eV; Selectris X 0.0003 or less; cold FEG 0.0024 or less. The 0.7 eV width of the ZLP smearing the whole image gives almost all of it; the passed losses give at most 0.0007 (20 Å).
- Layout for PowerPoint for Mac (14 Dec, CONVENTIONS): content above 6.12 in, one take-home line in the box "Take home" at top 6.24 in, height 0.56 in (standard Wingdings bullet line, as in talk/mip); top lines with at least 1 in of spare width; equation and definition boxes with word wrap off; sub- and superscripts cover the whole token (mx in build_slides.py); no math italic codepoints; smallest text 13 pt. Slide 4 (tilt) is superseded by the tilt_geometry piece and was not changed.
- Energy filter (slide 6 of the piece, Beam Effects: Energy Filter). A slit centered on the ZLP passes losses up to half its width. Loss spectrum: one Drude peak at 21 eV with a sharp onset at 7.5 eV, width 14 eV fitted so that 9.2% of losses fall between 7.5 and 10 eV, the ratio of Rice's L_in at 15 and 20 eV (estimate). Passed electrons keep the elastic contrast, imaged at their chromatic defocus with a Lorentzian angular spread cut at 5 mrad (the physics_ladder inelastic_leak.py model). Error / shot noise of one tilt at 200 nm, 20 / 7 / 3 Å: no filter 0.15 / 0.094 / 0.084 (0.29 / 0.20 / 0.17 at 400 nm), 30 eV 0.014 / 0.011 / 0.010, 20 eV 0.0013 / 0.0010 / 0.0010 (physics ladder 0.0011 / 0.0009 / 0.0010), 15 eV and narrower none by construction. Signal / shot noise power at 200 nm falls from 1.45 / 0.57 / 0.53 (zero-loss) to 1.13 / 0.33 / 0.32 with no filter. Shifting the window by up to 2.5 eV (drift or non-isochromaticity, whole field) costs at most 0.4% of the shot noise of one tilt at 400 nm; a 5 eV slit loses 0.04% of the ZLP at 1.5 eV drift and 50% at 2.5 eV. Filter limits are from the Thermo datasheet DS0352, filter performance table, read directly (Selectris / Selectris X): non-isochromaticity 1.0 / 0.3 eV, ZLP stability ±1.5 eV per 24 h, minimum slit 2 / 1 eV, geometric distortion 0.5 / 0.1%, chromatic distortion 0.4 / 0.1% at 300 kV (X: 0.2% at 200 kV). GIF Quantum, 1.5 to 2.75 eV, was seen only on a secondary page and is not on the slide. The 15 eV row of the ranked chart keeps its older estimate (3% of plasmon losses as a flat background, Himes and Grigorieff 2021). `effects_table.json` has the rows `slit_20eV` and `no_filter`, not drawn in the chart.
- Cost, on one L40S GPU, from forward's HPC table (`forward/hpc_times.json`): one slice of absorptive multislice with lookup-table potentials, 4096² pixels, 2.5 Å thick, in the benchmark cell, takes 43 ms; a multiply in Fourier space is one FFT pair, 4 ms or less per 4096² image (the propagation step, an upper bound); a 200 nm image is 800 slices, 34 s. The tilt slice ratio comes from `talk/tilt_geometry/numbers.json`. Apart from multislice itself, every effect costs under one slice per image. Tilt geometry with rotated atoms (200 nm lamella, 800 nm field, 41 tilts over ±60°) needs 4.2 times the slices of 41 untilted lamellae; the path through the slab alone, t / cos θ, is 1.28 times.

## Parameters and sources

Values and their sources are in `common.py`. Estimates (typical values, not from one source): 1 µm field, 1.0 Å detector pixel (the 3 Å band reaches 2.4 Å, so pixels must be 1.2 Å or less; 3 Å then sits at 0.67 of Nyquist, DQE about 0.65), 50 nm astigmatism, 0.2 mrad beam tilt, 0.5% magnification distortion, 2 µrad read as the 1/e semi-angle, 9% coincidence loss at 4 e/px/s (scaled from 17% at 8 e/px/s), detector MTF as sqrt(DQE / DQE(0)).

Volume, page and year of every paper below were checked in Crossref on 2026-12-13. The numbers taken from inside each paper were read by a research subagent, not by this session.

| Value | Reference | DOI |
|---|---|---|
| Cs, Cc 2.7 mm; illumination 1 to 2 µrad; astigmatism under 7 nm after stigmation | Glaeser et al., Ultramicroscopy 222:113213 (2021) | 10.1016/j.ultramic.2021.113213 |
| Energy spread 0.71 eV X-FEG, 0.28 eV cold FEG; HT and lens stability | Nakane et al., Nature 587:152 (2020) | 10.1038/s41586-020-2829-0 |
| Astigmatism 20 to 220 nm in tilt series | Mastronarde, J Struct Biol 216:108057 (2024) | 10.1016/j.jsb.2023.108057 |
| Beam tilt up to about 0.25 mrad | Zivanov et al., eLife 7:e42166 (2018) | 10.7554/elife.42166 |
| Beam tilt 0.10 mrad | Eisenstein et al., Nat Methods 20:131 (2023) | 10.1038/s41592-022-01690-1 |
| Illumination 0.1 mrad in Parakeet | Parkhurst et al., Open Biol 11:210160 (2021) | 10.1098/rsob.210160 |
| Magnification distortion 0.5 to 2.7% | Grant & Grigorieff, J Struct Biol 192:204 (2015); Zivanov et al., IUCrJ 7:253 (2020); Dickerson et al., Ultramicroscopy 256:113883 (2024) | 10.1016/j.jsb.2015.08.006; 10.1107/s2052252520000081; 10.1016/j.ultramic.2023.113883 |
| Slit 15 eV passes about 3% of ice plasmon losses | Himes & Grigorieff, IUCrJ 8:943 (2021), from Du & Jacobsen, Ultramicroscopy 184:293 (2018) | 10.1107/s2052252521008538; 10.1016/j.ultramic.2017.10.003 |
| Inelastic mean free path L_in = 395 nm with a 15 eV slit (435 nm with 20 eV; total zero-loss attenuation length L = 322 nm with a 20 eV slit and 100 µm aperture, not used here) | Rice et al., J Struct Biol 204:38 (2018) | 10.1016/j.jsb.2018.06.007 |
| Field size on lamellae | Hoffmann et al., Nat Commun 13:7435 (2022) | 10.1038/s41467-022-34997-w |
| Tilt range and step | Hagen et al., J Struct Biol 197:191 (2017) | 10.1016/j.jsb.2016.06.007 |

Unverified (not in Crossref, taken from the subagent's reading): Falcon 4i datasheet (DQE 0.92 / 0.72 / 0.50; document number DS0371 unconfirmed), Falcon 4i application note (17% coincidence loss at 8 e/px/s), Krios G4 datasheet (magnification distortion below 0.5%), K3 DQE(½ Nyquist) above 0.71 (facility web page), InSilicoTEM illumination 0.03 to 0.05 mrad (read in a GitHub fork of the code). No published MTF values were found for either camera.

## Limitations

- One exit wave per thickness, untilted. Tilt effects are applied to the untilted wave, except the longer path, which uses the nested lamella of twice the thickness.
- Sums over illumination angle assume the exit wave does not change with the small tilt (shifts below 0.1 Å through 400 nm).
- Image-level effects are applied analytically to the signal spectrum. The aperture and slit rows treat the extra electrons as a uniform background, which is an upper bound near 20 Å.
- The error and signal are full-field band means, which include the solvent, so the error relative to one target can be lower.
