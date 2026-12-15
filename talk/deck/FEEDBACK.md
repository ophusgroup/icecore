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

---

# Colin's review of the v04 draft (14 December 2026, about 06:00)

His summary: "Overall this is VERY good, keep up the good work and make 05 even better. Main point is less bullets, much of the text can be moved up to top or middle, ideally 1 take home message at the bottom for each slide." Slide numbers below are v04 numbers.

## New rules for every slide (added to the ten above)

11. **One take-home line at the bottom of each slide, two only if you must.** Everything else moves to the top of the slide, beside or above the plots, or into the plot titles. The bottom is only for the take-home line.
12. **Fewer bullets.** Write a plain sentence where it is not a list. Stacks of 3 or 4 bullets are hard to read.
13. **No AI phrasing, in titles or text.** His rewrites:
    - "A digital twin needs a sample model and a forward model; both set error and cost" becomes "Digital twin needs sample model and forward model; evaluate errors and costs from both".
    - "Benchmark: How We Score Each Model" becomes "Benchmark: Scoring Each Model".
    - "At 60° the beam crosses 2t, and the field covers twice its width plus a walk of t tan θ" becomes "At 60° tilt the projected sample thickness is 2t; width required increases by [a plain number]".
14. **Every statement says what it is compared with.** "Under 10%" is always "under 10% of the shot noise of one tilt".
15. **Label every color, on every chart,** in a legend or directly on the data.
16. **Speaker notes: no empty lines** (they don't fit on the presenter screen).
17. **Plain numbers:** 800 M atoms, not 8 × 10⁸; λ = 0.02 Å, not "where λ = 0.020 Å is the wavelength at 300 kV".
18. **No "our" numbers in general advice.** The audience wants advice for any cryoET digital twin.
19. **Define L and L_in wherever they appear,** with a citation.
20. **Every slide gives a compute cost** next to its accuracy (motion slide 19 had none).

## Decisions for v05 (Colin can override)

- **Rung 5 is renamed "absorptive multislice":** multislice plus an absorptive potential that removes the electrons a zero-loss energy filter rejects. It is not an inelastic multislice. A full inelastic calculation, which propagates the energy-loss electrons, is far more costly and nobody does it at this scale. Phonon losses are meV, so those electrons pass the energy filter and add to the zero-loss image as thermal diffuse scattering. "Inelastic" on our slides means energy losses the filter removes (plasmon and valence, about 20 eV in ice).
- **Anti-aliasing:** θ_max = f λ / (2Δx), where f is the fraction of the Nyquist frequency kept. f = 2/3 (abTEM, Kirkland) gives λ/(3Δx); f = 1/2 (PRISM tutorial) gives λ/(4Δx). Colin wrote λ/(2fΔx), which inverts f. For a fixed θ_max, going from f = 0.67 to 0.95 makes the pixels 1.42× larger and the pixel count 2× smaller, so about 2× faster. The error that costs needs a test.
- **Ice MIP:** our model gives 4.22 V for vitreous ice at 0.94 g/cm³ (liquid 4.48 V × 0.94/0.997). Colin's 3.5 V question goes to slide-mip with a fresh literature check: if a vitreous ice measurement near 3.5 V exists, the slide must reconcile it with ours.
- **Acknowledgements:** Stanford (his group, postdocs and PhD students, from `~/repos/site/landing/people.md`, 18 Nov 2026) and Berkeley Lab only. Logos for TU Delft, Ruhr Bochum and Max Planck go too.
- **New slides:** a grid at 100% of shot noise after the 10% grid (synthesis); two take-home slides, Accuracy and Computational Cost (synthesis); the mid-plane targets become a noise-source image grid, one slide per protein (hero).

## Per slide (v04 number, owner, fix)

| v04 | Slide | Owner | Fix |
|---|---|---|---|
| 2 | Opening | slide-recommend | "more physics" label at the arrow's head, not its tail; his rewrite of the subtitle line |
| 3 | Scoring | slide-recommend | title "Benchmark: Scoring Each Model"; bands checked by literature; pass line made clearer; the chart has no x axis, so either give it one or drop it; define L with a citation |
| 4 | Atomic cell lamella | lamella-scene | 800 M atoms |
| 5 | Thicker lamellae | slide-hero | say why the Gaussian filter (display only?) and why a 10 mrad aperture (literature check) |
| 6 | Tilt geometry | slide-tilt | overlapping text, clearer plot labels, his rewrite of the width bullet with a plain number |
| 7 | Mid-plane targets | slide-hero (+ noise data) | new figure: columns are the thickness series; signal rows are no noise, solvent noise, solvent + Poisson noise (3×6); below them, the two residuals against no noise (2×6); ribosome and proteasome on separate slides, or side by side |
| 8 | Atomic potentials, pixel size | slide-potential | θ_max = fλ/(2Δx) with f defined; f = 2/3 conservative; cost against error from f = 0.67 to 0.95; λ = 0.02 Å; replace the cone sketch with the in-plane (kx, ky) disk with the square or round anti-aliasing aperture drawn; one take-home line |
| 9 | Coarse pixels, absorbed electrons | slide-potential | label the colors; his line "Absorptive potential with 0.25 Å pixels will lose 99.8% of the e⁻ at 800 nm", also for 50 and 200 nm (check the numbers) |
| 10 | Hydrogens | slide-potential | add the lookup table against integration timing to the cost chart |
| 11 | Mean inner potential | slide-mip | is 4.2 V the recommendation and the best study; liquid water against vitreous ice (density; his 3.5 V); where 0.92 comes from, naming the model; check "no vitreous ice value since 1998"; notes without empty lines |
| 12 | Water representation | slide-water (+ forward for phonons) | labels a reader can follow: what random and systematic mean (water arrangement? vibration? does it change during imaging?); what we do about thermal vibration (frozen phonons, about 0.05 Å rms at 100 K?) and whether TDS matters |
| 13 | Protein representation | slide-synthesis (take_home.md) | take-home lines say "of the shot noise of one tilt" |
| 14, 15 | Projection to multislice | slide-physics | rung 5 renamed; move the lower-left crop about 30% toward lower left to include round and membrane structures; sketches as 1 + iσV, exp(iσV), with σ and V defined |
| 16 | Slice and pixel convergence | slide-physics | slices up to 10, 20 and 40 Å, to find where the error reaches 10% of the shot noise of one tilt; log axis for slice thickness |
| 17 | Noise | slide-noise | label the colors; three of the bullets go to the top; bottom only the take-home line |
| 18 | Beam and detection | slide-beam | the tier definition becomes the heading at the top; sentences instead of bullet stacks |
| 19 | Motion and charging | slide-motion | add a compute cost estimate |
| 20 | Golden tests | slide-golden | define L (attenuation length) and L_in; no "ours" numbers; rewrite "a randomly placed solvent must not keep its seeding grid" |
| 21 | Water surrogate | slide-water | needs numbers, error and cost; estimates if not measured |
| 22 | Protein surrogate | slide-protein | no comment; apply the general rules |
| 23 | Tradeoffs grid | slide-synthesis | add the same grid at 100% of shot noise on the next slide |
| 24 | Take home | slide-synthesis | split into "Take Home Messages: Accuracy" and "Take Home Messages: Computational Cost" |
| 25 | Recommendations | slide-recommend | rung 5 naming; make the point that a 3 meV loss is not different in contrast from the zero-loss peak, so be careful what we call inelastic |
| 26 | Acknowledgements | orchestrator | Stanford group and Berkeley only |

## v05 status (14 December, about 07:30)

- Built from the corrected-water reruns (`cell1000mip_*`): grid, ladder, noise, protein, water and recommendation numbers. 42 slides; validate, OMML and width checks pass (the 5 known long titles).
- New slides: noise images for ribosome and proteasome, the 100% grid, take-homes split into Accuracy and Computational Cost, and the acknowledgements piece.
- Lessons from this round:
  - Error / shot noise peaks at 200 to 400 nm and falls at 800 nm, because the zero-loss beam drops to 6%. Grid numbers are the first crossing, not the thickest pass.
  - United-atom savings depend on the GPU: 1% on the Mac, about 14% on the L40S.
  - The coarse-pixel limits must use the same zero-loss shot noise as the grid.
  - Cambria Math line heights overlap only in PowerPoint; use fixed point line spacing.
- Waiting on: the frozen-phonon tests (tickets 10 and 11), the anti-aliasing f test (ticket 9), the L40S per-rung times for the ladder, and a PowerPoint look for overlaps.
- Colin decided (07:50): keep three bands (20, 7, 3 Å) for this talk. The 4.5 Å strand-separation scale is mentioned in the scoring notes only.
- Phonons done (11:00): leaving out thermal vibration costs 0.15% of the shot noise of one tilt at 3 Å, 200 nm; frozen phonons beat static atoms only past 24 to 30 configurations. Static atoms are enough.

# Colin's review of the v05 draft (14 December 2026, about 11:15)

Verbatim:

> 3 - I miss the little sketches, they could be put back in before this slide (maybe combined as a transition)
> 3 - why is it 0.1 / N, not 0.1 / sqrt(N) ? Shouldn't N sub tomo averages give us sqrt(N) dependence on SNR?
> 5 - I am still confused about the 10 mrad objective aperture - aren't most cryoET experiments performed in full bright field, no aperture?
> 6 - the timing at the bottom doesn't say if it's multislice, lookup table proj pot, etc.
> 10 - chart on the right still has no clear legend, why are some lines going up and others down, still confusing
> 25 - going to 100% shot noise was too lenient, can we add in something like 30% in between? Need to see the transition
> and any other clarity / quality improvements you think of, make this talk super useful, 100% accurate and colin voice and style

## Per slide (v05 number, owner, fix)

| v05 | Slide | Owner | Fix |
|---|---|---|---|
| 3 | Scoring each model | slide-recommend | new slide before it with the v04 sketches (shot noise against thickness, pass-line levels); say the axis is power: averaging N divides noise power by N (amplitude SNR as √N), so a systematic error passes under 10%/N in power, about 32%/√N in amplitude; random errors average with the noise |
| 5 | Thicker lamellae | slide-hero, forward | aperture: literature check on cryoET practice; forward scopes a 10 / 14.3 mrad / no-aperture comparison on the reference |
| 6 | Tilt geometry | slide-tilt | every time states forward model, potential method, slices, pixels, GPU |
| 10 | Coarse pixels | slide-potential | right chart: direct labels and why each method goes up or down; y axis relative to the 0.25 Å reference; say why points are missing in the middle chart |
| 25 | 100% grid | slide-synthesis | add a 30% grid between 10% and 100%, identical layouts, parallel titles |
| all | | orchestrator | independent accuracy and clarity review of every slide |

## v06 status (14 December, about 13:00)

- 45 slides (31 main, 14 backup); validate, OMML (80 equations) and width checks pass (4 known long titles).
- Done: sketch slide before scoring with the power vs amplitude explanation; tilt times labelled; coarse-pixel chart relabelled; 30% grid; objective aperture answered (literature: 70 or 100 µm is standard; forward: no aperture adds a flat background, SNR per tilt 0.84× at 200 nm, image change under 10% of the shot noise of one tilt) with a new backup slide; independent review fixes across all pieces; notes take-home lines now copy each slide's own bottom line.
- Open: talk is 20 min plus 10 min questions; Colin to choose the cut (five flagged slides, or about 22 main). Nothing checked in PowerPoint yet.
- Colin decided (14 Dec, about 13:10): no cut; he speaks quickly and keeps all 31 main slides.

## v07 (14 December, about 13:40)

Colin's v06 notes (verbatim in the session): 10% justification; less text; slide 3 aperture; slide 4 method drawings; slide 7 too busy; slides 12/14 HPC only; slide 15 undefined 20S; slide 16 earlier; slide 21 motion cost unclear; slide 24 HPC estimates; slide 28 solvent noise; slide 29 why not 10×, 80 Å slices; IAM integration vs lookup; DFT bonding and charge transfer.

Done:
- Order: methods slide (with the drawings) is slide 3; drawings also head the opening grid columns; grids come right after the sample model; MIP before bonding and charges.
- 10% pass line: table on the sketch slide, treated as noise: 9% dose, 3 Å to 3.03 Å at B = 100 Å² (Rosenthal & Henderson 2003).
- Aperture slide in main: keep the aperture; without it SNR per tilt drops to 0.84× at 200 nm, 0.50× at 800 nm.
- New slides: "Sample: Potential Lookup or Integration" (agree to 1e-5 of the shot noise; integration 5× the time) and "Sample: Bonding and Charged Residues" (screened charges 3 to 6% at 20 Å, 7× bonding; bare charges an unphysical upper bound; full DFT 2,500 core-hours per 12,000-atom protein).
- HPC times only (forward/hpc_times.json): 34 s per 200 nm image for absorptive multislice on one L40S; other rungs estimated.
- Motion: about 6× a static tilt (atoms read once per tilt 16 s, potential and multislice per frame 18 s).
- Slices: 80 Å passes every band, 3× faster than 2.5 Å (water column), about 4× full cell (estimate).
- Tilt series: 13.9 h on one L40S at 1 Å pixels (was 11.5 h; binning now counted).
- Ice L at 14 mrad, 20 eV: 344 nm, 7% above Rice (346 nm was stale).
- Independent review fixes: definitions, run vs pass, f renamed k for the Nyquist fraction, surrogate saving about 15% GPU time (not 26×), golden-test sources.
- Notes take-home now copied from each slide's own bottom line (take_home.md no longer read).
Open: nothing checked in PowerPoint.

## v18 (14 December, evening)

Rebuilt from the pieces (Colin: "Rebuild as v18", "but keep the lessons from 17"). v17 was an edit of v07 by another agent, checked in PowerPoint for Mac.

Kept from v17:
- PowerPoint for Mac fixes: plain Cambria Math equations, whole-token subscripts, take-homes clear of the logo, overflow and label fixes. Rules in CONVENTIONS.md, checks in assemble.py.
- Structure: Accuracy as four themes, Cost as costs against savings, golden tests as three tiers, a backup index (each title links to its slide; a backup title links back).

Not kept: the "Takeaway:" banner with an edge stripe, the footer progress bar (9.5 pt), the longer sentences, and the claim that the savings combined make a full tilt series practical (never tested together).

New backup slides: energy filter (slit width and artifacts), one model for all motion, beam effects over a tilt series, radiation damage in ice and protein. The bonding slide is now a decision table.

assemble.py also puts every take-home in the same box and sets lines over 11.5 in slightly smaller (18 pt or more), since PowerPoint for Mac wraps early.

Not yet checked in PowerPoint.

## v18 review (15 December, 06:00) for v19

2 grid without sketches; 3 say what "2×" means; 6 split into "What a 10% Error Means" and "One Tomogram or an Average" (talk/deck/pass_line.py); 11 images from each method on the slide before the differences; 12 legend on the center chart; 14 "good enough for 20 and 7 Å structures"; 15 redone: 2D lookup table (5 x 5 sub-pixel shifts) against abTEM's infinite (2D) and finite (3D) projections; 17 bonding is a correction factor, Poisson-Boltzmann per protein; 19 plain words for systematic and random; 30 units on every percent; 31 a recommend column.
Found while making it: the slide 11 chart plotted raw error, not error / shot noise; slides 8 and 9 still used the run from before the bonding correction.
v19 built 15 December, 06:36. Charged residues changed from "for averages" to always include (4% GPU time for a 5.5% error). assemble.py now rewrites bare bands on the slide faces (REFACE) and "lookup-table potentials" in the notes: the benchmark uses the 2D FFT.

## v20 (15 December, Colin's own edit of v19, 56 slides; do not rebuild over it)

Slide 9, "What a 10% Error Means": "not fully justified, the audience will push back". Replaced by "Meaning of 10% Error" (meaning10.py, one slide to paste). What failed and why:
- v01 put 10% next to FSC = 0.143 without linking them: "this slide still makes NO SENSE ... seems arbitrary".
- v02 showed the FSC = 0.143 limit moving from 3.00 to 3.03 Å, his idea, but the 3 Å was assumed: "where does no error 3 A come from? this seems unmotivated".
- v03 starts from a measured average (Tegunov 2021, 17,890 ribosomes in cells, 3.5 Å, B = 86 Å²): 10% model error = 10% more noise = 10% more particles for the same resolution, at any resolution.
Lesson: start from a measured number, and show the link between the limit and what the audience cares about.
- v04 and v05 (meaning10_bars.py): "make it much EASIER to understand, rethink it". One picture: Poisson noise bar, model error stacked on top, particles needed below. v05 says power (variance) and SNR as √N, because he asked whether it scales with N or √N.

Slide 20, "2D Lookup, 2D FFT, 3D Integration": "where is 2D integration? It should be sitting between 2D FFT and 3D integration". Added, with its own error and time (62 to 110 ms per slice, L40S estimate, about 4x slower than the FFT and 4x faster than 3D). New title "2D and 3D Atomic Potentials". He says abTEM does not use an FFT; abTEM 1.0.8 integrals.py does for projection="infinite" (its default), so the slide names abTEM only on the 3D row and the notes give the detail.

## v21 to v22 (Dec 15, build_v22.py)

- "I tried to re-order to benchmark, sample, then physics. But now some of the order is scrambled, like when we introduce the 10% cutoff." Benchmark now runs: cell, thicker lamellae, noise (ribosome, proteasome, all three), 10% threshold, 10% / N, three bands. Every later slide uses the bands and the pass line, so both come first. Then sample, physics, tradeoffs, beam effects, tilt series, surrogates, golden tests, take home, recommendations.
- Slide 2 numbers the sections 1 to 7; the file has PowerPoint sections with the same names.
- Titles: "Error of Each Forward Model" was on two slides; the one that defines the bands is "Benchmark: Error in Each Resolution Band". Motion and tilt geometry are no longer "Sample".
- Golden tests: three rows of three with a small picture each (talk/golden_tests/fig_cards.py). "remove crap like no seeding-lattice spots": never put our own past errors on a slide.
- Protein slide: "helices and side chains need atoms" was not what the chart shows (3 and 7 Å maps pass for one tilt), now "3 Å averages need atoms".

## v22, edits in place (Dec 15, patch_v22.py)

- Colin: what is the bonding factor and is there a citation; image and error panels on 18 and 19 not aligned and not square; slide 33 too busy, no headings with a colon and a description.
- 13: "bonding correction", with the formula on the slide; 4.48 V for liquid water is Yesibolati et al. (PRL 2020), the shape in q is our approximation.
- 18 and 19: the same square panels at the same place on both slides; square error charts; contrast against thickness on 18.
- 33: one-word headings, two plain sentences each, no cards and no bottom line.
- 34 and 35: bottom lines as plain sentences (patch_v22_lines.py).

## v22 to v23 (Dec 15, build_v23.py, fig_v23.py)

- Colin: simplify and combine points so there is time for every topic; clarity first.
- 25 main slides instead of 36. Combined: bonding and charge, slice and pixel size, surrogates, recommendations (plain list). The noise slide now introduces the three bands.
- In the backup, all linked from one index of 30: ribosome and proteasome noise, error in each band, mean inner potential, full bonding table, hydrogens, band limit, coarse pixels, 30% and 100% pass lines, aperture, both surrogate slides, and the old recommendations charts.

## v23 to v24 (Dec 15, build_v23.py --v24)

- Colin: he likes the old recommendations, hydrogen, beam effects, pixel size and surrogate slides, and wants it closer to v22 because he talks quickly.
- 33 main slides, as in v22 except: one combined 'Sample: Bonding and Charge', and proteasome noise, the mean inner potential slide, the full bonding table and the 100% pass line in the backup.

## v24 to v25 (Dec 15, build_v23.py --v25, fig_v25.py)

- Ice and bonding slides of v22 are back; the combined one is gone.
- Hydrogen: three charts over the full width, with the error in an average of 20S proteasomes.
- Water: layout of v18 again. Errors are per simulated image (one tilt or one dose fraction), never per particle.
- 100% pass line is back in the main talk. Objective aperture is in the backup, with the fuller text of v06.
- Accuracy: one chart instead of text. Colin does not want walls of text.

## v25 to v26 (Dec 15, patch_v26.py, fig_v26.py)

- Colin asked if slide 31 covers everything in the talk. Added: optics (CTF, magnification, thickness at 60° tilt, detector blur), charging, 2D potentials, and the 10% / N limit for averages.
- Corrected the note on aspherical bonding density (Kulik et al. 2025).

## v26, charging (patch_v26_charging.py, v26 updated in place)

- Colin: charging cannot be ignored; embedded charges and ejected electrons make strong local fields which deflect the beam, and 0.03% is too low.
- The 0.03% was one smooth lens with the charge measured in thin ice over holes. It is now shown as that, and the charge of a lamella as unknown (Beam Effects, Accuracy, Recommendations, the backup slide Sample: Charging).
- talk/motion/charging_range.py: error against charge. 10% of the shot noise of one tilt needs 20× the thin ice charge (3 Å, 100 nm field), or about 0.14 trapped charges per nm³, 1 per 200 energy losses of a 41-tilt series.
- All slides proofread: comma splices and colons in the take-home lines of slides 2, 4, 15, 27 to 30, 44, 51; slide 15 now gives N = 500 like the hydrogen slide.

## v26 to v27, focus on the brief (patch_v27.py)

- Colin: edit pass against the organizers' four questions; move slides to the backup if they truly do not help; he does not like "Golden Tests for Correctness Validation".
- To the backup: Noise on a Ribosome, 2D and 3D Atomic Potentials, Bonding and Charged Residues, the nine-card golden tests slide.
- New: "Golden Tests: Reference Cases to Share" (one atom, same atoms in two codes, a known protein) and "Surrogates: Which Steps to Replace" (water and proteins yes, multislice and camera no; multislice is differentiable).
- 32 main slides, 22 in the backup.

## Threshold slide (slide6_threshold.py, single slide to paste into v27)

- Colin: new title "Threshold Model Error – 10% of Poisson Error?", no N particles, a better reason for 10%.
- Model error now counts as lost electrons: 10% is a dose of 2.7 instead of 3 e/Å², next to losses in the experiment (25 nm more lamella 9%, camera 28%, 200 nm lamella 51%).
- He did not like the lost-dose version or its top sentence. v02: image minus model for one tilt at 1, 10, 100 and 1,000% model error, above the total noise curve (fig_threshold.py); no top sentence.

## Slide 23 (slide23_motion.py, single slide to paste into v27)

- Colin: the 2 and 10 mrad lamella tilts are unreasonable. Replaced with the local motion measured in lamellae, 1 and 6 Å per tilt (Kong et al. 2026).
