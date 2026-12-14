# Take-home messages, one per main-line slide

Updated 2026-12-14 13:18 by the synthesis session from `talk/synthesis/take_home.py`. Each entry is a main-line slide of the assembled v06 deck (`20261215_CZI_cryoET_DigitalTwin_v06.pptx`), keyed by its title, with its own bottom take-home line word for word (`deck_lines.py`; two bottom lines are joined by "; "). Slides without a bottom line (title, take-home and acknowledgement slides) are left out, and a repeated title keeps its first slide. The two take-home slides of the synthesis piece follow. Text in [brackets] is provenance, not part of the fragment.

- **Forward Model Choices and Compute Cost**: Digital twin needs sample model and forward model; evaluate errors and costs from both [recommendations piece slide 1; v06 slide 2]
- **Benchmark: Shot Noise and Pass Line**: Model errors do not average out: N particles need them under 10% / N of the shot noise of one tilt [recommendations piece slide 4; v06 slide 3]
- **Benchmark: Scoring Each Model**: Proposed pass line: error under 10% of the shot noise of one tilt; 10% / N for an average of N [recommendations piece slide 3; v06 slide 4]
- **Example Benchmark: Atomic Cell Lamella**: Atomic model of an 800 nm lamella with water: 800 M atoms, made in 10 min on 32 CPU threads [scene piece slide 1; v06 slide 5]
- **Example Benchmark: Thicker Lamellae**: Zero-loss electrons inside the 10 mrad aperture: 91% at 25 nm, 49% at 200 nm, 6% at 800 nm [hero piece slide 1; v06 slide 6]
- **Sample: Tilt Geometry and Minimum Volume**: 800 nm field at ±60°: 11.5 h of absorptive multislice on one L40S, 0.98 Å pixels, 20 and 7 Å bands [tilt geometry piece slide 1; v06 slide 7]
- **Example Benchmark: Noise on a Ribosome**: 20 Å shape band: solvent noise is 4% of the shot noise of one tilt at 25 nm, 20% at 200 to 400 nm [hero piece slide 2; v06 slide 8]
- **Example Benchmark: Noise on a Proteasome**: Solvent noise is the same over the proteasome as around it, and grows with lamella thickness [hero piece slide 3; v06 slide 9]
- **Sample: Atomic Potentials and Pixel Size**: At 0.25 Å pixels, f = 0.95 halves L40S GPU time and adds under 0.01% of the shot noise of one tilt [sample potential piece slide 1; v06 slide 10]
- **Physics: Coarse Pixels, Absorbed Electrons**: With the add-back, 1 Å pixels pass at 20 and 7 Å to 800 nm with 5.6× less GPU time (L40S) [sample potential piece slide 4; v06 slide 11]
- **Sample: Explicit or United-Atom Hydrogen**: Explicit H: 17% more GPU time on the L40S (estimate), 1% on the Mac; keep it for averages [sample potential piece slide 2; v06 slide 12]
- **Sample: Mean Inner Potential of Ice**: Ice measured once (1998), protein never: measure both by cryo holography at known thickness [mip piece slide 1; v06 slide 13]
- **Sample: Water Representation**: Use atomic water: continuum water misses up to 38% of the shot noise of one tilt; Static atoms: 0.15% of the shot noise of one tilt; Debye-Waller B ≈ 1 Å² should fix averages past 70 [water piece slide 1; v06 slide 14]
- **Sample: Protein Representation**: Coarse-grained proteins: under 10% of the shot noise of one tilt only at 20 Å; finer needs atoms [protein piece slide 1; v06 slide 15]
- **Physics: From Projection to Multislice**: Above 155 nm, only multislice stays under 10% of the shot noise of one tilt [physics ladder piece slide 1; v06 slide 16]
- **Physics: Slice and Pixel Size Convergence**: Error reaches 10% of the shot noise of one tilt near 110 Å slices and 0.8 Å pixels [physics ladder piece slide 3; v06 slide 18]
- **Noise: Poisson, Solvent, and Crowding**: At 20 Å, crowding reaches the shot noise of one tilt at 200–400 nm; at 7 and 3 Å, below half [noise piece slide 1; v06 slide 19]
- **Beam and Detection: Effects by Priority**: Every band: CTF, magnification, tilt geometry; 7 Å: focus through lamella; 3 Å: Cs and astigmatism [beam and detection piece slide 1; v06 slide 20]
- **Sample: Beam Induced Motion and Charging**: Water and tilt need 10 frames (2.7× the cost of a static image); damage and charging do not [motion piece slide 1; v06 slide 21]
- **Golden Tests for Correctness Validation**: Only measurements find missing physics: compare at the same aperture angle and energy slit [golden tests piece slide 1; v06 slide 22]
- **Surrogates: Bulk Water as a Random Field**: Surrogate water: error under 3% of the shot noise of one tilt, 5.6 ms per slice on one L40S [water piece slide 2; v06 slide 23]
- **Surrogates: Precomputed Protein Stamps**: Stamps place faster than atoms only up to 2 per molecule: enough for N = 100 at 3 Å, not 10,000 [protein piece slide 2; v06 slide 24]
- **Tradeoffs: Pass Line at 10% of Shot Noise**: At 10%, only multislice with atomic water passes to 800 nm; the rest fail by 155 nm [synthesis piece slide 1; v06 slide 25]
- **Tradeoffs: Pass Line at 30% of Shot Noise**: At 30%, single scattering with atomic water passes at 200 nm; no model fails at 25 nm [synthesis piece slide 2; v06 slide 26]
- **Tradeoffs: Pass Line at 100% of Shot Noise**: At 100%, every model passes to 800 nm except the projections at 3 Å [synthesis piece slide 3; v06 slide 27]
- **Recommendations for the Roadmap**: Accept model and physics errors below 10% of the shot noise of one tilt [recommendations piece slide 2; v06 slide 30]

