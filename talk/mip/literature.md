# Mean inner potential of water, ice and biomolecules: literature

Review for the slide "Sample: Mean Inner Potential of Ice" (Biohub digital twin talk, 15 December 2026). Compiled 13 December 2026; updated 14 December 2026 after Colin's review of v04 (liquid against ice, the source of 0.92, a fresh post-1998 search).

Status: [R] number read in the source itself (abstract or full text); Yesibolati et al. 2020 (full text, Table I) and Shang and Sigworth 2012 (full text) were read by me, the rest marked [R] by a literature-search subagent. [S] seen only as quoted in another paper (named). [snip] seen only in a search-engine snippet. [C] our calculation with the Kirkland scattering factors of `icefwd`.
Scaling: the mean inner potential (MIP) is proportional to mass density at fixed composition (Yesibolati et al. 2020), so V(0.94) = V(ρ) × 0.94/ρ. The "at 0.94" column is our scaling.
Isolated atoms: V0 = 2π a0 e Σ f_i(0) / Ω, with f(0) = 0.5297 (H), 2.5114 (C), 2.2188 (N), 1.9897 (O), 5.1721 (S) Å (Kirkland, `icefwd.physics`).

## Water and ice

| V0 as reported (V) | Density (g/cm³) | At 0.94 (V) | Method | Phase | Source |
|---|---|---|---|---|---|
| 4.587 | 0.94 | 4.59 | isolated atoms, Kirkland | vitreous ice | [C] |
| 4.865 | 0.997 | 4.59 | isolated atoms, Kirkland | liquid water, 25 °C | [C] |
| < 4.87 | 0.997 | 4.59 | isolated atoms, Dirac-Fock f(0); an upper bound | liquid water, 25 °C | Yesibolati et al. 2020 [R] |
| 4.53 | 0.93 (LDA) | 4.58 | isolated atoms | low-density amorphous ice | Vulovic et al. 2013 [S: Okamoto 2022]; Okamoto 2022 gives 4.5276 V with NIST f(0) [R] |
| **4.48 ± 0.19** | 0.997 | **4.22 ± 0.18** | off-axis holography, nanochannel liquid cell, phase against SEM-measured thickness, three channels | liquid water, 25 °C | Yesibolati et al. 2020 [R] |
| 4.3 ± 0.8 | 0.997 | 4.1 ± 0.8 | same data, thickness from phase against log amplitude with a holographic mean free path of 164 ± 40 nm | liquid water | Yesibolati et al. 2020 [R] |
| 4.3 ± 0.6 | liquid | 4.0 ± 0.6 | holography, liquid cell, "preliminary" | liquid water | Yesibolati et al. 2018 [snip] |
| 3.2 ± 0.36 | liquid | 3.0 ± 0.34 | holography, nanochannel chips, early value | 1 mM NaCl | Yesibolati et al. 2016 [snip] |
| 3.5 ± 0.5 | liquid, taken as 1.0 | 3.3 ± 0.5 | holography, thickness estimated from a droplet shape | liquid water | Prozorov et al. 2017 [S: Yesibolati et al. 2020, Table I] |
| 3.5 ± 1.2 | 0.94 | 3.5 ± 1.2 | off-axis holography at cryo temperature, latex (polystyrene) spheres in the ice; the same study gave polystyrene 8.5 ± 0.7 V | vitreous ice | Harscher and Lichte 1998 [S: Yesibolati et al. 2020; Dunin-Borkowski et al. 2019] |
| 4.32 ± 0.20 | 1.0 | 4.06 ± 0.19 | DFT-MD, flexible water; 3.84 V bulk quadrupole + 0.48 V surface dipole, nuclear core term included (adds about 0.4 V) | liquid water | Remsing et al. 2014 [S: Yesibolati et al. 2020] |
| 4.35 | not stated | | DFT-MD, BLYP-D3, 352 molecules, slab | liquid water | Becker, Loche and Netz 2022 [R] |
| 4.05 | not stated | | DFT, bulk | liquid water | Leung, Rempe and von Lilienfeld 2009 [S: Leung 2010] |
| 3.63 ± 0.04 | 0.92 | 3.70 | DFT (PBE) slab, with core term; 2.8 V without it | liquid water | Leung 2010 [S: Yesibolati et al. 2020; R per agent, arXiv:1009.4162] |
| 3.1 ± 0.2 | about 0.80 (3.87 V at 1.0 in Yesibolati Table I) | 3.64 | DFT-MD slab | liquid water | Kathmann et al. 2009 erratum and 2011 [S: Yesibolati et al. 2020, Leung 2010] |
| 3.8 ± 0.2 | 1.0 | 3.57 | DFT, rigid water | liquid water | Sellner and Kathmann 2014 [S: Yesibolati et al. 2020] |
| about 3.70 | (about 3.4 at 1.0 in Yesibolati Table I) | 3.20 | DFT | liquid water | Pham et al. 2014 [S: Yesibolati et al. 2020] |
| about 3.41 | not stated | | DFT-MD (revPBE-D3, BLYP-D2), Bethe potential of the cell | liquid water | Duignan et al. 2017 [R] |
| 3.2 | cluster | | DFT (BLYP), cluster of 105 molecules | water cluster | Beck 2013 [R] |
| 3.6 | | 3.6 | value said to be used in cryoEM simulation | vitreous ice | attributed to Shang and Sigworth 2012 by Okamoto 2022 [S]; **not found in the Shang and Sigworth full text**, which uses isolated Kirkland atoms (H 25, O 97 V·Å³) [R] |

