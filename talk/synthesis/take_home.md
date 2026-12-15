# Take-home messages, one per main-line slide

Updated 2026-12-15 06:22 by the synthesis session from `talk/synthesis/take_home.py`. Each entry is a main-line slide of the assembled v18 deck (`20261215_CZI_cryoET_DigitalTwin_v18.pptx`), keyed by its title, with its own bottom take-home line word for word (`deck_lines.py`; two bottom lines are joined by "; "). Slides without a bottom line (title, take-home and acknowledgement slides) are left out, and a repeated title keeps its first slide. The two take-home slides of the synthesis piece follow. Text in [brackets] is provenance, not part of the fragment.

- **Forward Model Choices and Compute Cost**: Digital twin needs sample model and forward model; evaluate errors and costs from both [v18 slide 2]
- **Physics: From Projection to Multislice**: Each method adds one effect: full phase, depth of field, multiple scattering, energy loss [v18 slide 3]
- **Example Benchmark: Atomic Cell Lamella**: Atomic model of an 800 nm lamella with water: 800 M atoms, made in 10 min on 32 CPU threads [v18 slide 4]
- **Example Benchmark: Thicker Lamellae**: Zero-loss electrons inside the 10 mrad aperture: 91% at 25 nm, 49% at 200 nm, 6% at 800 nm [v18 slide 5]
- **Benchmark: Shot Noise and Pass Line**: Model errors do not average out: N particles need them under 10% / N of the shot noise of one tilt [v18 slide 6]
- **Benchmark: Scoring Each Model**: Proposed pass line: error under 10% of the shot noise of one tilt, and 10% / N for an average of N [v18 slide 7]
- **Example Benchmark: Noise on a Ribosome**: 20 Å shape band: solvent noise power is 4% of the shot noise of one tilt at 25 nm, 20% at 200 nm [v18 slide 8]
- **Example Benchmark: Noise on a Proteasome**: Solvent noise is the same over the proteasome as around it, and grows with lamella thickness [v18 slide 9]
- **Noise: Poisson, Solvent, and Crowding**: Crowding reaches the shot noise of one tilt at 20 Å in 200–400 nm lamellae, not at 7 or 3 Å [v18 slide 10]
- **Physics: Error of Each Method**: Above 155 nm, only multislice stays under 10% of the shot noise of one tilt [v18 slide 11]
- **Physics: Slice and Pixel Size Convergence**: 80 Å slices stay under 10% of the shot noise of one tilt, 3× faster than 2.5 Å (one L40S) [v18 slide 12]
- **Physics: Pixel Size and Band Limit**: 0.35 Å pixels at k = 0.95 match 0.25 Å at 2/3: half the GPU time, under 0.01% of the shot noise [v18 slide 13]
- **Physics: Coarse Pixels, Absorbed Electrons**: With the add-back, 1 Å pixels pass at 20 and 7 Å to 800 nm with 5.6× less GPU time (L40S) [v18 slide 14]
- **Sample: Mean Inner Potential of Ice**: One ice value (1998), none found for protein: measure both by holography at known thickness [v18 slide 16]
- **Sample: Bonding and Charged Residues**: Bonding: free, always include; screened charges: +4% GPU time, include for averages [v18 slide 17]
- **Sample: Explicit or United-Atom Hydrogen**: Explicit H: 17% more GPU time; keep it for averages [v18 slide 18]
- **Sample: Water Representation**: Use atomic water: continuum water misses solvent noise, up to 38% of the shot noise of one tilt [v18 slide 19]
- **Sample: Protein Representation**: Coarse-grained proteins: under 10% of the shot noise of one tilt only at 20 Å; finer needs atoms [v18 slide 20]
- **Tradeoffs: Pass Line at 10% of Shot Noise**: With a 10% limit, only multislice with atomic water passes above 155 nm, up to 800 nm [v18 slide 21]
- **Tradeoffs: Pass Line at 30% of Shot Noise**: With a 30% limit, single scattering with atomic water also passes at 200 nm [v18 slide 22]
- **Tradeoffs: Pass Line at 100% of Shot Noise**: With a 100% limit, only the projections fail, and only for 3 Å side chains [v18 slide 23]
- **Beam and Detection: Effects by Priority**: Every band needs the CTF, magnification and tilt; 7 Å adds focus through the lamella, 3 Å Cs and astigmatism [v18 slide 24]
- **Beam Effects: Objective Aperture**: Keep the aperture: without it, SNR (power) per tilt drops to 0.84× at 200 nm and 0.50× at 800 nm [v18 slide 25]
- **Sample: Beam Induced Motion and Charging**: Water motion and lamella tilt need 10 frames (≈6× a static tilt); damage and charging do not [v18 slide 26]
- **Sample: Tilt Geometry and Minimum Volume**: 41 tilts of an 800 nm field: 13.9 h on one L40S with 1 Å pixels, for the 20 and 7 Å bands [v18 slide 27]
- **Surrogates: Bulk Water as a Random Field**: Surrogate water: error under 3% of the shot noise of one tilt, and no bulk water to make [v18 slide 28]
- **Surrogates: Precomputed Protein Stamps**: One stamp places 2× faster than atoms, so 1 or 2 stamps pay: averages of 100 at 3 Å, not 10,000 [v18 slide 29]
- **Golden Tests for Correctness Validation**: Compare at the same objective aperture and slit width as the data [v18 slide 32]
- **Recommendations for the Roadmap**: Accept errors below 10% of the shot noise of one tilt, and 10% / N for an average of N [v18 slide 33]

