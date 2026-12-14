# Literature check for the v05 review questions (14 December 2026)

A subagent read primary sources and code; its own calculations are marked "calc". Use these citations on the slides.

## Resolution bands (Colin: "I am NOT a biologist")
- Helices appear as rods at about 8 to 9 Å; at 5 to 10 Å sheets look like thin plates. Strands separate at about 4.5 Å. Backbone and large side chains are visible at about 3.8 Å, and side chains are clear below about 3 Å. Waters and ions need 2 Å or better; hydrogens about 1.2 Å.
  - Casañal, Shakeel & Passmore 2019, Curr Opin Struct Biol, 10.1016/j.sbi.2019.06.009
  - Pintilie & Chiu 2021, Acta Cryst D, 10.1107/S2059798321006069
  - Baker, Ju & Chiu 2007, Structure, 10.1016/j.str.2006.11.008
  - Nakane 2020 (10.1038/s41586-020-2829-0) and Yip 2020 (10.1038/s41586-020-2833-4), Nature
- The best in-cell subtomogram averages reach about 3.5 Å (Tegunov 2021, Nat Methods, 10.1038/s41592-020-01054-7), so cryoET needs no band below 2 Å yet.
- Template matching mostly uses low-resolution templates, but adding higher-resolution information clearly helps (Cruz-León 2024, Nat Commun, 10.1038/s41467-024-47839-8).
- Verdict: 20 Å (shape, detection), 7 Å (helices as rods, sheets as plates) and 3 Å (side chains, residue register) are defensible. The gap is 4.5 Å, where strands separate and the backbone can be traced.

## Objective aperture
- With the Krios C-TWIN lens, f ≈ 3.5 mm: a 70 µm aperture is 10.0 mrad (about 2.0 Å at λ = 0.0197 Å) and a 100 µm aperture is 14.3 mrad (about 1.4 Å). The 100 µm aperture is the usual default.
  - ESRF CM01 specs; Cambridge cryo-EM facility notes, https://facilities.bioc.cam.ac.uk/cryo-em/resources
- So our 10 mrad is the 70 µm aperture on a Krios.
- Simulator defaults:
  - InSilicoTEM: 100 µm aperture with f = 4.7 mm, which is 10.6 mrad (Vulović 2013, JSB, 10.1016/j.jsb.2013.05.008).
  - TEM-simulator: no default; the user must set it (Rullgård 2011).
  - Parakeet: no aperture at all (Parkhurst 2021, Open Biol, 10.1098/rsob.210160).
  - abTEM: no aperture by default; only the anti-aliasing limit applies.

