# forward: TEM forward models of cellular lamellae

A ladder of TEM forward models, from cheap to accurate, run on one atomic scene milled into
nested lamellae of 25, 50, 100, 200, 400 and 800 nm about a common mid-plane (z = 4000 Å).
Each rung is scored on model error, noise and compute cost. 300 kV, TEM only.

## The ladder

All rungs share the same slice potentials, optics and mid-plane defocus reference.

| Rung | Model | Assumes |
|---|---|---|
| 1 | Projected potential, weak phase: I = 1 + 2σV ⊗ sin χ | Single scattering, no depth of field, no amplitude loss |
| 2 | Projected potential, phase grating exp(iσV − A/2), then CTF | Projection (no depth of field) but all orders of scattering in one plane |
| 3 | Single scattering with a CTF per slab: I = 1 + 2σ Σ_s V_s ⊗ sin(χ + πλq²(z_mid − z_s)) | Linear in the potential, correct depth of field |
| 4 | Multislice, 2.5 Å slices, band-limit absorptive term (reference) | Elastic, projection within each slice, independent atoms, static atoms |
| 5 | Rung 4 plus zero-loss attenuation for energy-filtered imaging | Inelastic loss as a per-atom absorptive potential with a delocalised profile |

Rung 5 parameters live in `icefwd/potential.py` (`InelasticModel`). The defaults are:

- The mean free path is 395 nm, from Rice et al. 2018, bioRxiv 10.1101/302018 (J. Struct. Biol. 2018). They measured it on a Titan Krios at 300 kV with a BioQuantum filter and a 100 µm objective aperture, and it agrees with the 400 nm of Yonekura et al. 2006.
- The per-atom cross-section scales as Z^0.5. This is an assumption.
- The delocalisation is a 10 Å rms Gaussian. This is also an assumption.

Rung 5 changes the noise (fewer electrons) far more than it changes the contrast.

Optics defaults (`icefwd/optics.py`): Cs 2.7 mm, 3 µm underfocus at the lamella
mid-plane, 10 mrad objective aperture, coherent illumination. Focal spread and illumination angle are parameters, off by default. Underfocus is
positive, and atoms image dark at low frequency.

## Scenes

- **Stand-in** (`icefwd/standin.py`): periodic water boxes with a few PDB complexes, a 20S proteasome at the mid-plane. Used for development and the golden tests.
- **Cell model** (`icefwd/realscene.py`): the scene session's `cellscene.Scene` (`../scene/`), imported read-only. `RealScene` streams `Scene.iter_slabs` for one water seed. `TargetOnlyScene` keeps only the reference target (default the 20S proteasome on the mid-plane) and fills the rest with the same bulk water, carved only around the target. Full minus target-only cancels the water and leaves the rest of the cell, which is how the rest-of-cell noise is measured.
- The benchmark uses `cell1000` (1000 × 1000 Å, 8000 Å deep) on a 4096² grid (0.244 Å pixels). 4096² FFTs run 3× faster than 4000² on MPS.

## Numerics

- **Potential engine.** It uses a Fourier-space lookup table (`icefwd/potential.py`). Atoms of one slice are spread onto the grid with a cubic B-spline (16 adds per atom). Each species then gets one real FFT, which is multiplied by the Kirkland projected scattering factor divided by the B-spline transfer function. The cost per slice is a few FFTs plus 16 adds per atom, whatever the atom count.
- **Projection.** Infinite projection: each atom sits wholly in the slice holding its centre, as in abTEM. The potential is band-limited to the 2/3-Nyquist disc.
- **Band-limit absorptive term.** A band-limited multislice never generates scattering beyond 2/3 Nyquist, so it under-attenuates. Each atom therefore carries an imaginary potential a(r) = σ²[v(r)² − v_bl(r)²], the second-order amplitude loss to those angles, whose integral is the elastic cross-section beyond the band limit. Inside a real objective aperture those electrons are lost anyway.
- **Pixel 0.25 Å, slice 2.5 Å.** The slice must divide 125 Å so that every lamella face is a slice boundary. See the pixel study below.
- **One pass for all lamellae.** One pass from the top of the thickest lamella builds each slice once. Rungs 1 to 3 accumulate per shell and are summed into lamellae at the end. Rungs 4 and 5 carry one wave per lamella, launched at its top face. One pass is one frame on one scene state, so per-frame displaced scenes (beam-induced motion) mean one call per frame.
- **Hardware.** Everything runs in float32 on Apple MPS, about 40× faster than CPU for 4096² FFTs.

## Pixel and slice study (`scripts/pixel_study.py`, `scripts/slice_convergence.py`)

A 64 × 64 Å column of water with ubiquitin at the mid-plane, run at nested thicknesses with each pixel size. The reference is the 0.05 Å run with the absorptive term. "Transmission" is the intensity inside the 10 mrad aperture. "Image" is the rms of the contrast difference over the rms of the reference contrast. Values are for 800 nm unless a range is given.

| Pixel (Å) | Transmission, no term | Transmission, with term | Image, with term (25 to 800 nm) | Seconds per slice, 1024 Å field |
|---|---|---|---|---|
| 0.0625 | +1.5% | −0.09% | 0.01% to 0.19% | 0.95 |
| 0.125 | +5.7% | −0.06% | 0.11% to 1.4% | 0.20 |
| 0.25 | +21% | −0.22% | 0.8% to 8.7% | 0.034 |
| 0.5 | +63% | −5.1% | 3.9% to 30% | 0.013 |