Notes on the theory values:
- DFT gives the MIP as bulk quadrupole (Bethe) term plus surface dipole term. Values without the nuclear core term or at low simulated density come out low; Yesibolati et al. trace the agreement of Remsing et al. with experiment to the correct density, the core term (about +0.4 V) and the surface dipole (+0.48 V).
- Leung (2010): 3.63 V with the core term, 2.8 V without it; the result scales with density (about 9.6% for an 8% density change).
- Becker et al. (2022): averaging over the whole volume includes the positive cores, which gives the large positive value; averaging only between molecules gives values near classical force fields (−0.6 V). Duignan et al. (2017): the choice of molecular centre shifts the Bethe potential by 0.14 V.
- Kathmann et al. (2011) argue that electrochemistry and holography measure different quantities. Holography measures the total, cores included, which is what a multislice simulation needs.
- Yesibolati et al. (2020, Supplemental S9) report that 4.48 V agrees with the diamagnetic susceptibility of water.

## Amorphous carbon, organic solids and biomolecules

No mean inner potential has been measured for any protein, virus, lipid membrane or nucleic acid, and we found no DFT calculation of a protein MIP against isolated atoms. The closest evidence:

| Material | V0 (V) | Isolated atoms (V) [C] | Ratio | Method | Source |
|---|---|---|---|---|---|
| Liquid water, 0.997 g/cm³ | 4.48 ± 0.19 | 4.865 | 0.921 ± 0.039 | holography | Yesibolati et al. 2020 [R] |
| Polystyrene, 5.3 K | 6.48 ± 0.24 | 7.07 at 1.05 g/cm³, 7.27 at 1.08 | 0.89 to 0.92 | off-axis holography, 230 to 600 nm spheres, charging separated; 300 kV from their ESRF 2025 abstract; no density given, and colder is denser, so 0.92 is the upper end | Lu, Lu, Zheng, Biscette, Sutter, Chang, Pozzi and Dunin-Borkowski 2026 [R abstract] |
| Polystyrene, room temperature | 5.55 ± 0.07 | 7.07 at 1.05 g/cm³ | 0.78 | same; the MIP rises 16.8 ± 4.2% on cooling to 5.3 K | Lu et al. 2026 [R abstract] |
| Polystyrene latex | 8.5 (σ 0.7 over 10 spheres) | 7.07 | 1.20 | holography | Wang et al. 1998 [S] |
| Amorphous carbon, 1.75 g/cm³ | 9.09 | 10.55 | 0.86 | holography, 1 to 16 nm films, plus a thickness-independent phase of 0.497 rad | Wanner et al. 2006 [R abstract] |
| Amorphous carbon, about 2.0 g/cm³ | 10.7 | 12.06 | 0.89 | holography (density uncertain) | Harscher and Lichte 1998 [S: Werner et al. 2005] |
| Anthracene crystal | 5.9 ± 0.3 | 8.18 at 1.25 g/cm³ (8.38 at 1.28) | 0.70 to 0.72 | RHEED Kikuchi patterns of single crystals (surface sensitive); the authors also estimate organic MIPs from diamagnetic susceptibility | Lunt et al. 2009 [R abstract, checked again 14 Dec] |
| Naphthalene crystal | 5.4 ± 0.3 | 7.56 at 1.145 g/cm³ (7.82 at 1.185) | 0.69 to 0.71 | same | Lunt et al. 2009 [R abstract] |
| Carbamazepine crystal | electron structure-factor amplitudes, d = 8.5 to 1.5 Å | | 0.92 | periodic DFT (CRYSTAL14, B3LYP-D*/DZP, 100 K displacements): Σ|F_DFT| / Σ|F_IAM| over 8.5 to 1.5 Å, so not a q = 0 ratio; the ratio of |F|² is 0.81; isolated atoms "mostly too large" at low resolution and slightly too small from 1.5 to 0.9 Å. Their F(000) is the isolated-atom value | Gruza et al. 2020 [R, checked again 14 Dec] |
| Lysozyme | | | lower | TAAM against IAM: "eTAAM squared structure factors are lower" at low resolution; no number given | Kulik, Chodkiewicz and Dominiak 2022 [R] |
| Protein in cryoEM review | "about 7.5 V" | 7.87 for lysozyme at 1.35 g/cm³ | about 0.95 | stated without a source; lipid 6.5 V, water 5 V | Singer and Sigworth 2020 [R] |
| Si, Ge, III-V semiconductors | | | about 0.90 | DFT MIP "approximately 10% smaller" than isolated (Hartree-Fock) atoms; DFT within 0.8 V of experiment | Kruse, Schowalter, Lamoen, Rosenauer and Gerthsen 2006 [R abstract] |
| Oxides | electron structure factors at 0 to 0.5 Å⁻¹ | | change 5 to 7% | crystal density against superposed atoms | Deng and Marks 2006 [S] |
| Biomolecules in cryoEM simulation | | | charge redistribution under 10% of the potential | Poisson-Boltzmann term added to isolated atoms | Vulović et al. 2013 [R abstract] |
| Amorphous carbon phase plate in cryoEM simulation | | | 1.038 (scaled up) | isolated-atom a-C at 1.75 g/cm³ came out 3.8% below Wanner et al. once their thickness-independent phase (0.497 rad) is folded in; the authors say bonding makes isolated atoms 5 to 10% too low, citing Peng, Dudarev and Whelan; the opposite sign to every holography and DFT ratio here | Himes and Grigorieff 2021 [R] |
| Water in parakeet (cryoEM simulation) | 145.59 V·Å³ per molecule | ours 145.98 V·Å³ | 1.00 | isolated atoms, no bonding term | Parkhurst et al. 2024 [R] |
| Protein, 1.35 g/cm³, average residue C4.94 H7.76 N1.36 O1.48 S0.04 | not measured | 7.94 | | | [C] |