## Mean free paths in vitreous ice at 300 kV
- **L_in = 395 nm (Rice et al. 2018, J Struct Biol 204:38, 10.1016/j.jsb.2018.06.007) is for a 15 eV slit.** With a 20 eV slit it is 435 ± 30 nm. Yonekura 2006 gives about 400 nm (10.1016/j.jsb.2006.07.016).
- **L = 322 nm (Rice 2018) is the total zero-loss attenuation length,** measured with a 20 eV slit and a 100 µm aperture (about 14 mrad). Pairing it with the same-slit L_in = 435 nm implies L_out ≈ 1.24 µm. (The subagent first paired it with the 15 eV L_in and got 1.7 µm; golden-tests caught this.) Our calculated L_out(14 mrad) is 1.64 µm (ice at 0.94 g/cm³ with the scene's water S(q); talk/physics_ladder/aperture_loss_vs_angle.py, 14 December), giving L = 344 nm, 7% above Rice's 322 nm. An older 1.70 µm (346 nm, 8%) is stale.
- **314 nm is NOT a Dickerson 2022 measurement.** Dickerson cites Yesibolati 2020 (liquid-water EELS). Peet 2019 uses 314 nm as a total effective mean free path from hole drilling (10.1016/j.ultramic.2019.02.007). Do not quote "314 nm (Dickerson 2022)".
- Other values:
  - 317 nm from the Malis formula at β = 10 mrad (Martynowycz 2021, PNAS, 10.1073/pnas.2108884118);
  - 315 nm hard-coded in Parakeet;
  - at 120 kV: Grimm 1996, 203 nm.
- Elastic mean free path (calc): about 650 nm in total. 56% of it scatters beyond 10 mrad, so L_out(10 mrad) ≈ 1.14 µm, which matches our golden-test 1.21 µm. L_out(14.3 mrad) ≈ 1.7 µm, which with the same-slit L_in gives L about 8% above Rice's measured 322 nm.
- Total zero-loss attenuation at 10 mrad (calc): about 315 nm with a 20 eV slit and 294 nm with a 15 eV slit.

## What counts as inelastic
- Phonon losses (meV to 0.1 eV) pass any slit. A 15 to 20 eV slit removes about 97% of the plasmon losses (Himes & Grigorieff 2021, IUCrJ, 10.1107/S2052252521008538).
- TDS (calc):
  - 89 to 92% of it falls outside 10 mrad;
  - it is 24 to 34% of all quasi-elastic scattering;
  - it accounts for about half the out-of-aperture loss, roughly 4% per 100 nm of ice.
- Thermal displacement of ice at 50 K (path-integral simulation; zero-point motion dominates, so 80 to 100 K is only slightly higher; Herrero & Ramírez 2011, PRB 84:224112):
  - O: ⟨Δr²⟩ = 0.041 Å², so U = 0.014 Å² per axis, u_rms ≈ 0.12 Å per axis, B ≈ 1.1 Å²;
  - H: 0.079 Å², so U = 0.026 Å², u_rms ≈ 0.16 Å per axis, B ≈ 2.1 Å².
  - Colin's guess of 0.05 Å is low.
- Proteins are harmonic below about 180 K (Doster 1989). The vibrational part of their displacement is probably close to that of ice O; crystallographic B factors are mostly static disorder.
- Simulators:
  - Parakeet (MULTEM) uses still atoms;
  - TEM-simulator and InSilicoTEM blur atoms with PDB B factors;
  - cisTEM uses a Debye-Waller B plus "frozen plasmons";
  - abTEM supports frozen phonons.
- Does it matter at 3 to 20 Å? Little. The Debye-Waller factor at B = 1.2 Å² is 0.967 at 3 Å and 0.994 at 7 Å. Static atoms give the right total out-of-aperture loss. The risk is a Debye-Waller-smeared potential with no absorptive term, which loses the TDS share. PDB B factors blur far more.

## Anti-aliasing
- θ_max = f λ / (2Δx) is confirmed.
  - abTEM: f = 2/3 with a cosine taper (10.12688/openreseurope.13015.2).
  - Kirkland's book: 2/3.
  - Prismatic/PRISM: f = 1/2 with a square mask, which lets the S-matrix be stored 4× smaller (Ophus 2017, 10.1186/s40679-017-0046-1).
  - Parakeet/MULTEM: no band limit (f = 1).
- 2/3 is Orszag's 1971 dealiasing rule: wrapped products land at |k| ≥ (1 − f)/Δx.
- No study of relaxing f toward 1 was found. For a weak object, aliasing is a second-order effect.
- At Δx = 1 Å, θ_max is 4.9, 6.6 and 9.8 mrad for f = 1/2, 2/3 and 1. So at f = 2/3 the band limit, not the 10 mrad aperture, sets the cutoff. Reaching 10 mrad needs Δx ≤ 0.66 Å at f = 2/3.

## Objective aperture in practice (checked 14 December, for v06)
- Cryo-ET on a Krios with energy filter, 2021 to 2026 papers that state the aperture: about 23 at 100 µm and 19 at 70 µm; none reported tilt series with no aperture except with a Volta phase plate in the aperture position. Most papers do not state it.
  - 70 µm: Mahamid lab and UCSD/Villa, e.g. Klumpe 2021, 10.7554/eLife.70506; Fung 2023, 10.1038/s41592-023-02053-0; Khusainov 2024, 10.1038/s41467-024-49084-5
  - 100 µm: Hou 2023, 10.1038/s41467-023-42072-1; Eibauer 2024, 10.1038/s41594-024-01261-2
  - SOPs: eBIC Tomo5 guide ("Insert the 100 µm objective aperture"); NCCAT 2025 short course (100 µm); UCSD PACEtomo (70 or 100 µm), 10.17504/protocols.io.6qpvr3442vmk/v1
- Single particle: mostly 100 µm; no aperture for atomic resolution (Nakane 2020, 10.1038/s41586-020-2829-0).
- Rice 2018 (10.1016/j.jsb.2018.06.007): all Krios images at 100 µm. Log-ratio L_in did not change measurably without the aperture. Aperture-limited λ: 322 nm (100 µm, 20 eV), 3,329 nm (100 µm, no filter), 78,788 nm (no aperture, no filter). On an F20, 100 to 70 µm lowers λ from 392 to 302 nm.
- Our simulation (forward, aperture_effect): L = 280, 300, 370 nm at 10 mrad, 14.3 mrad, none (cell, 15 eV). No aperture adds a flat background: contrast and SNR per tilt 0.84 at 200 nm; image change under 10% of the shot noise of one tilt.

## Charge and bonding beyond the independent atom model (checked 14 December, for v07)

- Bonding: IAM overestimates water's mean inner potential by 8% (4.87 vs 4.48 V; Yesibolati 2020, doi 10.1103/PhysRevLett.124.065502). Bonding lowers the potential at neutral atom positions by 5 to 15% in 1 to 4 Å maps (2025, doi 10.1107/S2052252525008383, "K25"). IAM amplitudes are too large from 8.5 to 1.5 Å (Gruza 2020, doi 10.1107/S2053273319015304).
- Charged groups (K25): carboxylate O more than 30% below IAM at 3 Å and 60 to 80% below at 4 Å; ammonium N 15 to 30% above IAM.
- Maps:
  - Yonekura 2015 (doi 10.1073/pnas.1500724112): Asp density vanishes when 8 Å data are included and returns with 5 to 3.4 Å data; neutral Ca2+ leaves +4.3σ peaks; total dose under 2 e/Å², so not damage.
  - Bartesaghi 2014 (doi 10.1073/pnas.1402809111): Glu and Asp about 30% weaker than Gln and Asn at 3.2 Å; they also lose density with dose.
  - Maki-Yonekura 2023 (doi 10.1038/s42004-023-00900-x): −4σ at Asp and Glu at 1.19 Å, not dose dependent in the first 2 to 3 e/Å².
  - Wang 2017 (doi 10.1002/pro.3060): Mg2+ and neutral Mg differ until about 3 Å.
- Charge term (Mott-Bethe, per unit charge, unscreened): +38.3 Å at d = 20 Å, +4.69 Å at 7 Å, +0.86 Å at 3 Å, against neutral C/N/O f_e of about 2.5/2.3/2.0, 2.3/2.1/1.9 and 1.7/1.65/1.6 Å.
- Ionic scattering factors: Peng 1998 (doi 10.1107/S0108767398001901), metal and O ions; Yonekura 2018 (doi 10.1107/S2052252518005237) adds C±, N±, O±, P±, S±, H+.
- Screening: Debye length about 8 Å at 150 mM. Ion screening barely changes the term at 7 to 20 Å (factor 0.86 to 1.00). Dielectric screening by frozen water polarization matters more; that it is frozen in vitreous ice is an assumption, not from a source.
- Simulators: InSilicoTEM uses IAM plus a Poisson-Boltzmann correction, which changes the total potential by under 10% (Vulović 2013, doi 10.1016/j.jsb.2013.05.008). abTEM can use DFT potentials (GPAW) for small cells. Parakeet uses neutral Lobato potentials.
- DFT cost: BigDFT, 12,000-atom protein, 1.2 h on 16 nodes, about 2,500 core-hours per snapshot (Gavini 2023, doi 10.1088/1361-651X/acdf06). Linear scaling suggests about 20,000 core-hours for 100,000 atoms, before any ice (unverified extrapolation).
- No paper measures the charge effect on a 3 to 20 Å cryo-ET image.
