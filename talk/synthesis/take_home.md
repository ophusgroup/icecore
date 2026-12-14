# Take-home messages, one per main-line slide

Updated 2026-12-14 06:28 by the synthesis session from `talk/synthesis/take_home.py` (numbers: `grid_numbers.json`, `error_table.json`; reference run `cell1000m_rowc`, two water seeds). Units follow talk/deck/CONVENTIONS.md v05: error power over the shot noise power of one tilt, 20, 7 and 3 Å bands, pass line 10% of the shot noise of one tilt (proposed); thicknesses from the forward session's grid.json. Format: slide title (v05), then a short fragment for the top of its speaker notes. Text in [brackets] is provenance, not part of the fragment.

- **Benchmark: Scoring Each Model**: Error power / shot noise power of one 3 e/Å² tilt, 20, 7, 3 Å bands; pass line 10% of the shot noise of one tilt, 10%/N for N particles averaged [CONVENTIONS.md v05; FEEDBACK.md]
- **Example Benchmark: Atomic Model of a Cell Lamella**: One 1000 × 1000 Å slab of cell, 25 to 800 nm; 800 M atoms at 800 nm [forward README (790 M atoms, row c)]
- **Benchmark: Images of Thicker Lamellae**: Zero-loss beam 91% at 25 nm, 6% at 800 nm; shot noise of one tilt 16× higher at 800 nm than at 25 nm [cell1000m_rowc analysis.npz (mean zero-loss intensity)]
- **Sample: Tilt Geometry and Minimum Volume**: At 60° tilt the projected thickness is 2× the thickness at 0° [1 / cos 60°]
- **Sample: Atomic Potentials and Pixel Size**: 0.25 Å pixels with the absorptive term: transmission through 800 nm within 0.2% of 0.05 Å pixels [forward README pixel study (-0.22%)]
- **Physics: Coarse Pixels, Absorbed Electrons**: 0.98 Å pixels, absorbed electrons added back: 20 Å band under 10% of the shot noise of one tilt to 800 nm [sample_potential/coarse_pixel_summary.json (8.4% at worst); speed-up held until the coarse_pixel_mip rerun times each pixel size alone on the L40S; 7 and 3 Å bands to come]
- **Sample: Explicit or United-Atom Hydrogen**: United atoms: 3× fewer atoms than explicit hydrogen for water, 2× for proteins [sample potential piece; error and cost to come from that piece]
- **Sample: Mean Inner Potential of Ice**: Isolated-atom water: 4.87 V, 8.7% above the 4.48 ± 0.19 V measured for liquid water [CONVENTIONS.md; Yesibolati et al. 2020]
- **Sample: Water Representation**: Continuum water misses solvent noise; under 10% of the shot noise of one tilt only to 70 nm at 20 Å, over it at 3 Å even at 25 nm [forward grid.json; solvent noise 20% to 40% of the shot noise of one tilt at 200 nm, error_table.json]
- **Sample: Protein Representation**: Coarse-grained proteins: under 10% of the shot noise of one tilt only to 42 nm at 20 Å; over it at 7 and 3 Å even at 25 nm [forward grid.json, cell1000m_rowa]
- **Physics: From Projection to Multislice**: Projections and single scattering: under 10% of the shot noise of one tilt only to 34 to 141 nm; multislice past 800 nm [forward grid.json, cell1000m_rowc (atomic water)]
- **Noise: Poisson, Solvent, and Crowding**: Zero-loss image decays with attenuation length L ≈ 280 nm (Rice et al. 2018: 322 nm); shot noise of one tilt 9× higher at 800 nm than at 200 nm [CONVENTIONS.md; cell1000m_rowc analysis.npz]
- **Beam and Detection: Effects by Priority**: Magnification distortion first: 0.5% over 1 µm gives an error 3.1× the shot noise of one tilt at 20 Å [beam and detection piece v03; 7 and 3 Å bands to come from that piece]
- **Sample: Beam Induced Motion and Charging**: Water moves 1.8 Å per tilt, 11 Å per series; 10 frames per tilt cost 2.7× a static image [motion piece (closed form, not run on the benchmark); talk/motion/cost_model.json]
- **Golden Tests for Correctness Validation**: Scattering outside 10 mrad: multislice 1.21 to 1.23 µm, first Born 1.21 µm [golden tests piece; CONVENTIONS.md]
- **Tradeoffs: Accuracy and Computational Cost**: Under 10% of the shot noise of one tilt: only multislice with atomic water passes at 800 nm; all others fail by 141 nm [this piece; forward grid.json]
- **Tradeoffs: Pass Line at the Full Shot Noise**: At 100% of the shot noise of one tilt: all pass to 800 nm except weak phase at 7 and 3 Å; strong phase at 3 Å [this piece; forward grid.json t_max_1x_nm]

## Take Home Messages: Accuracy

Top line: Pass: error under 10% of the shot noise of one tilt; numbers from the example benchmark

- Physics: use multislice; simpler models fail above 34 to 141 nm
- Water: use atomic water; continuum water misses the solvent noise
- Proteins: use atomic models; coarse-grained proteins fail at 7 and 3 Å
- Averaging N particles: keep the repeating error under 10%/N
- Pass line: at the full shot noise, most models pass

## Take Home Messages: Computational Cost

Top line: Example times on one GPU, not shared: 1000 × 1000 Å field, 4096² pixels

- Physics: single scattering costs 6× a projection, multislice 22×
- Absorption: the absorptive potential adds 10% to multislice
- Sample: making atomic water is most of a run (example: 10 of 13 min)
- Motion: 10 frames per tilt cost 2.7× a static image