Isolated-atom values for polystyrene (C8H8, 1.05 g/cm³) and amorphous carbon are ours, at the densities named. Hydrogen carries 35% of the isolated-atom f(0) of water and 18% of protein; isolated hydrogen has a diffuse 1s electron that contracts into a bond, so a hydrogen-share scaling of the water drop gives about 4% for protein, a lower bound since it ignores heavy-atom bonding.

## Conclusions

- Liquid water is the only well-measured case: 4.48 ± 0.19 V, 8% (2σ) below isolated atoms. DFT with the nuclear core and surface dipole terms agrees (Remsing et al. 2014; Becker et al. 2022). DFT values of 3.1 to 3.9 V lack the core term or used low density.
- Vitreous ice has one measurement, 3.5 ± 1.2 V (Harscher and Lichte 1998), and a fresh search found none since. The same study gave polystyrene 8.5 ± 0.7 V against 6.48 V at 5 K today (Lu et al. 2026), so its scale is uncertain. It agrees with 4.22 V (0.6σ) and with isolated atoms (0.9σ), so it cannot choose between them. Density explains 0.26 V of its 0.98 V gap to liquid water.
- Bonded solids measured by holography or calculated by DFT sit below isolated atoms: liquid water 0.92, polystyrene at 5 K 0.89 to 0.92, carbamazepine DFT 0.92 (amplitudes over 8.5 to 1.5 Å, not q = 0), Si and III-V DFT about 0.90, amorphous carbon 0.86. Lower values exist: polystyrene at room temperature 0.79 (the same study, 17% below its 5 K value) and anthracene and naphthalene 0.70 to 0.72 by RHEED. The 1998 polystyrene value (1.20) and Himes and Grigorieff's 1.038 are the only ratios above 1, and both have known problems (sphere-to-sphere spread of 0.7 V; a thickness-independent phase folded in). So 0.92 sits at the top of the organic range, not in its middle.
- Protein to ice contrast is the difference of two large numbers (7.94 − 4.59 = 3.35 V with isolated atoms), so errors in either are amplified: correcting ice alone raises it 11%; scaling both by 0.92 lowers it 8%; the ice values in the older DFT literature raise it 26 to 41%.

