# Take-home messages, one per main-line slide

Updated 2026-12-13 20:57 by the synthesis session from `talk/synthesis/take_home.py` (numbers: `grid_numbers.json`, `error_table.json`; reference run `cell1000m_rowc`, two water seeds). Units follow talk/deck/CONVENTIONS.md v04: error power over the shot noise power of one tilt, 20, 7 and 3 Å bands, proposed pass line 10%. Format: slide title (v04), then the sentence for the first line of its speaker notes. Text in [brackets] after a line is provenance, not part of the sentence.

- **Benchmark: How We Score Each Model**: We compare every model with our best model as error power over the shot noise power of one 3 e/Å² tilt, in the 20, 7 and 3 Å bands; the proposed pass line is 10%, or 10%/N for an average of N particles. [CONVENTIONS.md v04; FEEDBACK.md]
- **Example Benchmark: Atomic Model of a Cell Lamella**: One atomic model of a slab of cell, 1000 × 1000 Å across, gives lamellae from 25 to 800 nm; the 800 nm lamella holds 790 million atoms, 586 million of them water. [forward README (7.9e8 atoms, row c); water slide notes (586 million water)]
- **Benchmark: Images of Thicker Lamellae**: The zero-loss beam falls from 91% of the electrons at 25 nm to 6% at 800 nm, so the shot noise of one tilt grows 16 times. [cell1000m_rowc analysis.npz (mean zero-loss intensity)]
- **Sample: Tilt Geometry and Minimum Volume**: At 60° tilt a flat lamella is twice as thick along the beam as at 0°. [1 / cos 60°; the tilt piece will add the simulation volume]
- **Sample: Atomic Potentials and Pixel Size**: With the absorptive term, 0.25 Å pixels give the transmission through 800 nm to within 0.2%. [sample potential piece; forward README pixel study (-0.22%)]
- **Physics: Coarse Pixels, Absorbed Electrons**: With the absorbed electrons added back, 0.98 Å pixels stay under 10% of the shot noise in the 20 Å band up to 800 nm (8.4% at worst), and an 800 nm image takes 41 s instead of 528 s at 0.49 Å. [sample_potential/coarse_pixel_summary.json (20 Å band; 7 and 3 Å bands to come from that piece)]
- **Sample: Explicit or United-Atom Hydrogen**: United atoms cut the atom count 3 times for water and 2 times for proteins. [sample potential piece; error and compute cost in the v04 units to come from that piece]
- **Sample: Mean Inner Potential of Ice**: Isolated-atom water gives a mean inner potential of 4.87 V at 1.00 g/cm³, 8.7% above the 4.48 ± 0.19 V measured for liquid water (Yesibolati et al. 2020). [CONVENTIONS.md v04]
- **Sample: Water Representation**: At 200 nm continuum water leaves out solvent noise of 20% to 40% of the shot noise of one tilt, and its error that repeats in every copy is 0.11% at 3 Å. [error_table.json (cell1000s_rowb against cell1000m_rowc seeds 1 and 2, the water session's split)]
- **Sample: Protein Representation**: At 200 nm coarse-grained proteins give an error of 46% to 70% of the shot noise in every band, whatever the physics. [error_table.json (cell1000m_rowa, whole field)]
- **Physics: From Projection to Multislice**: At 200 nm the error of the weak phase projection is 39%, 51% and 120% of the shot noise in the 20, 7 and 3 Å bands, and of multislice under 0.01%. [error_table.json (cell1000m_rowc, atomic water)]
- **Noise: Poisson, Solvent, and Crowding**: In the cell the zero-loss beam decays with L ≈ 280 nm, so the shot noise of one tilt grows 9 times from 200 to 800 nm. [CONVENTIONS.md (L about 280 nm); cell1000m_rowc analysis.npz]
- **Beam and Detection: Effects by Priority**: In the 20 Å band a 0.5% magnification distortion over 1 µm gives an error 3.1 times the shot noise of one tilt; the CTF, defocus per tilt and the tilt geometry come next. [beam and detection piece v03; 7 and 3 Å bands to come from that piece]
- **Sample: Beam Induced Motion and Charging**: Water moves 1.8 Å rms in each tilt of 3 e/Å² and 11 Å over a series; the charging lens moves features by 0.025 Å at 50 nm. [motion piece (closed form, not run on the benchmark)]
- **Golden Tests for Correctness Validation**: Check scattering outside the aperture against first Born theory: our multislice gives 1.21 to 1.23 µm for 10 mrad, first Born 1.21 µm. [golden tests piece; CONVENTIONS.md]
- **Tradeoffs: Accuracy and Computational Cost**: At 200 nm only multislice with atomic water stays under 10% of the shot noise of one tilt in all three bands; every other model is off by 17% to 120%. [this piece; error_table.json]

## Take Home Messages slide (five lines)

- Physics: only multislice stays under 10% of shot noise at 200 nm
- Averaging: multislice stays under 10%/N up to N = 16,000 at 3 Å
- Continuum water: leaves out solvent noise of 20% to 40% of shot noise
- Coarse-grained proteins: error of 46% to 70% in every band
- Cost: making the atomic water takes 10 of the 13 min of a run
