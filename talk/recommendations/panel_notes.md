# Panel: How Much Physics is Enough for Version One (Tue Dec 15, after the talk)

For Colin only, not a slide. Error axis: error / shot noise of one 3 e/Å² tilt, in the 20, 7 or 3 Å band. Reference: absorptive multislice, atomic proteins and water (not experiment). Grid `cell1000mip_rowc` (bonding correction).

1. **Pass line: 10% of shot noise (proposal)**
   - why 10%: an error of power ε × the shot noise acts as added noise, the same as a dose cut of ε / (1 + ε): 9% at 10%, 23% at 30%, 50% at 100%
   - resolution: particles needed N ∝ exp(B / 2d²) (Rosenthal & Henderson 2003, J Mol Biol 333:721), so losing 1 + ε moves 1 / d² by 2 ln(1 + ε) / B; with B = 100 Å² (assumed) a 3 Å average moves to 3.03 Å at 10%, 3.07 Å at 30%, 3.21 Å at 100%; also the same as needing 1 + ε times the particles
   - caveat: this treats the model error as extra noise; a systematic error does not average down, which is why the pass line for an average of N is 10% / N
   - average of N copies: 10% / N (100 copies: 10⁻³)
   - why 1/N, not 1/√N: the axis is power; averaging N divides noise power by N (amplitude SNR √N); a model error is the same in every copy and stays, so it needs 10% / N in power = 32% / √N in amplitude; random errors (water around each particle) average down with the noise
   - 20S as a 3 Å map (3 Å band): 1.5 × 10⁻³, passes up to N ≈ 70 (sketch slide)
   - scoring slide
2. **Thick lamellae need multislice, at every resolution**
   - thickest lamella under the 10% line: weak phase 100 nm (20 Å), 35 nm (3 Å); single scattering 102 to 149 nm; multislice 800 nm in every band
   - multislice at 200 nm: 3 × 10⁻⁵ of shot noise at 3 Å, so averages up to about 3,800 copies
   - absorptive multislice: multislice + absorptive potential for the losses a zero-loss filter removes (about 20 eV); not a full inelastic calculation
   - absorptive term: sets the zero-loss dose; leaving it out changes contrast by under 0.2% of the shot noise of one tilt to 800 nm (0.005% at 200 nm, ladder summary); absorptive 34 s against multislice about 31 s (estimate) per 200 nm image on one L40S
   - 3 meV phonon loss: passes the energy filter with the zero-loss electrons, so it is not inelastic here
   - recommendations, physics chart
3. **Physics is cheap, water is not; keep water atomic for now**
   - one 200 nm image on one L40S, atoms made (forward HPC table): weak phase 1.4 s, strong phase 1.3 s, single scattering 9 s, multislice 31 s (estimates, Mac / 3.2, good to about 2×), absorptive multislice 34 s (potential 23 s, binning 3 s, transmission and propagation 8 s; 43 ms per slice)
   - making the atomic water: about 2 min per 200 nm on 32 CPU threads; scene about 20 s
   - 25 to 800 nm pass, all five models: 14 min with the water made in the run (about 8 min of it water), 6 min with cached water
   - continuum water leaves out solvent noise, up to 38% of the shot noise of one tilt (3 Å, 200 nm, water piece)
   - to test: bulk water as a random field; it skips making the water (about 2 min per 200 nm on 32 CPU threads) and draws a slice in 5.6 ms against 9.0 ms for the explicit potential (one L40S); its border with proteins is untested
   - recommended model, one tilt series (tilt piece): 41 tilts, 800 nm field, 200 nm lamella, one L40S, potential and propagation: 13.9 h at 1 Å pixels (20 and 7 Å bands); 0.25 Å pixels need 416 GB, over the L40S's 46 GB; making the water 7.4 h on 32 CPU threads
   - recommendations, water lines and cost box
4. **Proteins: atoms for averaging, anything for one tilt**
   - 20S at 3 Å (100 nm noise, bonding correction): united-atom H 1.8 × 10⁻⁴, 3 Å map 1.5 × 10⁻³, 1 bead per residue 5.5 × 10⁻³
   - all under 10% for one tilt; an average of 100 needs atoms
   - build of one 20S proteasome on one L40S (protein piece estimates from forward's table): all atoms with H 13 ms, united atoms 13 ms, 3 Å map 0.2 ms, 1 bead per residue 51 ms
   - stamps (projected potential of a slab of the molecule), 3 Å, worst of 200 beam directions: 2 for an average of 100; 12 (20S) or 24 (ribosome) for 10,000
   - stamps save time only when 1 or 2 are enough: 12 stamps about 50 ms per 20S copy vs 9 ms to place its atoms
   - recommendations, proteins chart; stamps: protein piece
5. **Measurements, not more physics**
   - 20 Å, 200 nm: 0.5% magnification distortion 3.1× shot noise, no CTF 1.6×, each under 1% of a run (beam piece)
   - mean inner potential: liquid water 4.48 V (Yesibolati 2020); vitreous ice 3.5 ± 1.2 V (Harscher and Lichte 1998); protein: none; isolated atoms give 4.87 V for water
   - inelastic mean free path: 395 nm with a 15 eV slit, 435 nm with 20 eV (Rice 2018); the 314 to 317 nm in use are total attenuation, not L_in (314 nm is not a Dickerson 2022 measurement)
   - aperture: the benchmark's 10 mrad = 70 µm on a Krios; 100 µm (14 mrad) is the usual default
   - lamella tilt during one exposure: no measurement found
   - tilt series of a known particle at measured thickness: none found
   - defocus of each tilt: needed to 95 / 27 / 6 nm at 20 / 7 / 3 Å, 200 nm (beam piece); off the v05 slide face
   - recommendations, measurement cards

If asked:
- Why shot noise grows: ⟨I⟩ = exp(−t / L); L = decay length of the zero-loss image inside the objective aperture, 1/L = 1/L_in + 1/L_out (L_in inelastic mean free path, L_out elastic scattering outside the aperture); benchmark cell 280 nm at 10 mrad, 15 eV slit; Rice et al. (J Struct Biol 204:38, 2018) measured 322 nm with a 20 eV slit and 14 mrad, where this model gives 344 nm, 7% above (L_out 1639 nm): compare at the same slit and aperture; 2.0× vacuum at 200 nm, 17.5× at 800 nm (sketch and scoring slides)
- Water motion: 1.8 Å rms per 3 e/Å² tilt, 11 Å over a series (motion piece, closed form)
- Magnification calibration with gold: Dickerson et al. 2024, Ultramicroscopy 256:113883
- Bands: 20 Å shape, detection; 7 Å helices as rods (from 8 to 9 Å), sheets as plates; 3 Å side chains, residue register; between 7 and 3 Å: 4.5 Å, strands separate, backbone traced (Pintilie & Chiu 2021, Acta Cryst D; Casañal et al. 2019, Curr Opin Struct Biol)