## Take Home Messages: Accuracy

Top line: Error = % of the shot noise of one tilt, worst detail shown; 200 nm lamella (* 100 nm)

*Physics: how the beam scatters*
- Projection: error 110%, 3 Å side chains
- Single scattering: error 28%, 20 Å shapes
- Multislice: error under 0.1%, all three details
- Reference: absorptive multislice, atomic water
*Sample: what is left out*
- Continuum water: error 38%, 3 Å side chains
- Coarse-grained proteins*: error 17%, 7 Å helices
- No charged residues: error 5.5%, 20 Å shapes
- No bonding: error 0.9%, 20 Å shapes
*Two uses, two error limits*
- Cell structure, one tomogram: error under 10%
- Average of N protein copies: error under 10% / N
- Noise differs in every copy, so it averages out
- A model error repeats in every copy, so it stays
*Beam: over a series of 41 tilts*
- No damage*: error 46%, 20 Å shapes, tilt 41
- Same water every tilt*: error 44%, 3 Å side chains
- No motion in a tilt*: error 23%, 3 Å side chains
- Always include the CTF, magnification, and tilt
Bottom line: Above 155 nm, only multislice with atomic water and proteins keeps the error under 10%

## Take Home Messages: Computational Cost

Top line: Each shortcut was tested alone, not combined; 200 nm lamella (* 100 nm); ≈ estimate

| Shortcut | Compute, one L40S | Error, 20 Å shapes | Error, 7 Å helices | Error, 3 Å side chains | One tomogram | Average of N copies |
|---|---|---|---|---|---|---|
| 0.35 Å pixels at k = 0.95 | 2× faster | <0.01% | <0.01% | <0.01% | Yes | Yes |
| 80 Å slices, not 2.5 Å | 3× faster | 0.8% | 1.1% | 5.8% | Yes | No |
| Surrogate bulk water | ≈15% less, −2 min CPU | 1.5% | 1.2% | 0.2% | Yes | Not tested |
| United-atom hydrogen* | explicit H: ≈17% more | 0.2% | 0.8% | 1.3% | Yes | No |
| 1 Å pixels with add-back | 5.6× faster | 4.5% | 4.4% | lost | Not side chains | No |
| Static tilt, not 10 frames* | ≈6× faster | 0.5% | 4.0% | 23% | Not side chains | No |
| No charged residues | charges: ≈4% more | 5.5% | 2.6% | 0.3% | No, saves ≈4% | No |
| Same water every tilt* | ≈3× faster | 22% | 27% | 44% | No | No |
| Continuum water | −2 min CPU | 19% | 21% | 38% | No | No |
| Projection, not multislice | ≈22× faster | 30% | 43% | 110% | No | No |

Bottom line: Worth it for one tomogram, each alone: 0.35 Å pixels, 80 Å slices, surrogate water