Without the term, a coarse pixel lets too much intensity through the aperture: at 0.25 Å the 800 nm transmission is 21% too high. The term brings 0.25 Å to within 0.22% and 0.32 Å to within 0.34%. The image error grows with thickness and does not fall when the term is added, so it comes from the band limit on the elastic wave and not from the missing flux. 0.25 Å costs about 45× less than 0.05 Å per slice.

Slice thickness, at 0.25 Å, against 0.625 Å slices:

| Slice (Å) | Image error, 25 to 800 nm | Mean intensity change at 800 nm |
|---|---|---|
| 1.25 | 0.37% to 0.65% | 0.14% |
| 2.5 | 0.96% to 1.5% | 0.24% |
| 5 | 2.3% to 3.1% | 0.29% |

## Running

Large outputs go to `$ICECORE_DATA/forward` (default `~/data/icecore/forward`).

```bash
pytest forward/tests -q                                   # golden tests vs abTEM (needs abtem)
python forward/scripts/pixel_study.py                     # pixel-size study (engine + abTEM)
python forward/scripts/fig_pixel_study.py
python forward/scripts/run_ladder.py --scene standin --footprint 256 --pixel 0.25 --seeds 0 1
python forward/scripts/analyze_ladder.py standin_F256_px0.25_dz2.5 --dose 3
python forward/scripts/cost_benchmark.py --scene standin --footprint 256 --pixel 0.25
python forward/scripts/fig_ladder.py standin_F256_px0.25_dz2.5
python forward/scripts/slice_convergence.py
python forward/scripts/slice_cost.py --footprint 1024
```

Run scripts with `forward/` on `PYTHONPATH`, or from inside `forward/`.

## Metrics

- **Contrast.** Images are in contrast units c = I/⟨I⟩ − 1.
- **Power spectra.** Spectra are per unit area (Å²), so they do not depend on pixel size.
- **Model error.** For a rung, the error is the PSD of (c_rung − c_multislice) on the same scene state, together with the FRC between the two.
- **Shot noise.** A white PSD of 1/(D⟨I_zlp⟩), with D the dose per tilt (default 3 e/Å²) and ⟨I_zlp⟩ the mean zero-loss intensity of rung 5. For a real detector, divide by DQE(q).
- **Solvent noise.** The same solutes are imaged with two water seeds: PSD((c₀ − c₁)/√2), and the cross-spectrum is the signal.

## Golden tests (`tests/test_golden.py`)

| Test | Result |
|---|---|
| Kirkland table, tempest vs abTEM | identical |
| Potential vs exact structure-factor sum (0.125 Å) | 2e-4 to half band, 3e-3 to 3/4, 2e-2 to full band |
| Potential vs abTEM in the imaging band (q < 0.51/Å, 0.05 Å) | 9e-4 (infinite), 2e-3 (finite) |
| Exit wave vs abTEM, 20 Å water + protein, 0.05 Å | 1e-3 for q < 0.5/Å, 5e-3 for 0.5 to 1/Å |
| Weak-phase limit and defocus sign | pass |
| Nested lamellae in one pass vs one run per lamella, rungs 1 to 4 | identical to 1e-5 |

abTEM's infinite projection loses potential power at high frequency on coarse grids. `integrals.py` `sinc()` divides by sin(k)/k with k in cycles per pixel, so the factor π is missing, and the bilinear spreading is never corrected. At 0.125 Å its power at 2/3 Nyquist is 0.55 of the exact value. The tests therefore compare against abTEM inside the imaging band and against an exact sum across the whole band.

## What is approximate or unverified

- **Independent neutral atoms.** Kirkland scattering factors, with no bonding or charge transfer. Atoms are frozen in one configuration per frame, with no thermal smearing beyond the scene's own positional jitter.
- **The reference is converged, not exact.** At 0.25 Å pixels and 2.5 Å slices, the multislice image differs from 0.05 Å pixels by 0.8% (25 nm) to 8.7% (800 nm) rms, and from 0.625 Å slices by 1.0% to 1.5%. In power that is under 1% of the signal. It was checked on a 64 Å column, not on the full scene.
- **abTEM agreement is checked on small boxes only** (24 × 24 × 20 Å). Agreement at 800 nm relies on the convergence studies above.
- **Band-limit absorptive term.** This is a second-order (weak-scattering) estimate per atom. It fixes the transmitted intensity (within 0.35% up to 0.32 Å pixels) but not the band-limit error in the image.
- **Inelastic model (rung 5).** Λ_in = 395 nm comes from one measurement (Rice et al. 2018), which agrees with Yonekura 2006. The Z^0.5 scaling and the 10 Å delocalisation are assumptions. The energy filter is perfect: all inelastic electrons are removed, and none are imaged.
- **Mean free path cross-check.** Multislice gives an out-of-aperture elastic mean free path of about 1.2 µm in the stand-in. Rice 2018 report 322 nm for "objective scattering" at 300 kV. An elastic-only loss cannot be shorter than the total elastic mean free path of ice, 645 nm (independent atoms, 0.94 g/cm³), so the two definitions differ in a way not yet resolved.
- **Optics and detector.** Coherent illumination; focal spread and illumination angle are available but off. Ideal detector (DQE 1) unless `--dqe` is set. No MTF.
- **Not modelled.** Beam damage, beam-induced motion, drift, charging, the FIB damage layer, platinum and support films. One frame is one forward run, so motion can be added as one call per frame.
- **Noise model.** Shot noise is per tilt at 3 e/Å² (Poisson, analytic white PSD). Solvent noise comes from two water seeds. Rest-of-cell noise is measured in a window around one target (the 20S proteasome on the mid-plane).

