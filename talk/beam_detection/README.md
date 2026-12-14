# Beam and detection slides

Scripts for the main slide "Beam and Detection: Effects by Priority" and the backup slides "Beam Effects: Coherent Wave Aberrations", "Beam Effects: Incoherence and CTF Variation", "Sample: Scan and Tilt Geometry" and "Detection: Detector Response Function" of the Biohub digital twin talk (Dec 15 2026).

Every effect is sized the same way. We take the saved rung 5 exit waves of the `cell1000` benchmark (`forward/runs/cell1000s_rowc/seed1`: multislice, atomic water, zero-loss attenuation, 300 kV, 0.244 Å pixels), form the image with the reference optics of the forward runs (3 µm underfocus at the mid-plane, Cs 2.7 mm, 10 mrad aperture, coherent), then form it again with one effect switched on. The error is the power spectrum of the difference in contrast, averaged near 20 Å (16 to 25 Å) and near 4 Å (3.2 to 5 Å), and divided by the counting noise of one tilt, P_count = 1/(D⟨I⟩) with D = 3 e/Å². These are the bands and the noise of `icefwd.metrics` and of the noise slide.

All parameters are in `common.py`, with a source or the word ESTIMATE next to each.

| Script | What it does | Output |
|---|---|---|
| `prep_waves.py` | Crops each saved exit wave to 2048² in Fourier space (all frequencies to 20 mrad), referenced to the mid-plane, so the aperture-limited intensity is exact and each image takes under a second | `$ICECORE_DATA/talk/beam_detection/waves/` |
| `effects.py --t <Å>` | Optical effects on one thickness: CTF left out, defocus errors, Cs, astigmatism, beam tilt, energy spread at 0.7 and 0.3 eV (3-point sum over defocus, equal to 7 points, and the envelope), illumination angle from 2 to 100 µrad (3 × 3 sum over tilts, within 0.5% of 7 × 7, and the envelope) | `effects/effects_t<t>.json` |
| `depth_of_field.py` | Focus change through the thickness: rung 1 against rung 3 from the saved slice spectra | `dof.json` |
| `geometry.py` | Defocus gradient across a tilted 1 µm field (field and ±60° series average) and the longer path at 60° (lamella 2t against t) | `geometry.json` |
| `effects_table.py` | Adds the image-level effects (detector MTF, magnification distortion, coincidence loss, aperture, filter slit) and collects every row | `effects_table.json` |
| `fig_ranked.py` | Main figure | `fig_ranked.png` |
| `fig_aberrations.py`, `fig_incoherence.py`, `fig_tilt.py`, `fig_detector.py` | Backup figures | `fig_*.png` |
| `build_slides.py` | Copies the five slides of the v02 deck and adds figures, equations, sketches, bullets and notes | `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_beam_detection_vNN.pptx` |
| `render.sh`, `one_slide.py` | Quick Look renders of each slide | |

Figures go to `Talks/2026_CZI_cryoET/beam_detection/`. Run the numerical scripts with any Python that has numpy, scipy and matplotlib (we used `/Users/cophus/repos/tempest/.venv/bin/python`), and `build_slides.py` with python-pptx (`/Users/cophus/miniconda3/bin/python3`). Nothing needs a GPU. Data paths follow `ICECORE_DATA` or the command line arguments. The whole chain runs in about three minutes on one CPU.

```bash
python prep_waves.py --index 0 1 2 3 4 5
for t in 1000 2000 4000; do python effects.py --t $t; done
python depth_of_field.py && python geometry.py && python effects_table.py
python fig_ranked.py && python fig_aberrations.py && python fig_incoherence.py && python fig_tilt.py && python fig_detector.py
python build_slides.py v01
```

## Findings

P_err / P_count at 200 nm, near 20 Å / near 4 Å (bars in the figure span 100 to 400 nm):

