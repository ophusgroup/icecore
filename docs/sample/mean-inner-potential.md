---
title: Mean inner potential of ice
description: The average potential of vitreous ice sets its phase shift, and only one measurement in ice exists.
---

```{figure} ../assets/figures/mean-inner-potential.png
:label: fig-mip
:alt: Measured and calculated mean inner potentials of water and ice

Measured and calculated values of the mean inner potential of water and ice.
```

The mean inner potential is the average electrostatic potential of a material. It sets the phase shift of the electron wave per unit thickness, and the difference between protein and ice sets the contrast of 20 Å shapes.

| Material | Mean inner potential | Source |
|---|---|---|
| liquid water, 25 °C | 4.48 ± 0.19 V | holography in channels of known thickness [@yesibolati2020] |
| vitreous ice, 0.94 g/cm³ | 4.22 ± 0.18 V | the liquid value scaled by density; used here |
| vitreous ice | 3.5 ± 1.2 V | holography of latex spheres in ice [@harscher1998], as quoted by @duninborkowski2019 |
| liquid water, isolated atoms | 4.87 V | sum of the scattering factors of @kirkland2010 at 0.997 g/cm³ |
| protein | none found | |

100 nm of ice shifts the phase of a 300 kV electron by 2.76 rad at 4.22 V, and by 2.99 rad with isolated atoms.

## The bonding correction

Bonding moves the valence electrons, so the mean inner potential of water is about 8% lower than that of isolated atoms. This changes the scattering factor only at low spatial frequency. We multiply the scattering factor $f(q)$ of every H, C, N, O, P, and S atom by

$$
1 - 0.079\,\exp\!\left[-(q/0.42\ \text{Å}^{-1})^2\right],
$$

where $q$ = 1/$d$ is the spatial frequency of a detail of size $d$. This lowers the potential by 7.8% at 20 Å, 7% at 7 Å, and 4% at 3 Å, and leaves it unchanged at 1 Å. Ions and metals stay isolated atoms.

The number 0.079 comes from liquid water, 4.48 V measured by @yesibolati2020 against 4.87 V for isolated atoms. The shape in $q$ is our own approximation, based on how the 1s electron of hydrogen contracts in a bond. We have no citation for it. The correction changes a table once, so it adds no GPU time. It does not calculate bonding, which needs density functional theory (DFT). See [](bonding-charges.md).

For proteins, RNA, and lipids we found no measurement, and use the ratio of water, 0.92 ± 0.04 of isolated atoms. Measured and calculated ratios for other bonded solids lie between 0.70 and 0.92 [@lu2026; @wanner2006; @lunt2009; @gruza2020; @kruse2006]. Protein minus ice is then 3.09 V, with an uncertainty of about 10%.

## How certain is the ice value

- The density of low-density amorphous ice is 0.94 g/cm³ [@mishima1985]. Density explains 0.26 V of the 0.98 V between liquid water and the 1998 ice value.
- Calculations that include the core electrons agree with the liquid measurement, 4.32 ± 0.20 V at 1 g/cm³ [@remsing2014]. Calculations without core electrons, or at low density, give 3.4 to 3.9 V [@kathmann2011; @leung2010; @sellner2014; @pham2014], as compared by @yesibolati2020.
- The 1998 study also gave 8.5 ± 0.7 V for polystyrene, as quoted by @duninborkowski2019. A recent measurement gives 6.48 ± 0.24 V at 5.3 K [@lu2026], which is 8 to 11% below isolated atoms, depending on the density of the spheres. The scale of the 1998 values is therefore uncertain.
- The 1998 study is still cited in simulation papers, for example by @hettler2021.

We found no measurement in ice since 1998. Cryo electron holography at 300 kV with a known thickness, a vacuum reference, and low dose would settle it. Protein crystals of known thickness in the same ice would give protein minus ice.
