# Beam and detection slides

Scripts for the main slide "Beam and Detection: Effects by Priority" and the backup slides "Beam Effects: Coherent Wave Aberrations", "Beam Effects: Incoherence and CTF Variation", "Sample: Scan and Tilt Geometry" and "Detection: Detector Response Function" of the Biohub digital twin talk (Dec 15 2026).

Every effect is sized the same way. We take the saved rung 5 exit waves of the `cell1000` benchmark (`forward/runs/cell1000s_rowc/seed1`: multislice, atomic water, zero-loss attenuation, 300 kV, 0.244 Å pixels), form the image with the reference optics of the forward runs (3 µm underfocus at the mid-plane, Cs 2.7 mm, 10 mrad aperture, coherent), then form it again with one effect switched on. The error is the power spectrum of the difference in contrast, averaged near 20 Å (16 to 25 Å) and near 4 Å (3.2 to 5 Å), and divided by the counting noise of one tilt, P_count = 1/(D⟨I⟩) with D = 3 e/Å². These are the bands and the noise of `icefwd.metrics` and of the noise slide.

All parameters are in `common.py`, with a source or the word ESTIMATE next to each.

| Script | What it does | Output |
|---|---|---|
| `prep_waves.py` | Crops each saved exit wave to 2048² in Fourier space (all frequencies to 20 mrad), referenced to the mid-plane, so the aperture-limited intensity is exact and each image takes under a second | `$ICECORE_DATA/talk/beam_detection/waves/` |
| `effects.py --t <Å>` | Optical effects on one thickness: CTF left out, defocus errors, Cs, astigmatism, beam tilt, energy spread (7-point sum over defocus and the envelope), illumination angle (5 × 5 sum over tilts and the envelope; 3 × 3 already agrees to 0.5%) | `effects/effects_t<t>.json` |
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

- Near 20 Å only the CTF, the defocus gradient across a tilted field, the longer path at high tilt and magnification distortion come within ten times the noise of one tilt. Near 4 Å nearly every effect is above the noise of 10⁴ averaged copies.
- Multiplying the wave by a partial coherence envelope overstates the error near 20 Å by 60 to 390 times (100 to 400 nm) and understates it near 4 Å by 17 to 40%, because it also damps the interference between scattered beams. Summing images over 3 × 3 illumination angles and 3 defocus values is correct (within 0.5% of 7 × 7 and 7) and costs 9 and 3 images.
- One defocus per tilt is adequate near 20 Å to about 0.5 µm of error. Near 4 Å the error of one tilt reaches its counting noise at 40 nm.

## Limitations

- One exit wave per thickness, untilted. Tilt effects are applied to the untilted wave, except the longer path, which uses the nested lamella of twice the thickness.
- Sums over illumination angle assume the exit wave does not change with the small tilt (shifts below 0.1 Å through 400 nm).
- Image-level effects are applied analytically to the signal spectrum. The aperture and slit rows treat the extra electrons as a uniform background, which is an upper bound near 20 Å.
- The averaging threshold uses the full-field signal, which includes the solvent, so it overstates the error of one target.
