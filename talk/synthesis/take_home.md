# Take-home messages, one per main-line slide

Updated 2026-12-13 20:36 by the synthesis session from `talk/synthesis/take_home.py` (numbers: `grid_numbers.json`, reference run `cell1000m_rowc`). Format: slide title, then the sentence for the first line of its speaker notes. Text in [brackets] after a line is provenance, not part of the sentence.

- **Benchmark: Atomic Model of a Cell Lamella**: One atomic model of a slab of cell, 1000 × 1000 Å across, is cut into nested lamellae from 25 to 800 nm that share one mid-plane; the 800 nm lamella holds 790 million atoms, 586 million of them water. [forward README (7.9e8 atoms, row c); water slide notes (586 million water)]
- **Benchmark: How We Score Each Model**: An error that differs from particle to particle is compared with the noise of one 3 e/Å² tilt; an error that repeats in every copy is read as N_max, the number of particles we can average before it shows. [noise slide notes (N_max definition, approved by Colin 17:50)]
- **Benchmark: Images of Thicker Lamellae**: The vesicle on the mid-plane fades out by 200 nm even without noise, and the zero-loss beam falls from 91% of the electrons at 25 nm to 6% at 800 nm. [hero piece; zero-loss fractions from cell1000m_rowc analysis.npz]
- **Benchmark: Targets at the Mid-Plane**: Neither the ribosome nor the 20S proteasome stands out from the crowded cytoplasm in one projection, even at 25 nm, so we score every model by its error power, not by eye. [hero piece]
- **Sample: Atomic Potentials and Pixel Size**: With the absorptive term, 0.25 Å pixels give the transmission through 800 nm to within 0.2%. [sample potential piece; forward README pixel study (-0.22%)]
- **Physics: Coarse Pixels, Absorbed Electrons**: With the absorbed electrons added back, 0.98 Å pixels keep N_max at 12 or more near 20 Å and 4 Å up to 800 nm, and an 800 nm image takes 41 s instead of 528 s at 0.49 Å; coarser pixels run no faster. [sample potential piece v02 slide 4, coarse_pixel_summary.json (zero-loss counting noise, lowest N_max near 400 nm); [cell1000m_rowc, two water seeds]]
- **Sample: Explicit or United-Atom Hydrogen**: United atoms cut the atom count 3 times for water and 2 times for proteins; for proteins the error at 4 Å is 2.0% of the signal and repeats in every copy. [sample potential piece; forward README hydrogen study]
- **Sample: Water Representation**: Continuum water is adequate for one tomogram at every thickness, but its contrast bias limits a 4 Å average to about 360 particles at 200 nm. [water piece and talk/water continuum_error.npz; [cell1000m_rowc, two water seeds] [continuum-water contrast split from water seed 1 only; the water session reruns it with seed 2]]
- **Sample: Protein Representation**: Residue beads are adequate for one tomogram, but near 4 Å the 20S needs every atom: N_max is about 120 for beads and 4,200 for united atoms. [protein numbers.json (20S alone, 100 nm counting noise); slide says '10^4 copies ... 2.4x', same numbers]
- **Physics: From Projection to Multislice**: Near 20 Å every rung stays below the noise of one tilt up to 800 nm; near 4 Å the projections fail above about 150 nm, and multislice reaches N_max of 30,000 at 200 nm. [[slide still shows the 256 Å stand-in scene; number is cell1000] [cell1000m_rowc, two water seeds]]
- **Physics: Slice and Pixel Size Convergence**: 2.5 Å slices keep N_max above 30,000 and 0.25 Å pixels above 600, up to 800 nm. [physics ladder piece (64 Å column)]
- **Noise: Poisson, Solvent, and Crowding**: In the cell the zero-loss beam decays with L ≈ 280 nm, so the counting noise of one tilt grows 9 times from 200 to 800 nm. [noise notes (L ~ 280 nm, cell1000 seed 1); zero-loss fractions from cell1000m_rowc; noise slide still a draft]
- **Beam and Detection: Effects by Priority**: Near 20 Å a 0.5% magnification distortion over 1 µm is 3.1 times the noise of one tilt; the CTF, defocus per tilt and the tilt geometry come next, and each costs under 1% of a 200 nm run. [beam and detection piece]
- **Sample: Beam Induced Motion and Charging**: Water moves 1.8 Å rms in each tilt of 3 e/Å² and 11 Å over a series, so a static water model holds near 20 Å but not near 4 Å; the charging lens moves features by 0.025 Å. [motion piece (closed form, not yet run on the benchmark)]
- **Golden Tests for Correctness Validation**: Our multislice gives 1.21 to 1.23 µm for scattering outside 10 mrad, as first Born theory does (1.21 µm), and the tests caught a water lattice that grew with thickness. [golden tests piece]
- **Learned Surrogates: Water Ice Scattering**: A Gaussian field with the measured slice spectrum and neighbor correlation matches transmission to 0.1% and the 4 Å solvent noise to 4% through 200 nm of water, without water atoms. [water piece (128 Å box)]
- **Learned Surrogates: Coarse Graining Proteins**: One stamp per molecule is enough near 20 Å; near 4 Å the 20S needs 2 stamps and the ribosome 6. [protein piece]
- **Tradeoffs: Accuracy and Computational Cost**: For one tomogram near 20 Å every combination we ran is adequate up to 800 nm; for a 4 Å average only multislice with atomic water passes, with N_max of 30,000 at 200 nm. [this piece; [cell1000m_rowc, two water seeds]]

## Take Home Messages slide (five lines)

- One tomogram, 20 Å: even the weak phase projection holds to 800 nm
- Averaging, 4 Å: N_max 30,000 for multislice, 0.7 for projection
- Continuum water: its contrast bias limits averages to 360 particles
- Cost: making the atomic water takes 2 to 3× as long as all the physics
- Motion: water moves 1.8 Å in each tilt, which matters at 4 Å only
