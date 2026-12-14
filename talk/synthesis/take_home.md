# Take-home messages, one per main-line slide

Updated 2026-12-14 11:44 by the synthesis session from `talk/synthesis/take_home.py` (numbers: `grid_numbers.json`, `error_table.json`; reference run `cell1000mip_rowc`, two water seeds). Units follow talk/deck/CONVENTIONS.md v05: error power over the shot noise power of one tilt, 20, 7 and 3 Å bands, pass line 10% of the shot noise of one tilt (proposed), with grids also at 30% and 100%; thicknesses from the forward session's grid.json rule (first crossing). Format: slide title (v05), then a short fragment for the top of its speaker notes. Text in [brackets] is provenance, not part of the fragment.

- **Benchmark: Scoring Each Model**: Error power / shot noise power of one 3 e/Å² tilt, 20, 7, 3 Å bands; pass line 10% of the shot noise of one tilt, 10%/N for an average of N [recommendations piece slide 3; CONVENTIONS.md v05]
- **Example Benchmark: Atomic Cell Lamella**: 100 × 100 nm slab of cell, up to 800 nm thick: 800 M atoms, about 30 min to build on one laptop [scene piece slide 1]
- **Example Benchmark: Thicker Lamellae**: Zero-loss electrons inside the 10 mrad aperture: 91% at 25 nm, 49% at 200 nm, 6% at 800 nm [hero piece slide 1; cell1000mip_rowc analysis.npz]
- **Sample: Tilt Geometry and Minimum Volume**: At 60° tilt the projected thickness is 2t; 41 tilts of an 800 nm field, 200 nm lamella: 102 h on one GPU at 0.244 Å pixels, 11 h at 0.98 Å [tilt piece slide 1]
- **Sample: Atomic Potentials and Pixel Size**: 0.25 Å pixels with the absorptive term: transmission through 800 nm within 0.2% of 0.05 Å pixels [sample potential piece slide 1; forward README pixel study (-0.22%)]
- **Physics: Coarse Pixels, Absorbed Electrons**: With the absorbed electrons added back, 1 Å pixels stay under 10% of the shot noise of one tilt in the 20 and 7 Å bands to 800 nm, 5.6× faster than 0.25 Å pixels [sample potential piece slide 4; coarse_pixel_summary.json (coarse_pixel_mip: 7.6% and 7.5% at worst); GPU time 123 s against 22 s, talk/sample_potential/coarse_timing.py, mallard job coarse_pixel_mip_timing (L40S alone)]
- **Sample: Explicit or United-Atom Hydrogen**: United atoms: error under 2% of the shot noise of one tilt; explicit hydrogens cost only 1% more GPU time per slice [sample potential piece slide 2]
- **Sample: Mean Inner Potential of Ice**: Liquid water measures 8% below isolated atoms (4.48 against 4.87 V); 4.2 ± 0.2 V recommended for vitreous ice [mip piece slide 1; Yesibolati et al. 2020]
- **Sample: Water Representation**: Continuum water leaves out solvent noise, up to 38% of the shot noise of one tilt; united-atom water at most 1.4% [water piece slide 1; error_table.json]
- **Sample: Protein Representation**: One tilt, 100 nm: coarse-grained proteins under 10% of the shot noise of one tilt only at 20 Å; averages of 10,000 at 3 Å need explicit H [protein piece slide 1 (protein model alone; the grid's row (a) also has continuum water)]
- **Physics: From Projection to Multislice**: Above 100 nm only multislice stays under 10% of the shot noise of one tilt in all three bands [physics ladder piece slide 1; forward grid.json]
- **Noise: Poisson, Solvent, and Crowding**: Crowding exceeds the shot noise of one tilt at 20 Å from 200 to 400 nm, not at 7 or 3 Å; L = 280 nm (322 nm in ice, Rice et al. 2018) [noise piece slide 1]
- **Beam and Detection: Effects by Priority**: Over 10% of the shot noise of one tilt if left out: CTF, magnification, tilt geometry in every band; focus through the lamella at 7 Å; Cs and astigmatism at 3 Å [beam and detection piece slide 1]
- **Sample: Beam Induced Motion and Charging**: Water and tilt need 10 frames per tilt, 2.7× the cost of a static image; damage and charging do not [motion piece slide 1; talk/motion/cost_model.json]
- **Golden Tests for Correctness Validation**: Only measurements find missing physics: compare at the same aperture angle and energy slit [golden tests piece slide 1]
- **Tradeoffs: Pass Line at 10% of Shot Noise**: Under 10% of the shot noise of one tilt: only multislice with atomic water passes to 800 nm; all others fail by 155 nm [this piece; forward grid.json]
- **Tradeoffs: Pass Line at 30% of Shot Noise**: Under 30% of the shot noise of one tilt: single scattering with atomic water passes at 200 nm (210, 320, 348 nm); no model fails at 25 nm [this piece; grid.json error, same first-crossing rule]
- **Tradeoffs: Pass Line at 100% of Shot Noise**: Under 100% of the shot noise of one tilt: every model passes to 800 nm except weak phase at 3 Å; strong phase at 3 Å [this piece; forward grid.json t_max_1x_nm and error]

## Take Home Messages: Accuracy

Top line: Pass: error under 10% of the shot noise of one tilt; numbers from the example benchmark

- Physics: use absorptive multislice; simpler models fail above 35 to 155 nm
- Water: use atomic water; continuum water misses up to 38% of the shot noise of one tilt
- Proteins: use atomic models; coarse-grained proteins fail at 7 and 3 Å
- Averaging N particles: keep the systematic error under 10%/N
- Pass line: 10% multislice, 30% single scattering, 100% all but projections at 3 Å
- Beam: CTF, magnification and tilt geometry matter in every band
- Motion: water motion and lamella tilt need 10 frames per tilt

## Take Home Messages: Computational Cost

Top line: Example times for a 1000 × 1000 Å field, GPU not shared

- Physics: single scattering costs 6× a projection, multislice 22× (M3 Max GPU)
- Absorption: the absorptive potential adds 10% to multislice (M3 Max GPU)
- Water: making atomic water takes 10 of the 13 min per pass (32 CPU threads)
- Water, once made: adds 8% to a pass over continuum water (one L40S)
- Motion: 10 frames per tilt cost 2.7× a static image (one L40S)
*Savings shown in this talk*
- Bulk water: a random-field surrogate cuts water time per slice 26× (L40S, 32 CPU threads)
- Slices: 80 Å slices run 3× faster than 2.5 Å slices (one L40S)
- Pixels: 1 Å pixels run 5.6× faster than 0.25 Å, for 20 and 7 Å work (one L40S)
- Band limit: f = 0.95 instead of 2/3 at the same θmax halves GPU time (one L40S)
