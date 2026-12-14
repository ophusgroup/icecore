# Mean inner potential of water and ice: isolated atoms against measurements

Literature check for the slide "Sample: Atomic Potentials and Pixel Size" (2026-12-13).
Status key: [R] read in the paper or abstract, [S] secondhand (quoted in another paper), [C] our calculation.

| V0 (V) | Method | Material | Source |
|---|---|---|---|
| 4.59 | Isolated atoms, Kirkland f(0) | Ice, 0.94 g/cm3 | [C] icefwd.physics |
| 4.49 | Isolated atoms, Kirkland f(0) | Ice, 0.92 g/cm3 | [C] icefwd.physics |
| 4.87 | Isolated atoms | Liquid water, 25 C | Yesibolati et al., PRL 124, 065502 (2020), 10.1103/PhysRevLett.124.065502 [R] |
| 4.53 | Isolated atoms | Low-density amorphous ice | Vulovic et al., JSB 183, 19 (2013), 10.1016/j.jsb.2013.05.008 [S] |
| 4.48 +- 0.19 | Liquid-cell electron holography | Liquid water | Yesibolati et al. 2020 [R] |
| 3.5 +- 1.2 | Electron holography | Vitreous ice | Harscher and Lichte, Proc. ICEM-14 (1998), vol. 1, p. 553 [S] |
| 3.63 +- 0.04 | DFT (PBE) | Water, 0.92 g/cm3 | Leung, JPCL 1, 496 (2010), 10.1021/jz900268s [R] |
| 3.1 | DFT | Water | Kathmann, Kuo and Mundy, JACS 130, 16556 (2008); 131, 17522 (2009) [S] |
| 4.32 +- 0.20 | DFT, nuclear core and surface dipole terms | Water, 1.0 g/cm3 | Remsing et al., JPCL 5, 2767 (2014), 10.1021/jz501067w [S] |
| 3.6 | Assumed simulation input | Vitreous ice | Shang and Sigworth, JSB 180, 10 (2012), 10.1016/j.jsb.2012.04.021 [R] |
| about 7.9 | Isolated atoms | Protein, 1.35 g/cm3 | [C] |

Conclusion. No measurement pins down the MIP of vitreous ice. The only one, 3.5 +- 1.2 V (Harscher and Lichte 1998), used polystyrene spheres embedded in the ice as the reference, and Yesibolati et al. note it may include charging, thermal expansion and recrystallization errors. The best measurement is on liquid water: 4.48 +- 0.19 V (Yesibolati et al. 2020), 8% below the isolated-atom value of 4.87 V at the same density, and they match it to the 4.32 +- 0.20 V DFT value of Remsing et al. (2014, quoted in Yesibolati et al.), which includes nuclear core and surface dipole terms. Older DFT values of 3.1 to 3.8 V and the 3.6 V used in cryoEM simulation (Shang and Sigworth 2012) are lower; Yesibolati et al. attribute the DFT values to low simulated density and missing core and surface terms. For semiconductors, DFT MIPs are about 10% below isolated-atom values (Kruse et al., Ultramicroscopy 106, 105 (2006), 10.1016/j.ultramic.2005.06.057 [R]). Himes and Grigorieff (IUCrJ 8, 943 (2021), 10.1107/S2052252521008538 [R]) argue the opposite sign for amorphous carbon and scale their potentials up by 1.038.

Consequence for contrast. With isolated atoms, protein minus ice is about 7.9 - 4.6 = 3.3 V. Lowering only the ice by 8% raises this difference by about 11%; lowering both by 8% lowers it by 8%. Bonding changes protein to ice contrast at the 10% level.
