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
   - 3 meV phonon loss: passes the filter, same contrast as the zero-loss peak; careful what we call inelastic
   - recommendations, physics chart
3. **Physics is cheap, water is not**
   - one 200 nm image, M3 Max alone: 4.5 s weak phase, 99 s multislice
   - full pass on one L40S: 13 min, 76% making the water, 11% multislice
   - recommendations, time bar
4. **Proteins: atoms for averaging, anything for one tomogram**
   - 20S at 3 Å (100 nm noise, bonding correction): united-atom H 1.8 × 10⁻⁴, 3 Å map 1.5 × 10⁻³, 1 bead per residue 5.5 × 10⁻³
   - all under 10% for one tomogram; an average of 100 needs atoms
   - build time vs all atoms: united atoms 1.0× on the Mac GPU, about 0.86× on the L40S (explicit H costs 1 to 17% more, by GPU; 33.5 vs 28.7 ms per slice on the L40S); beads 3.9× (261 vs 67 s, whole lamella, L40S)
   - stamps (projected potential of a slab of the molecule), 3 Å, worst of 200 beam directions: 2 for an average of 100; 12 (20S) or 24 (ribosome) for 10,000
   - stamps save time only when 1 or 2 are enough: 12 stamps about 50 ms per 20S copy vs 9 ms to place its atoms
   - recommendations, proteins chart; stamps: protein piece
5. **Measurements, not more physics**
   - 20 Å, 200 nm: 0.5% magnification distortion 3.1× shot noise, no CTF 1.6×, each under 1% of a run (beam piece)
   - mean inner potential of liquid water: isolated atoms 4.87 V vs 4.48 ± 0.19 V measured (Yesibolati 2020), 8.7% high
   - inelastic mean free path: 395 nm with a 15 eV slit, 435 nm with 20 eV (Rice 2018); the 314 to 317 nm in use are total attenuation, not L_in (314 nm is not a Dickerson 2022 measurement)
   - aperture: our 10 mrad = 70 µm on a Krios; 100 µm (14 mrad) is the usual default
   - lamella tilt during one exposure: no measurement found
   - defocus of each tilt: needed to 95 / 27 / 6 nm at 20 / 7 / 3 Å, 200 nm (beam piece); off the v05 slide face
   - recommendations, measurement cards

If asked:
- Why shot noise grows: ⟨I⟩ = exp(−t / L); L = attenuation length of the zero-loss image inside the aperture, 1/L = 1/L_in + 1/L_out; 280 nm in the benchmark cell (10 mrad), 322 nm measured with a 20 eV slit and 14 mrad (Rice et al., J Struct Biol 204:38, 2018), about 315 nm expected at 10 mrad; 2.0× vacuum at 200 nm, 17.5× at 800 nm (scoring slide)
- Water motion: 1.8 Å rms per 3 e/Å² tilt, 11 Å over a series (motion piece, closed form)
- Magnification calibration with gold: Dickerson et al. 2024, Ultramicroscopy 256:113883
- Bands: 20 Å shape, detection; 7 Å helices as rods (from 8 to 9 Å), sheets as plates; 3 Å side chains, residue register; between 7 and 3 Å: 4.5 Å, strands separate, backbone traced (Pintilie & Chiu 2021, Acta Cryst D; Casañal et al. 2019, Curr Opin Struct Biol)