## Liquid water against vitreous ice (review of v04, 14 December 2026)

Colin asked whether ice, being less dense, sits closer to 3.5 V.
- Density: vitreous ice (low-density amorphous ice) is 0.94 ± 0.02 g/cm³ at 77 K (Mishima, Calvert and Whalley 1985 [snip]), against 0.997 g/cm³ for liquid at 25 °C. At fixed composition the MIP scales with density, so 4.48 V becomes 4.22 V: density takes off 0.26 V. Reaching 3.5 V by density alone needs 0.78 g/cm³, below any form of ice. The ±0.02 g/cm³ adds ±0.09 V.
- The 1998 value: 3.5 ± 1.2 V (Harscher and Lichte) is 0.6σ below 4.22 V and 0.9σ below isolated atoms (4.59 V), so it agrees with both and cannot choose between them. Density explains 26% of the 0.98 V gap between it and the liquid value; the rest is within its error.
- The 1998 calibration: the same study gave polystyrene 8.5 ± 0.7 V for the latex spheres in the ice ("8.5 ± 0.7 and 3.5 ± 1.2 V for the two materials", Dunin-Borkowski et al. 2019, quoting Harscher and Lichte [S]). Polystyrene is now 6.48 ± 0.24 V at 5.3 K and 5.55 ± 0.07 V at room temperature (Lu et al. 2026), and 7.07 V as isolated atoms. Whether the ice value was referenced to the spheres or measured beside them is not known (the proceedings were not read; its title names the inelastic mean free path, which may have given the thickness). Either way the 1998 scale is uncertain by tens of percent, more than the density step.
- Other things that lower a measured ice value: the thickness estimate, charging under the beam, and ice that is not fully vitreous. Calculations that leave out the nuclear core term or use a low density give 3.2 to 3.7 V at 0.94 g/cm³ (table above); those are calculation choices, not a property of ice. 3.5 V citing Harscher and Lichte is still used in some simulations (Ultramicroscopy 2020, doi:10.1016/j.ultramic.2020.113086; Hettler and Arenal 2021, doi:10.1016/j.ultramic.2021.113319 [R]); Tavabi et al. (Sci. Rep. 8, 5592, 2018) used 4.4 V [R]. This is probably where the 3.5 V in circulation comes from.
- Structure at equal density (hydrogen bonding in ice against liquid): no ab initio MIP of ice Ih, amorphous ice, or ice against liquid at equal density was found. Isolated-atom ice values in the literature: 4.5276 V at 0.93 g/cm³ (Okamoto 2022 [R]), 4.5301 V (Vulović et al. 2013 [S]).

## Post-1998 check for any ice measurement (14 December 2026)

A second literature-search subagent (Opus 5.5) looked for any MIP of vitreous, amorphous or crystalline ice after 1998, by any method. **None found; Harscher and Lichte 1998 is still the only ice measurement.** Searched: web search on "mean inner potential" with vitreous ice, amorphous ice, ice Ih, vitrified and Bethe potential; Lichte group biological holography; Kovács, Prozorov and Dunin-Borkowski cryo holography; Mølhave, Kasama and Yesibolati follow-ups; Hitachi, McCartney and Midgley; Volta, Zernike and laser phase plates; transport of intensity and Fresnel methods; cryo ptychography (Zhou 2020, Pei 2023, Küçükoğlu 2024: full text searched, no ice phase per thickness); ice-thickness methods; ultrafast electron diffraction of ice (Yang and Zewail, PNAS 106, 4122, 2009: no inner potential); LEED; DFT of ice. PubMed ("inner potential" with ice, vitreous or water: 8 hits; "electron holography" with cryo or ice: 13), arXiv ("mean inner potential": 11), OpenAlex (113 + 84 + 305 hits, screened in part).

