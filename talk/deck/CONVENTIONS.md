# Names and numbers shared by all slides

The talk deck is assembled from the pieces by `assemble.py`. A quantity should have the same name, symbol and value on every slide. This list was set on 13 December 2026 from the conflicts the synthesis session found.

## Names

| Quantity | Use | Not |
|---|---|---|
| Noise we compare against | counting noise of one tilt (3 e/Å², zero-loss image) | shot noise |
| Number of particles before a systematic error shows | N_max = counting noise of one tilt / error power | a fixed N such as 10⁴ copies |
| Inelastic mean free path | L_in | λin, λ_in |
| Decay length of the zero-loss beam through the aperture (Rice 322 nm, our cell about 280 nm) | attenuation length, L | scattering coefficient |
| Rung 5 of the ladder | inelastic multislice (multislice plus zero-loss attenuation) | zero-loss multislice |
| Sample rows | coarse-grained proteins; atomic proteins, continuum water; atomic proteins, atomic water; atomic motion | residue beads (fine in the text of the protein slide, not as a row name) |
| Defocus | 3 µm underfocus at the lamella mid-plane | |
| Dose | 3 e/Å² per tilt; series totals only in speaker notes | |

## Numbers

| Quantity | Value | Source |
|---|---|---|
| Ice density in the model | 0.94 g/cm³ (quote every mean free path at this density) | `scene`, `forward` |
| Benchmark pixel | 0.244 Å (1000 Å / 4096) | forward README |
| Slice | 2.5 Å | forward README |
| Inelastic mean free path | L_in = 395 nm (Rice 2018, 15 eV slit); 314 nm (Dickerson 2022) is the other value in use | golden tests |
| Scattering outside 10 mrad | 1.21 to 1.23 µm (multislice and first Born) | golden tests |
| Noise reference for every error | zero-loss counting noise of one tilt, as on the grid | synthesis |
| Run times | only the clean timings in the forward cost table, not runs that shared the GPU | forward |

## Open, for Colin

- The 4 Å colors on the Tradeoffs grid use N_max thresholds of 10² and 10⁴.
