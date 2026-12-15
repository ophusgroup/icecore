# Take-home messages, one per main-line slide

Updated 2026-12-15 06:37 by the synthesis session from `talk/synthesis/take_home.py`. Each entry is a main-line slide of the assembled v19 deck (`20261215_CZI_cryoET_DigitalTwin_v19.pptx`), keyed by its title, with its own bottom take-home line word for word (`deck_lines.py`; two bottom lines are joined by "; "). Slides without a bottom line (title, take-home and acknowledgement slides) are left out, and a repeated title keeps its first slide. The two take-home slides of the synthesis piece follow. Text in [brackets] is provenance, not part of the fragment.

- **Forward Model Choices and Compute Cost**: Digital twin needs sample model and forward model; evaluate errors and costs from both [v19 slide 2]
- **Physics: From Projection to Multislice**: Each method adds one effect: full phase, depth of field, multiple scattering, energy loss [v19 slide 3]
- **Example Benchmark: Atomic Cell Lamella**: Atomic model of an 800 nm lamella with water: 800 M atoms, made in 10 min on 32 CPU threads [v19 slide 4]
- **Example Benchmark: Thicker Lamellae**: Incident electrons left in the zero-loss image: 91% at 25 nm, 49% at 200 nm, 6% at 800 nm [v19 slide 5]
- **Benchmark: What a 10% Error Means**: An error of 10% of the shot noise of one tilt is like 9% less dose, or a 27 nm thicker lamella [v19 slide 6]
- **Benchmark: One Tomogram or an Average**: Model error under a tenth of the noise left: 10% for one tomogram, 10% / N for an average of N [v19 slide 7]
- **Benchmark: Scoring Each Model**: Proposed: model error under a tenth of the noise that is left, 10% / N of the shot noise of one tilt [v19 slide 8]
- **Example Benchmark: Noise on a Ribosome**: For 20 Å shapes, solvent noise is 4% of the shot noise of one tilt at 25 nm, 17% at 200 nm [v19 slide 9]
- **Example Benchmark: Noise on a Proteasome**: Solvent noise is the same over the proteasome as around it, and grows with lamella thickness [v19 slide 10]
- **Noise: Poisson, Solvent, and Crowding**: For 20 Å shapes, crowding reaches the shot noise of one tilt at 200 to 400 nm; not for finer detail [v19 slide 11]
- **Physics: Images from Each Method**: Alike at 25 nm; at 800 nm weak phase and single scattering have about 2× the contrast of multislice [v19 slide 12]
- **Physics: Error of Each Method**: Above 155 nm, only multislice stays under 10% of the shot noise of one tilt [v19 slide 13]
- **Physics: Slice and Pixel Size Convergence**: 80 Å slices stay under 10% of the shot noise of one tilt, 3× faster than 2.5 Å (one L40S) [v19 slide 14]
- **Physics: Pixel Size and Band Limit**: 0.35 Å at k = 0.95 matches 0.25 Å at 2/3: half the time, within 0.01% of one tilt’s shot noise [v19 slide 15]
- **Physics: Coarse Pixels, Absorbed Electrons**: With the add-back, 1 Å pixels are good enough for 20/7 Å structures to 800 nm, 5.6× faster [v19 slide 16]
- **Sample: 2D Lookup, 2D FFT, 3D Integration**: 2D is enough: within 1% of the shot noise of one tilt, at least 15× faster than 3D (estimate) [v19 slide 17]
- **Sample: Mean Inner Potential of Ice**: One ice value (1998), none found for protein: measure both by holography at known thickness [v19 slide 18]
- **Sample: Bonding and Charged Residues**: Include both: the bonding factor adds no GPU time, screened charges add 4% [v19 slide 19]
- **Sample: Explicit or United-Atom Hydrogen**: Explicit H: 17% more GPU time; keep it for averages [v19 slide 20]
- **Sample: Water Representation**: Use atomic water: continuum water misses solvent noise, up to 38% of the shot noise of one tilt [v19 slide 21]
- **Sample: Protein Representation**: Coarse-grained proteins are good enough only for 20 Å shapes; helices and side chains need atoms [v19 slide 22]
- **Tradeoffs: Pass Line at 10% of Shot Noise**: With a 10% limit, only multislice with atomic water passes above 155 nm, up to 800 nm [v19 slide 23]
- **Tradeoffs: Pass Line at 30% of Shot Noise**: With a 30% limit, single scattering with atomic water also passes at 200 nm [v19 slide 24]
- **Tradeoffs: Pass Line at 100% of Shot Noise**: With a 100% limit, only the projections fail, and only for 3 Å side chains [v19 slide 25]
- **Beam and Detection: Effects by Priority**: Always include the CTF, magnification and tilt; helices need focus through the lamella [v19 slide 26]
- **Beam Effects: Objective Aperture**: Keep the aperture: without it, SNR (power) per tilt drops to 0.84× at 200 nm and 0.50× at 800 nm [v19 slide 27]
- **Sample: Beam Induced Motion and Charging**: Water motion and lamella tilt need 10 frames (≈6× a static tilt); damage and charging do not [v19 slide 28]
- **Sample: Tilt Geometry and Minimum Volume**: 41 tilts of an 800 nm field: 13.9 h on one L40S with 1 Å pixels, good enough for 20 and 7 Å structures [v19 slide 29]
- **Surrogates: Bulk Water as a Random Field**: Surrogate water: error under 3% of the shot noise of one tilt, and no bulk water to make [v19 slide 30]
- **Surrogates: Precomputed Protein Stamps**: 1 or 2 stamps per molecule pay off: good enough for 3 Å averages of 100 particles, not 10,000 [v19 slide 31]
- **Golden Tests for Correctness Validation**: Compare at the same objective aperture and slit width as the data [v19 slide 34]
- **Recommendations for the Roadmap**: Accept model error under a tenth of the noise that is left [v19 slide 35]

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