Post-1998 cryo holography that might contain an ice value but was not read in full:
- Karim, E. et al. J. Struct. Biol. 217, 108169 (2025). doi:10.1016/j.jsb.2025.108169. 300 kV cryo holography of T4 and T5 phages in ice; the abstract gives no ice MIP [R]; the full text is behind a captcha; the 2023 Toulouse thesis behind it (PDF only, not opened) blames the lower cryo phase mainly on the ice [snip].
- Sendgikoski, K. PhD thesis, University of Maryland (2022). doi:10.13016/jkhz-yflm. Cryo holography of gold in vitreous water (Au 22.3 and 22.9 ± 2.5 V); PDF only, not opened; may hold an assumed ice MIP.
- Chu, H. et al. Nanomaterials 15, 726 (2025). doi:10.3390/nano15100726. Holography of ice in an environmental TEM; mentions the MIP, gives no value [R].
- Seifer, S., Houben, L. and Elbaum, M. Ultramicroscopy 259, 113936 (2024). Scattering cross sections of amorphous ice at 200 keV; no phase or MIP [R].
- Shtyrov et al., PNAS 123, e2528758123 (2026), note that diamagnetic susceptibility is proportional to the MIP [R]; Lunt et al. 2009 and Yesibolati et al. 2020 (S9) use the same link. Not pursued.

## Recommendation for the forward model

1. **Vitreous ice at 0.94 g/cm³: 4.22 ± 0.18 V**, isolated atoms (4.587 V) × 0.921. The factor is the measured liquid value over isolated atoms at the same density, 4.48 / 4.865. The ±0.18 V is the measurement (±0.19 V at 0.997 g/cm³) scaled to 0.94 g/cm³, as on the slide (v03, after the v06 accuracy review); with the ±0.02 g/cm³ density of vitreous ice it is ±0.20 V. The liquid-to-ice transfer at equal density has no calculation behind it.
2. **Proteins, RNA and lipids: the same factor, 0.92 ± 0.04, as an assumption.** No protein MIP has been measured, and no DFT gives a protein q = 0 ratio. 0.92 is the water ratio; cold polystyrene (Lu et al. 2026) and the carbamazepine DFT (Gruza et al. 2020) agree with it, amorphous carbon (0.86) and Si/III-V DFT (0.90) are a little lower, and room-temperature polystyrene (0.79) and aromatic crystals by RHEED (0.70) are much lower. Relative to the 3.09 V protein minus ice potential at 0.92: ±0.04 is ±10% (±9% of the isolated-atom contrast, 3.36 V); 0.86 gives −15%; 0.80 gives −31%; 0.70 gives −57%. We keep 0.92 in the forward model (one factor, the only bulk measurement of an H, C, N, O material at known density and temperature) and state the lower values as the reason to measure.
3. **Low q only.** Bonding moves valence electrons over about 1 Å; cores and high q stay isolated-atom. Use f(q) × [1 − 0.079 g(q)] with g(q) = exp(−(q / 0.42 Å⁻¹)²), q = 1/d. The width comes from a bonded-hydrogen model (Slater 1s exponent 1.0 to 1.24): the change falls to half at q = 0.34 Å⁻¹ (d = 3 Å) and to 3% at q = 1 Å⁻¹. At the deck's bands g = 0.98 (20 Å), 0.89 (7 Å), 0.53 (3 Å). The q = 0 value is measured; the shape is a model.

   As implemented in the forward model (forward-ladder session, commits c0718ff and 803f8e0): the factor is per species, set in `icefwd.potential.BONDING` (species code to δ, q_b), and chosen with `$ICEFWD_BONDING` = none, water or all. "water" covers water O and H (species codes 110 and 111), united-atom water and the continuum water of rows (a) and (b). "all" adds H, C, N, O, P and S, bonded hydrogens and the coarse-grained beads; ions and metals (Na, Mg, Cl, K, Ca, Mn, Fe, Zn) stay isolated-atom. Only the elastic potential changes, not the absorptive or inelastic terms. Water then gives 4.481 V at 0.997 g/cm³ and 4.225 V at 0.94 g/cm³, and the factor is 0.922 at 20 Å, 0.930 at 7 Å, 0.958 at 3 Å and 1.000 at 1 Å; a golden test checks the MIP on the simulation grid. The benchmark reruns use "all" (approved by the orchestrator, 14 December 2026).

   Effect on the benchmark (forward-ladder, `~/data/icecore/forward/runs/mip_effect/mip_effect.json`: cell1000 row (c), absorptive multislice (rung 5), seed 1, 25, 50 and 100 nm). Signal power relative to isolated atoms in the 20 / 7 / 3 Å bands: water only 1.05 / 0.97 / 0.94; all atoms 0.85 / 0.87 / 0.92, the same at every thickness within 1%. "All" scales everything, so it matches 0.921² = 0.85 whatever the composition. Water only raises the 20 Å power by 5%, not the 23% of a protein in ice (+11% amplitude), because the cell image also holds water texture, RNA, lipids and other content. Transmission changes by under 0.1%. The image change is 0.5% of one tilt's shot noise at 20 Å (100 nm). It is systematic, so under the proposed 10%/N line it matters past about 20 averaged particles. Ladder errors (rungs 1 to 3 against rung 5) move by at most 0.07 of shot noise at 100 nm and fall 10 to 25% with "all", since the weaker potential is more linear. At the 10% pass line this matters near the limit: at 100 nm in the 20 Å band, rung 3 goes from 0.127 to 0.097 of one tilt's shot noise (fail to pass) and rung 1 from 0.130 to 0.100 (on the line), so their 20 Å thickness limits should move from about 85 to about 100 nm.

   Final reruns with "all" (forward-ladder, commit 2844b1d; `~/data/icecore/forward/runs/cell1000mip_rowc/grid.json`, figures in `forward/figs/grid_mip/`), thickness limit at the 10% pass line, isolated atoms in brackets. Row (c), weak phase / strong phase / single scattering: 20 Å 100 / 155 / 102 nm (85 / 141 / 87); 7 Å 91 / 101 / 134 nm (82 / 95 / 113); 3 Å 35 / 36 / 149 nm (34 / 35 / 131). Row (b) 58 to 83 nm at 20 Å (48 to 70); row (a) 40 to 51 nm (32 to 42). The weaker potential is more linear, so every limit moves out, by 15 to 25% at 20 Å and little at 3 Å. Row (c) values checked in grid.json.
