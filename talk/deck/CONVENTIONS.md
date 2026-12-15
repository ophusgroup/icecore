# Names and numbers shared by all slides

The talk deck is assembled from the pieces by `assemble.py`. A quantity should have the same name, symbol and value on every slide. This list was set on 13 December 2026 from the conflicts the synthesis session found, and revised the same evening from Colin's review of v03 (see FEEDBACK.md, which also has the rules for writing).

## Names

| Quantity | Use | Not |
|---|---|---|
| Noise we compare against | shot noise of one tilt (Poisson noise of a 3 e/Å² energy-filtered image) | counting noise |
| Error axis on every plot | error / shot noise: error power over shot noise power of one tilt, in a named band, log scale | N_max axes, error / signal, error / noise without saying which |
| Pass line (proposal) | 10% of the shot noise of one tilt; for an average of N particles, 10% / N; always written out in full ("under 10% of the shot noise of one tilt", never "under 10%") | N_max, fixed counts such as 10⁴ copies |
| Resolution bands | 20 Å (shape, detection; 16 to 25 Å), 7 Å (helices as rods, sheets as plates; 5.6 to 8.75 Å), 3 Å (side chains, residue register; 2.4 to 3.75 Å). Three bands only (Colin, 14 Dec); 4.5 Å strand separation is noted, not scored | near 4 Å, near 20 Å without the band |
| Inelastic mean free path | L_in: mean distance between energy losses the filter removes; define it on every slide where it appears, with a citation | λin, λ_in, undefined L_in |
| Decay length of the zero-loss image inside the objective aperture: energy losses plus elastic scattering outside the aperture, 1/L = 1/L_in + 1/L_out (Rice 322 nm, our cell about 280 nm) | attenuation length, L, defined on every slide where it appears, with a citation | scattering coefficient, undefined L |
| Rung 5 of the ladder | absorptive multislice (multislice plus an absorptive potential that removes the electrons a zero-loss filter rejects); renamed in the v04 review | inelastic multislice, zero-loss multislice |
| Inelastic | energy losses the zero-loss filter removes (plasmon and valence, about 20 eV in ice); phonon losses (meV) pass the filter and stay in the zero-loss image as thermal diffuse scattering | inelastic for any energy change |
| Anti-aliasing | θ_max = f λ / (2Δx), f = fraction of Nyquist kept (2/3 in abTEM and Kirkland, 1/2 in the PRISM tutorial) | θ_max = λ / 3Δx with no f |
| Wavelength | λ = 0.02 Å (300 kV) | λ = 0.020 Å is the wavelength at 300 kV |
| Large counts | 800 M atoms | 8 × 10⁸ atoms |
| Sample rows | coarse-grained proteins; atomic proteins, continuum water; atomic proteins, atomic water; atomic motion | residue beads (fine in the text of the protein slide, not as a row name) |
| Defocus | 3 µm underfocus at the lamella mid-plane | |
| Dose | 3 e/Å² per tilt; series totals only in speaker notes | |

## Numbers

| Quantity | Value | Source |
|---|---|---|
| Ice density in the model | 0.94 g/cm³ (quote every mean free path at this density) | `scene`, `forward` |
| Benchmark pixel | 0.244 Å (1000 Å / 4096) | forward README |
| Slice | 2.5 Å | forward README |
| Inelastic mean free path | L_in = 395 nm (Rice et al. 2018, J Struct Biol 204:38, 15 eV slit; 435 nm with a 20 eV slit). Never "314 nm (Dickerson 2022)": Dickerson did not measure it (LITERATURE.md) | literature check |
| Attenuation length, measured | L = 322 nm (Rice 2018: zero-loss image, 20 eV slit, 100 µm aperture ≈ 14 mrad); about 315 nm expected at 10 mrad | literature check |
| Objective aperture | 10 mrad = 70 µm aperture on a Krios (f ≈ 3.5 mm); 100 µm = 14 mrad is the common default | literature check |
| Thermal vibration, ice at 50 to 100 K | u_rms ≈ 0.12 Å per axis for O, 0.16 Å for H (B ≈ 1.1 and 2.1 Å²; Herrero & Ramírez 2011) | literature check |
| Scattering outside 10 mrad | 1.21 to 1.23 µm (multislice and first Born) | golden tests |
| Noise reference for every error | shot noise of one tilt in the zero-loss image, as on the grid | synthesis |
| Mean inner potential, liquid water | 4.48 ± 0.19 V measured (Yesibolati et al. 2020); isolated atoms give 4.87 V, 8.7% high, being fixed | forward, slide-mip |
| Run times | only the clean timings in the forward cost table, not runs that shared the GPU | forward |

## Open, for Colin

- The 10% pass line is a proposal (FEEDBACK.md).

## Layout (v04 review)

- One take-home line at the bottom of each slide, two at most. Other text goes at the top or beside the plots.
- Sentences, not bullet stacks, unless it is a list.
- Every color labelled.
- Speaker notes have no empty lines.

## Layout (PowerPoint for Mac check of v07, 14 Dec evening)

- All content above 6.12 in. One take-home line at top 6.24 in, height 0.56 in (bottom 6.80 in). The Stanford logo starts at 6.97 in.
- No text below 12 pt on the slide face; no 6 pt boxes.
- Equations: plain Unicode (σ, V, ψ, λ, Δ) in Cambria Math runs, italic where needed, sub- and superscripts by the baseline attribute. Never Unicode math italic codepoints (U+1D400 to U+1D7FF): PowerPoint for Mac drops them inside OMML.
- Subscripts cover the whole token (I_det, P_noise, P_shot), not only its first letter.
- Check a finished deck by exporting it from PowerPoint, not Keynote or Quick Look.

## Units on the slide face (Colin's v18 review, 15 Dec)

- Never a bare "at 20 Å": write 20 Å shapes, 7 Å helices, 3 Å side chains.
- Never a bare percent: write error (or noise), % of the shot noise of one tilt.
- The pass rule, one wording: model error under a tenth of the noise that is left. One tomogram (cell structure, N = 1): 10% of the shot noise of one tilt. Subtomogram average of N copies: 10% / N.
- Not "random" and "systematic": "different in every particle, averages out" and "the same in every particle, stays in the average".
- Show the images before their difference.
- forward's grid.json stores raw error power; divide by its shot_psd before calling it error / shot noise.