| Tier (proposal) | Effect | 20 Å | 4 Å |
|---|---|---|---|
| Version one | Magnification distortion, 0.5% over 1 µm | 3.1 | 1.2 |
| | Defocus and CTF left out | 1.6 | 1.2 |
| | Longer path at 60° | 0.65 | 0.33 |
| | Defocus gradient, 1 µm field, ±60° mean | 0.33 | 1.1 |
| Later, for 4 Å | Focus through the thickness | 0.024 | 1.3 |
| | Cs 2.7 mm | 0.056 | 1.1 |
| | Astigmatism 50 nm | 0.0074 | 0.33 |
| | Beam tilt 0.2 mrad | 6.8e-4 | 0.023 |
| | Detector MTF (Falcon 4i, estimate) | 0.0018 | 0.022 |
| | Objective aperture 10 mrad | 0.038 | 0.015 |
| | Coincidence loss 9% | 0.012 | 0.0047 |
| | Energy filter slit 15 eV | 3.2e-4 | 1.3e-4 |
| Negligible | Energy spread 0.7 eV (X-FEG) | 1.1e-7 | 8.5e-5 |
| | Illumination angle 2 µrad | 1.3e-8 | 3.0e-6 |

Tier rule: version one if P_err ≥ 0.1 P_count near 20 Å, later if P_err ≥ 1e-4 P_count near 4 Å (10⁴ averaged copies), negligible otherwise.

- Near 20 Å only magnification distortion, the CTF, the longer path at high tilt and the defocus gradient come within ten times the noise of one tilt. Magnification stays in version one for any distortion above 0.1% (0.30 at 0.1%).
- With measured coherence (0.7 eV, 2 µrad) both partial coherence terms are negligible. Simulators often assume 30 to 100 µrad (InSilicoTEM code, Parakeet), which cuts the 4 Å transfer by 40 to 99% and moves illumination into the later tier (exact sum at 50 µrad: 4.6e-3 / 0.27; at 100 µrad: 0.062 / 0.20).
- Multiplying the wave by a partial coherence envelope overstates the error near 20 Å by 60 to 390 times (100 to 400 nm, at 20 µrad) and understates it near 4 Å by 17 to 40%, because it also damps the interference between scattered beams. Summing images over 3 × 3 illumination angles and 3 defocus values is correct and costs 9 and 3 images.
- One defocus per tilt is adequate near 20 Å to about 0.5 µm of error. Near 4 Å the error of one tilt reaches its counting noise at 40 nm; a systematic comparison with 10⁴ copies needs 0.4 nm.
- Apart from multislice itself, each effect costs under 1% of a 200 nm run (one image formation is about one multislice slice, 800 slices for 200 nm). The longer path over ±60° costs 1.28 times more slices.

## Parameters and sources

Values and their sources are in `common.py`. Estimates (typical values, not from one source): 1 µm field, 1.5 Å detector pixel, 50 nm astigmatism, 0.2 mrad beam tilt, 0.5% magnification distortion, 2 µrad read as the 1/e semi-angle, 9% coincidence loss at 4 e/px/s (scaled from 17% at 8 e/px/s), detector MTF as sqrt(DQE / DQE(0)).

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
| Inelastic mean free path 395 nm | Rice et al., J Struct Biol 204:38 (2018) | 10.1016/j.jsb.2018.06.007 |
| Field size on lamellae | Hoffmann et al., Nat Commun 13:7435 (2022) | 10.1038/s41467-022-34997-w |
| Tilt range and step | Hagen et al., J Struct Biol 197:191 (2017) | 10.1016/j.jsb.2016.06.007 |

Unverified (not in Crossref, taken from the subagent's reading): Falcon 4i datasheet (DQE 0.92 / 0.72 / 0.50; document number DS0371 unconfirmed), Falcon 4i application note (17% coincidence loss at 8 e/px/s), Krios G4 datasheet (magnification distortion below 0.5%), K3 DQE(½ Nyquist) above 0.71 (facility web page), InSilicoTEM illumination 0.03 to 0.05 mrad (read in a GitHub fork of the code). No published MTF values were found for either camera.

## Limitations

- One exit wave per thickness, untilted. Tilt effects are applied to the untilted wave, except the longer path, which uses the nested lamella of twice the thickness.
- Sums over illumination angle assume the exit wave does not change with the small tilt (shifts below 0.1 Å through 400 nm).
- Image-level effects are applied analytically to the signal spectrum. The aperture and slit rows treat the extra electrons as a uniform background, which is an upper bound near 20 Å.
- The averaging threshold uses the full-field signal, which includes the solvent, so it overstates the error of one target.