4. **Measure it.** A vitreous ice MIP to 2% needs: off-axis holography at cryo temperature and 300 kV; a vacuum reference wave next to the ice; ice of known thickness at several thicknesses (phase slope against thickness cancels offsets), with thickness known to ±2 nm at 100 nm, for example in fabricated wells or channels, or from tomography of the same area; low dose and a conductive path to keep charging out; a diffraction check of vitrification. At 300 kV, 100 nm of ice shifts the phase by 2.76 rad at 4.22 V and 2.99 rad at 4.59 V (interaction constant 0.653 mrad/(V Å)), so phase precision is not the limit; thickness is. Protein microcrystals of known thickness in the same ice would give the protein minus ice difference directly, which is what sets image contrast.

## References
Journal, volume and page as read in the reference list of Yesibolati et al. (2020) or in the source; titles and DOIs only where read.

- Beck, T. L. arXiv:1209.4516 (2012)
- Becker, M. R., Loche, P. and Netz, R. R. J. Chem. Phys. 157, 240902 (2022). doi:10.1063/5.0127869
- Deng, B. and Marks, L. D. Acta Cryst. A62, 208 (2006)
- Dunin-Borkowski, R. E., Kovács, A., Kasama, T., McCartney, M. R. and Smith, D. J. Electron holography. In Springer Handbook of Microscopy, pp. 767–818 (Springer, 2019). doi:10.1007/978-3-030-00069-1_16
- Duignan, T. T., Baer, M. D., Schenter, G. K. and Mundy, C. J. J. Chem. Phys. (2017). doi:10.1063/1.4994912; arXiv:1702.05203
- Gruza, B., Chodkiewicz, M. L., Krzeszczakowska, J. and Dominiak, P. M. Acta Cryst. A76, 92 (2020). doi:10.1107/S2053273319015304
- Harscher, A. and Lichte, H. Inelastic mean free path and mean inner potential of carbon foil and vitrified ice measured with electron holography. Electron Microscopy 1998, Proc. ICEM-14, Vol. 1 (IOP, Bristol, 1998), p. 553
- Hettler, S. and Arenal, R. Ultramicroscopy (2021). doi:10.1016/j.ultramic.2021.113319
- Himes, B. and Grigorieff, N. Cryo-TEM simulations of amorphous radiation-sensitive samples using multislice wave propagation. IUCrJ 8, 943 (2021). doi:10.1107/S2052252521008538
- Kathmann, S. M., Kuo, I.-F. W. and Mundy, C. J. J. Am. Chem. Soc. 130, 16556 (2008); erratum J. Am. Chem. Soc. 131, 17522 (2009), doi:10.1021/ja908142d
- Kathmann, S. M., Kuo, I.-F. W., Mundy, C. J. and Schenter, G. K. J. Phys. Chem. B 115, 4369 (2011)
- Kruse, P., Schowalter, M., Lamoen, D., Rosenauer, A. and Gerthsen, D. Ultramicroscopy 106, 105 (2006). doi:10.1016/j.ultramic.2005.06.057
- Kulik, M., Chodkiewicz, M. L. and Dominiak, P. M. Acta Cryst. D78, 1010 (2022). doi:10.1107/S2059798322005836
- Kulik, M. and Dominiak, P. M. IUCrJ 12, 616 (2025). doi:10.1107/S2052252525008383
- Leung, K. J. Phys. Chem. Lett. 1, 496 (2010). doi:10.1021/jz900268s
- Lunt, R. R., Kéna-Cohen, S., Benziger, J. B. and Forrest, S. R. Measurement of the mean inner potentials of anthracene and naphthalene. Phys. Rev. Lett. 102, 065504 (2009). doi:10.1103/PhysRevLett.102.065504
- Leung, K., Rempe, S. B. and von Lilienfeld, O. A. J. Chem. Phys. 130, 204507 (2009)
- Lu, Y., Lu, P.-H., Zheng, F., Biscette, D., Sutter, D., Chang, J., Pozzi, G. and Dunin-Borkowski, R. E. Temperature-dependent mean inner potential of polystyrene spheres. Ultramicroscopy 285, 114409 (2026). doi:10.1016/j.ultramic.2026.114409
- Mishima, O., Calvert, L. D. and Whalley, E. Nature 314, 76 (1985). doi:10.1038/314076a0 (LDA 0.94 g/cm³; seen in search snippets)
- Okamoto, H. Resilient quantum electron microscopy. Phys. Rev. A 106, 022605 (2022); arXiv:2001.05603
- Parkhurst, J. M. et al. Computational models of amorphous ice for accurate simulation of cryo-EM images of biological samples. Ultramicroscopy 256, 113882 (2024). doi:10.1016/j.ultramic.2023.113882
- Pham, T. A., Zhang, C., Schwegler, E. and Galli, G. Phys. Rev. B 89, 060202(R) (2014)
- Prozorov, T., Almeida, T. P., Kovács, A. and Dunin-Borkowski, R. E. J. R. Soc. Interface 14, 20170464 (2017)
- Remsing, R. C., Baer, M. D., Schenter, G. K., Mundy, C. J. and Weeks, J. D. J. Phys. Chem. Lett. 5, 2767 (2014). doi:10.1021/jz501067w
- Sellner, B. and Kathmann, S. M. J. Chem. Phys. 141, 18C534 (2014)
- Singer, A. and Sigworth, F. J. Annu. Rev. Biomed. Data Sci. (2020); arXiv:2003.13828
- Shang, Z. and Sigworth, F. J. Hydration-layer models for cryo-EM image simulation. J. Struct. Biol. 180, 10 (2012). doi:10.1016/j.jsb.2012.04.021
- Vulovic, M. et al. Image formation modeling in cryo-electron microscopy. J. Struct. Biol. 183, 19 (2013). doi:10.1016/j.jsb.2013.05.008
- Wang, Y. C., Chou, T. M., Libera, M., Voelkl, E. and Frost, B. G. Measurement of polystyrene mean inner potential by transmission electron holography of latex spheres. Microsc. Microanal. 4, 146 (1998). doi:10.1017/S143192769898014X
- Wanner, M., Bach, D., Gerthsen, D., Werner, R. and Tesche, B. Ultramicroscopy 106, 341 (2006). doi:10.1016/j.ultramic.2005.10.004
- Werner, W. S. M. et al. Phys. Rev. B 72, 045426 (2005)
- Yesibolati, M. N. et al. Microsc. Microanal. (2016), doi:10.1017/S1431927616012460; Microsc. Microanal. 24 (S1) (2018), doi:10.1017/S1431927618001770 (conference abstracts)
- Yesibolati, M. N., Laganà, S., Sun, H., Beleggia, M., Kathmann, S. M., Kasama, T. and Mølhave, K. Mean inner potential of liquid water. Phys. Rev. Lett. 124, 065502 (2020). doi:10.1103/PhysRevLett.124.065502