## Take Home Messages: Accuracy

Top line: Pass: error under 10% of the shot noise of one tilt; numbers from the example benchmark

- Physics: use absorptive multislice; simpler models fail above 35 to 155 nm
- Water: continuum water leaves out solvent noise, up to 38% of the shot noise of one tilt
- Proteins: use atomic models; coarse-grained proteins fail at 7 and 3 Å
- Charges screened by ions and water: 3 to 6% at 20 Å, 7× bonding; include for averages
- Averaging N particles: keep the systematic error under 10% / N
- Pass line: at 10% only multislice; at 30% single scattering too; at 100% all but 3 Å projections
- Beam: CTF, magnification, and tilt geometry matter in every band
- Motion: water motion and lamella tilt need 10 frames per tilt

## Take Home Messages: Computational Cost

Top line: Example times for a 100 × 100 nm field, GPU not shared

- Physics: single scattering costs 6× a projection, multislice 22× (one L40S, est.)
- Absorption: the absorptive potential adds 10% to multislice (one L40S, est.)
- Hydrogen, charges: explicit H 17% more GPU time; charges per atom type about 4% (est.)
- Water: making atomic water takes about 8 of the 14 min per pass (32 CPU threads)
- Water, once made: adds 8% to a pass over continuum water (one L40S)
- Motion: atoms made once per tilt, so 10 frames cost 2.5× a static tilt (L40S, 32 CPU threads)
*Savings shown in this talk*
- Bulk water: a random-field surrogate cuts water time per slice 26× (L40S, 32 CPU threads)
- Slices: 80 Å slices pass every band and run 3× faster than 2.5 Å (one L40S)
- Pixels: 1 Å pixels run 5.6× faster than 0.25 Å, for 20 and 7 Å work (one L40S)
- Band limit: 95% of Nyquist instead of 2/3, with coarser pixels, halves GPU time (one L40S)
