# Panel: How Much Physics is Enough for Version One (Tue Dec 15, after the talk)

For Colin only, not a slide. Error axis: error / shot noise of one 3 e/Å² tilt, in the 20, 7 or 3 Å band. Reference: absorptive multislice, atomic proteins and water (not experiment). Grid `cell1000mip_rowc` (bonding correction).

1. **Pass line: 10% of shot noise (proposal)**
   - error at 10% of shot noise power = same cost as 10% less dose
   - average of N copies: 10% / N (100 copies: 10⁻³)
   - why 1/N, not 1/√N: the axis is power; averaging N divides noise power by N (amplitude SNR √N); a model error is the same in every copy and stays, so it needs 10% / N in power = 32% / √N in amplitude; random errors (water around each particle) average down with the noise
   - 20S as a 3 Å map (3 Å band): 1.5 × 10⁻³, passes up to N ≈ 70 (sketch slide)
   - scoring slide
2. **Thick lamellae need multislice, at every resolution**
   - thickest lamella under the 10% line: weak phase 100 nm (20 Å), 35 nm (3 Å); single scattering 102 to 149 nm; multislice 800 nm in every band
   - multislice at 200 nm: 3 × 10⁻⁵ of shot noise at 3 Å, so averages up to about 3,800 copies
   - absorptive multislice: multislice + absorptive potential for the losses a zero-loss filter removes (about 20 eV); not a full inelastic calculation
   - absorptive term: about 10% more time than multislice (109 vs 99 s, 200 nm, M3 Max GPU); sets the zero-loss dose, changes contrast under 0.03% of the shot noise of one tilt
   - 3 meV phonon loss: passes the energy filter with the zero-loss electrons, so it is not inelastic here
   - recommendations, physics chart
3. **Physics is cheap, water is not; keep water atomic for now**
   - one 200 nm image, M3 Max GPU alone, potential and propagation: 4.5 s weak phase, 99 s multislice, 109 s absorptive
   - full benchmark pass on one L40S: 13 min, 76% making the water (32 CPU threads), 11% multislice
   - continuum water misses up to 38% of the shot noise of one tilt (3 Å, 200 nm, water piece)
   - to test: bulk water as a Gaussian random field, 26× less water cost (5.6 ms per slice on the L40S against 146 ms: 137 ms making water on 32 CPU threads + 9.0 ms potential); border with proteins untested
   - recommended model, one tilt series (tilt piece): 41 tilts, 800 nm field, 200 nm lamella, one L40S, potential and propagation: 11.5 h at 1 Å pixels (20 and 7 Å bands); 0.25 Å pixels need 416 GB, over the L40S's 46 GB; making the water 7.4 h on 32 CPU threads
   - recommendations, water lines and cost box
4. **Proteins: atoms for averaging, anything for one tilt**
   - 20S at 3 Å (100 nm noise, bonding correction): united-atom H 1.8 × 10⁻⁴, 3 Å map 1.5 × 10⁻³, 1 bead per residue 5.5 × 10⁻³
   - all under 10% for one tilt; an average of 100 needs atoms
   - build time vs all atoms, 20S alone, M3 Max CPU (as protein slide 14): united atoms 1.0×, 3 Å map 0.02× (0.4× to make it from a model), beads 3.0×
   - whole lamella: united atoms 0.97× (Mac GPU), about 0.86× (L40S estimate, 33.5 vs 28.7 ms per slice); beads 3.9× (261 vs 67 s, L40S)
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
- Why shot noise grows: ⟨I⟩ = exp(−t / L); L = decay length of the zero-loss image inside the objective aperture, 1/L = 1/L_in + 1/L_out (L_in inelastic mean free path, L_out elastic scattering outside the aperture); benchmark cell 280 nm at 10 mrad, 15 eV slit; Rice et al. (J Struct Biol 204:38, 2018) measured 322 nm with a 20 eV slit and 14 mrad, where this model gives 346 nm, 7% above: compare at the same slit and aperture; 2.0× vacuum at 200 nm, 17.5× at 800 nm (sketch and scoring slides)
- Water motion: 1.8 Å rms per 3 e/Å² tilt, 11 Å over a series (motion piece, closed form)
- Magnification calibration with gold: Dickerson et al. 2024, Ultramicroscopy 256:113883
- Bands: 20 Å shape, detection; 7 Å helices as rods (from 8 to 9 Å), sheets as plates; 3 Å side chains, residue register; between 7 and 3 Å: 4.5 Å, strands separate, backbone traced (Pintilie & Chiu 2021, Acta Cryst D; Casañal et al. 2019, Curr Opin Struct Biol)
