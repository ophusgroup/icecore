# Take-home messages, one per main-line slide

Updated 2026-12-14 00:46 by the synthesis session from `talk/synthesis/take_home.py` (numbers: `grid_numbers.json`, `error_table.json`; reference run `cell1000m_rowc`, two water seeds). Units follow talk/deck/CONVENTIONS.md v04: error power over the shot noise power of one tilt, 20, 7 and 3 Å bands, pass line 10% (proposed); thicknesses from the forward session's grid.json. Format: slide title (v04), then a short fragment for the top of its speaker notes. Text in [brackets] is provenance, not part of the fragment.

- **Benchmark: How We Score Each Model**: Error power / shot noise power of one 3 e/Å² tilt; 20, 7, 3 Å bands; pass under 10%, or 10%/N for N particles averaged [CONVENTIONS.md v04; FEEDBACK.md]
- **Example Benchmark: Atomic Model of a Cell Lamella**: One 1000 × 1000 Å slab of cell, 25 to 800 nm; 790 million atoms at 800 nm [forward README (7.9e8 atoms, row c)]
- **Benchmark: Images of Thicker Lamellae**: Zero-loss beam 91% at 25 nm, 6% at 800 nm; shot noise ×16 [cell1000m_rowc analysis.npz (mean zero-loss intensity)]
- **Sample: Tilt Geometry and Minimum Volume**: 60° tilt: twice the thickness along the beam [1 / cos 60°]
- **Sample: Atomic Potentials and Pixel Size**: 0.25 Å pixels with the absorptive term: transmission through 800 nm within 0.2% [sample potential piece; forward README pixel study (-0.22%)]
- **Physics: Coarse Pixels, Absorbed Electrons**: 0.98 Å pixels, absorbed electrons added back: 20 Å band under 10% to 800 nm; 13× faster than 0.49 Å [sample_potential/coarse_pixel_summary.json (8.4% at worst; 41 s against 528 s for 800 nm, same machine; the Mac 800 nm times in cost_mac are memory-bound, so not used); 7 and 3 Å bands to come]
- **Sample: Explicit or United-Atom Hydrogen**: United atoms: 3× fewer atoms for water, 2× for proteins [sample potential piece; error and cost in v04 units to come]
- **Sample: Mean Inner Potential of Ice**: Isolated-atom water: 4.87 V, 8.7% above the measured 4.48 ± 0.19 V [CONVENTIONS.md v04; Yesibolati et al. 2020]
- **Sample: Water Representation**: Continuum water misses solvent noise; under 10% only to 70 nm at 20 Å, fails at 3 Å [forward grid.json; solvent noise 20% to 40% of shot noise at 200 nm, error_table.json]
- **Sample: Protein Representation**: Coarse-grained proteins: under 10% only to 42 nm at 20 Å; fail at 7 and 3 Å even at 25 nm [forward grid.json, cell1000m_rowa]
- **Physics: From Projection to Multislice**: Projections and single scattering: under 10% only to 34 to 141 nm; multislice past 800 nm [forward grid.json, cell1000m_rowc (atomic water)]
- **Noise: Poisson, Solvent, and Crowding**: Zero-loss beam decays with L ≈ 280 nm; shot noise ×9 from 200 to 800 nm [CONVENTIONS.md; cell1000m_rowc analysis.npz]
- **Beam and Detection: Effects by Priority**: Magnification distortion first: 0.5% over 1 µm gives 3.1× shot noise at 20 Å [beam and detection piece v03; 7 and 3 Å bands to come from that piece]
- **Sample: Beam Induced Motion and Charging**: Water moves 1.8 Å per tilt, 11 Å per series; charging shift 0.025 Å, negligible [motion piece (closed form, not run on the benchmark)]
- **Golden Tests for Correctness Validation**: Scattering outside 10 mrad: multislice 1.21 to 1.23 µm, first Born 1.21 µm [golden tests piece; CONVENTIONS.md]
- **Tradeoffs: Accuracy and Computational Cost**: Only multislice with atomic water passes at 800 nm; all others fail by 141 nm [this piece; forward grid.json]

## Take Home Messages slide (five lines)

- Physics: only multislice passes at 800 nm; the rest fail by 141 nm
- Averaging: multislice stays under 10%/N to N = 16,000 at 3 Å, 200 nm
- Continuum water: misses solvent noise; passes only to 70 nm at 20 Å
- Coarse-grained proteins: fail at 7 and 3 Å even at 25 nm
- Cost: making the atomic water takes 10 of the 13 min of a run
