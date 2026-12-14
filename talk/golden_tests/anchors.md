# Golden tests: test values and experimental anchors

Slide "Golden Tests for Correctness Validation" (Biohub digital twin talk, Dec 15 2026). Values from `golden_values.py` (run 2026-12-13 on CPU, 30 s), stored in `Talks/2026_CZI_cryoET/golden_tests/golden_values.json`. All at 300 kV. Errors are relative.

Source status: [R] read by this session in the paper or its abstract (Rice et al. 2018 and Dickerson et al. 2022 in full text through Colin's Chrome, 2026-12-13), [Rs] read by the sample potential session (`../sample_potential/mip_literature.md`), [S] seen only quoted (search result, README or another paper), [N] tried and not read.

## Level 1: code against analytic results

| Test | Quantity | Expected | Tolerance (proposed) | Our result |
|---|---|---|---|---|
| One-atom potential | FT of the grid potential of one O atom off the grid nodes, 0.125 Å pixels | 2π a0 e f_Kirkland(q) | 5e-4 below half the band limit | 1.8e-4 below 1.3/Å, 3.0e-3 to 3/4, 1.7e-2 to the band limit; integral 4e-8 |
| Free-space propagation | Intensity width of a Gaussian wave (σ0 = 1 Å) after 0.5 and 1 µm | sqrt(σ0² + (λz/4πσ0)²) | 1e-6 | 3.6e-10; norm change 2e-16 |
| Weak phase object | Image modulation of exp(iε cos 2πq0x), ε = 1e-4, 20 Å and 4 Å periods, 3 µm underfocus | 2ε sin χ(q0) | 1e-3 | 5.0e-9 |
| Phase per thickness | Mean potential of a 24 × 24 × 20 Å water block | isolated-atom V0 = 4.59 V at 0.94 g/cm³, σV0 = 2.99 mrad/Å | 1e-6 | 2.3e-8 |
| Flux conservation | Exit intensity plus intensity removed by the band-limit absorptive term, 100 Å, 0.5 Å pixels | 1 | 10% of the absorbed part (test) | 7.4e-5 (1% of the absorbed 0.75%) |
| Weak-phase limit | Rung 1 against rung 3, rung 2 against rung 4, one C atom, 5000 Å underfocus | equal | 2e-3 (test) | 1.2e-7, 1.2e-6; atom dark at underfocus |

## Level 2: code against code (`forward/tests/test_golden.py`, all 7 pass in 14 s)

| Test | Result | Test tolerance |
|---|---|---|
| Kirkland tables, tempest against abTEM | identical (rtol 1e-6) | 1e-6 |
| Potential against exact structure-factor sum, 0.125 Å | 1.8e-4, 3.4e-3, 1.8e-2 (to 1/2, 3/4, 1 of the band limit) | 5e-4, 5e-3, 3e-2 |
| Potential against abTEM, q < 0.51/Å, 0.05 Å | 9.3e-4 infinite projection, 2.0e-3 finite | 2e-3, 2e-2 |
| Exit wave against abTEM, 24 × 24 × 20 Å water and protein, 0.05 Å | 9.9e-4 (q < 0.5/Å), 4.8e-3 (0.5 to 1/Å); loss outside 10 mrad 0.214% against 0.207% (3%) | 5e-3, 1e-2; 5% |
| Nested lamellae in one pass against one run per lamella | 8.3e-7 | 1e-5 |
| Mean free path outside 10 mrad | multislice 1.21 to 1.23 µm (pixel study, 0.05 Å, 25 to 800 nm); first Born with interference 1.21 µm; independent atoms 1.13 µm (0.94 g/cm³) | not a test yet |
| Slice convergence | 2.5 Å against 0.625 Å: 1.0 to 1.5% image error | recorded |
| Pixel convergence | 0.25 Å against 0.05 Å: 0.8 to 8.7%; abTEM against us at 0.05 Å: 0.15 to 1.9% | recorded |

The README says the exit wave test is on "20 Å of water and protein"; the box is 24 × 24 × 20 Å, so abTEM agreement was checked only on that size (forward README, Limitations).

## Level 3: simulation against experiment

| Anchor | Value | Source | Status | Compared with our simulation |
|---|---|---|---|---|
| Mean inner potential, liquid water | 4.48 ± 0.19 V, off-axis holography in a liquid cell | Yesibolati et al., PRL 124, 065502 (2020), 10.1103/PhysRevLett.124.065502 | [R] abstract | Yes: isolated atoms give 4.87 V at 0.997 g/cm³, 9% (2.0σ) high |
| Mean inner potential, vitreous ice | 3.5 ± 1.2 V | Harscher and Lichte, ICEM-14 (1998) | [S] via [Rs] | Too uncertain to test |
| Mean inner potential, ice at 0.94 g/cm³ (slide value, v07) | 4.22 ± 0.18 V, the liquid value scaled by density (4.48 × 0.94 / 0.997) | Yesibolati et al. 2020, as on the MIP slide (`../mip/literature.md`) | [S] via `../mip` | Derived, not measured in ice; the forward model's bonding correction gives 4.225 V. Since the v07 review the slide shows the two measurements instead (liquid 4.48 ± 0.19 V, 2020; vitreous ice 3.5 ± 1.2 V, 1998) and 4.22 V only in the notes |
| Mean inner potential, proteins | none measured | `../mip/literature.md` | [S] via `../mip` | Open: shown dashed on the slide |
| Inelastic mean free path L_in, vitreous ice, 300 kV | 395 ± 11 nm with a 15 eV slit, 435 ± 30 nm with a 20 eV slit; Titan Krios, BioQuantum, 100 µm objective aperture, thickness from tomograms; removing the aperture had no measurable effect | Rice, Cheng, Noble, Eng, Kim, Carragher and Potter, J Struct Biol 204, 38 (2018), PMC6119488, Table 1 | [R] PMC full text, read in Colin's Chrome 2026-12-13 | Input to our model (395 nm), not a test |
| Inelastic mean free path L_in, ice, 300 kV (second value) | 317 nm, from the Malis formula at β = 10 mrad | Martynowycz et al., PNAS (2021), 10.1073/pnas.2108884118 | [S] via the deck literature check (`../deck/LITERATURE.md`) | Not used by us; 20% shorter than Rice's 395 nm. The 314 nm quoted elsewhere is not an L_in and not a Dickerson et al. 2022 measurement: Peet et al. (Ultramicroscopy 2019, 10.1016/j.ultramic.2019.02.007) use it as a total effective mean free path from hole drilling |
| Attenuation length L of the zero-loss image inside the objective aperture, 300 kV (Rice et al. call it the ALS coefficient); 1/L = 1/L_in + 1/L_out | 322 nm (sd 6 nm, n = 4), total zero-loss attenuation with a 20 eV slit and a 100 µm objective aperture (thickness from the energy filter); 3,329 nm without energy filter, 100 µm aperture (thickness from 15 to 20 nm aldolase ice); 78,788 nm with no aperture ("unusably high"). The paper states no angle; with the Krios C-TWIN lens (f ≈ 3.5 mm) a 100 µm aperture is about 14.3 mrad and a 70 µm aperture 10.0 mrad (deck literature check, from facility specifications, [S]), in line with their remark that the unfiltered Krios passes information to about 1.4 Å | Rice et al., J Struct Biol 204, 38 (2018), Table 2 | [R] PMC full text | Yes (`aperture_loss.py`). Losses add as rates. Our multislice (pixel study, 0.05 Å, saved coefficients to 14.8 mrad) gives L_out = 1.21 to 1.23 µm at 10 mrad and 1.68 to 1.72 µm at 14.1 mrad (abTEM 1.25 to 1.26 and 1.75 to 1.79; first Born with water interference 1.21 and 1.65 µm, independent atoms 1.13 and 1.64 µm, at 0.94 g/cm³). The literature check's calculated L_out(10 mrad) ≈ 1.14 µm matches our independent-atom value. For pure ice the deck uses the physics ladder session's first Born (`talk/physics_ladder/aperture_loss_vs_angle.json`, 13:02 on 14 Dec): L_out = 1639 nm at 14 mrad, so with L_in = 435 ± 30 nm (the 20 eV slit used for L) L = 343.8 nm, 7% above 322 ± 6 nm; at 10 mrad L_out = 1209 nm and L = 320 nm. The multislice values above (L = 346 nm at 14.1 mrad, 8%) come from a water column with ubiquitin, not pure ice, and are no longer quoted. The literature check's "L_out ≈ 1.7 µm matches Rice" pairs L with the 15 eV L_in of 395 nm (which gives 321 nm at 14 mrad); that mixes slits. Their own 322 and 435 nm imply L_out = 1.24 µm (1.03 to 1.57), which our model reaches near 10 mrad (physics ladder session: 10.2 mrad, 8.6 to 13.3, `talk/physics_ladder/aperture_loss_vs_angle.py`). On the slide (v07) only the measured value appears, L = 322 ± 6 nm; slit and aperture are in the notes. Their filterless attenuation length, 3.3 µm, would need about 23 mrad in this model; it came from very thin ice (log ratio about 0.005) |
| Aperture-limited transmission against ice thickness | Simulated with py_multislice on GROMACS ice, compared with ice-channel thickness at 120, 200, 300 kV; tomography at 200 kV up to 100 nm, "reasonable agreement"; thickness error from IMFP uncertainty below 10% | Brown and Hanssen, Commun Biol 5, 817 (2022), 10.1038/s42003-022-03698-x | [R] Europe PMC full text (figures not read) | Not compared |
| Thon rings of pure amorphous ice | Ring centred on the 3.7 Å ice peak; mean squared displacement 1.1 Å² per e/Å² at 300 keV (0.37 Å² per direction); optimal exposure about 4 e/Å² per image; measured spectra within 5% of their noise model | McMullan, Vinothkumar and Henderson, Ultramicroscopy 158, 26 (2015), 10.1016/j.ultramic.2015.05.017 | [R] PMC full text to Fig. 6; ice thickness not in the part read | Not compared |
| Thickness from Thon ring modulation | about 5 nm accuracy | Elferich, Kong, Zottig and Grigorieff, eLife (2024), CTFFIND5 | [S] search snippet; [N] eLife challenge page | Not compared |
| Defocus fading of the gold 111 reflection (2.35 Å) for energy-loss electrons, 100 Å gold on 2000 Å amorphous carbon (1.7 g/cm³), 300 kV Krios, 6 eV slit | FWHM in defocus 5600 ± 800 Å at 9 eV loss, 3400 ± 500 at 15 eV, 2600 ± 200 at 23 eV, 1800 ± 300 at 30 eV; their multislice gives 5800, 3500, 2200, 1700 Å | Dickerson, Lu, Hristov, Dunin-Borkowski and Russo, Ultramicroscopy 237, 113510 (2022), PMC9355893, Table 1 | [R] PMC full text, read in Colin's Chrome 2026-12-13 | Not compared. Our model removes inelastic electrons and does not image them. A test case for an inelastic forward model, with measured spectra for 200, 500 and 2000 Å carbon (19% and 56% inelastic for 500 and 2000 Å) |
| Ice ring in single-particle power spectra against ice thickness, 300 kV | The 3.9 Å ice ring appears only once the ice is 50 to 75 nm thick and grows with thickness (25 nm bins, thickness from the energy filter) | Rice et al. 2018, Fig. 3 | [R] text; figure not read | Not compared; a second Thon ring anchor next to McMullan et al. |
| Contrast of a known particle in ice of known thickness | none found | | | No reference dataset |

## Errors caught by tests in this project

- Water lattice, first version: 14% of the 3.16 Å seeding-grid amplitude (scene README); measured here 13.6% on a 200 Å footprint (`water_lattice.py`). Found by the scene session's projection check; fixed at 16:05 with a four-cell jitter.
- Water lattice, second version: 0.13% of the grid amplitude with the same phase at every depth (scene README, 6.5 million molecules). At the diffuse level in a 200 Å × 50 nm box (measured here), 30 times the diffuse level at (316, 0) in the 25 nm cell1000 lamella (forward session notes, 16:35). Found by the forward session; fixed at 16:41 by a random offset of every grid row (scene commit 5bc0f16). After the fix: 0.1 to 5.3 times the diffuse level at 25 nm (forward notes, 16:50).
- abTEM's infinite projection loses potential power near the band limit on coarse grids (0.55 of the exact power at 2/3 Nyquist, 0.125 Å pixels), found by the potential test against the exact structure-factor sum. Checked in the source: `abtem/integrals.py` `sinc()` uses sin(k)/k with k in cycles per pixel (no factor π) and is not the transfer function of the bilinear deposit.
- One bead per lipid gave 7 to 10 times the atomic power at 20 to 30 Å (forward README, row (a)); lipids are now 7 beads each.
- The forward README section "Limitations, Water lattice" still describes the residual lattice as present; it is out of date since the 16:41 water.
