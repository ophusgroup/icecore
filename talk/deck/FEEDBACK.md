# Colin's review of the v03 draft (13 December 2026, about 21:00)

His summary: "overall a good start, but quite poorly written and inconsistent". v04 fixes everything below. Each item has an owner (a session) and a status. Slide numbers are v03 numbers.

## Rules for every slide (also in CONVENTIONS.md)

1. **Speaker notes:** short bullet fragments, no full sentences, at most about five. Keep only what he needs if asked: sources, the numbers behind a plot, caveats. He reads the slides; the notes do not repeat them.
2. **His voice only.** Plain, literal titles and bullets. No AI-sounding phrasing ("The Question and the Yardstick", "Coarse pixels cannot hold high-angle scattering"). Voice guide: `Dropbox/Apps/colin_voice_02.md`.
3. **Define every term on the slide where it first appears**, or use the standard word. Undefined so far: Δx, N_max, near 20 Å / near 4 Å, crowding, beads, stamps, version one.
4. **The simulations shed light on the issues; they are not one case to reproduce.** Background that does not bear on a slide's issue goes (isolated-atom potentials on the pixel-size slide). The benchmark is an example benchmark, not a proposal.
5. **The audience does not care about our tests.** Give general advice for anyone building a cryoET digital twin, assuming the code is correct.
6. **One error axis everywhere:** error power over shot noise power of one tilt, in a named band. No N_max axes.
7. **Accuracy always comes with compute cost.** If explicit hydrogens cost 1% more, we just use them.
8. **Every chart says what it shows and what to take from it.** Label every color. No small grey footnotes doing the explaining.
9. **Equations:** short, every symbol defined, real italics and subscripts (Cambria Math), never plain text like "Lin" or "ψn+1".
10. **Comparable plots share axes** (aberrations and incoherence, 33 and 34).

## Decisions made for v04 (Colin can override)

- **"Shot noise"** is the name, his word. Shot noise of one tilt = Poisson noise of a 3 e/Å² energy-filtered image. Replaces "counting noise of one tilt" from CONVENTIONS v1.
- **Resolution bands: 20 Å (structures), 7 Å (helices and β sheets), 3 Å (residues),** each spanning 1.25× either side, so 16 to 25 Å, 5.6 to 8.75 Å, 2.4 to 3.75 Å. Replaces the 20 Å and 4 Å bands. His list: 20, 7 and 3 Å, maybe 1.5 Å later.
- **Threshold, proposed:** a model or physics error passes if its power is below 10% of the shot noise power of one tilt. Reason: an error at 10% of the shot noise power costs the same as 10% less dose. For an average of N particles a systematic error stays while the shot noise power drops N times, so the line moves to 10% / N. This replaces N_max. It goes on the scoring slide and in the recommendations as a proposal.
- **Shot noise is not flat with thickness** because the plots normalize by the mean zero-loss intensity, which falls as exp(−t/L). The scoring slide must say so.
- **Mean inner potential of water:** our isolated-atom water gives 4.87 V at 1.00 g/cm³ against 4.48 ± 0.19 V measured for liquid water (Yesibolati et al. 2020), 8.7% high. Fix now in the forward model (water first; proteins after the literature review). A new session reviews the literature and owns the MIP slide, which moves into the main line.
- **Tilt geometry:** a new session builds the minimum sample geometry for a tilt series (a flat lamella at 60° has twice the projected thickness; how big must the simulation volume be?) and replaces the tilt backup slide.
- **Golden tests** becomes general advice: what any digital twin should check, with our numbers only as examples. The residual lattice backup (39) is dropped.

## Per slide

| v03 | Slide | Owner | Fix |
|---|---|---|---|
| all | speaker notes | every session | short bullet fragments only |
| 2 | opening | slide-recommend | title and text in his voice; "example benchmark" |
| 3 | atomic model | lamella-scene | drop the nested-lamellae bullet; call it an example benchmark |
| 4 | thicker lamellae | slide-hero | drop the vesicle bullet; the tomography point is tilt geometry (new slide) |
| 5 | targets at mid-plane | slide-hero | say exactly what is shown (no noise or 3 e/Å²) and what the point is |
| 6 | pixel size | slide-potential | define Δx; proper λ; drop the isolated-atom bullet |
| 7 | coarse pixels | slide-potential | rewrite for non-specialist PhDs: q_max = 1/(3Δx) with the 2/3 antialiasing factor; label the right panel; no grey footnote |
| 8 | hydrogen | slide-potential | add compute cost of explicit against united-atom H; share of compute for potentials against scattering for the slide 11 cases |
| 9 | water | slide-water | say whether united atoms apply to water only or also to proteins; same error axis as the rest |
| 10 | protein | slide-protein | same error axis; fill the missing timings; define beads or use the standard name |
| 11, 12 | physics ladder | slide-physics | fix the lower right y-axis title; define the error axis; notes give the source of every inelastic number |
| 14 | noise | slide-noise | define crowding; check the sudden onset of the crowding curve |
| 15 | beam and detection | slide-beam | define "version one"; use the 20, 7 and 3 Å bands |
| 16 | motion | slide-motion | say what the chart is for and how to read it |
| 17 | golden tests | slide-golden | general advice for digital twins, not our test results; cut the detail |
| 18 | water surrogate | slide-water | explain it plainly; add the compute time against atomic water |
| 19 | protein surrogate | slide-protein | define "stamp" (one precomputed potential per molecule, a strong phase object?); add compute |
| 20 | tradeoffs grid | slide-synthesis | impossible to read: redesign |
| 25 | scoring | slide-recommend (from forward) | move inline; why shot noise is not flat; bands; 10% threshold proposal |
| 27 | Poisson statistics | slide-noise | explain the U shape; say what crosses over |
| 28 | weak phase | slide-physics | relies on the bands defined on the scoring slide |
| 29, 30 | strong phase, multislice | slide-physics | explain each chart; add a take-home line |
| 31 | inelastic | slide-physics | add a sketch; rewrite the text |
| 32 | mean inner potential | slide-mip (new) | move inline; literature review; recommend a measurement |
| 33, 34 | aberrations, incoherence | slide-beam | clearer equations; same axes on both plots |
| 35 | tilt geometry | slide-tilt (new) | replace: state in-plane and out-of-plane size for ±60°; no unclear y axis |
| 37 | charging | slide-motion | the 50 nm and 0.025 Å sentence: say what moves and by how much |
| 38 | dose fractionation | slide-motion | compare potential build times (lookup table against integration); does biology need a new potential per frame (vibration is small; motion and damage are the reason) |
| 39 | residual lattice | dropped | |

## Status

Updated as pieces land.
