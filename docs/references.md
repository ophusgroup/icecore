---
title: References
description: The literature behind the benchmark, by topic.
---

Each entry links to the paper. Values that came from a paper are cited where they are used.

## Simulation methods and codes

- Potentials, scattering factors, and multislice: @kirkland2010. Band limit of 2/3: @orszag1971.
- abTEM: @madsen2021. PRISM: @ophus2017.
- Simulators for cryo electron microscopy: InSilicoTEM [@vulovic2013], cisTEM [@himes2021], Parakeet [@parkhurst2021], and TEM-simulator [@rullgard2011].

## Ice, water, and mean inner potential

- Attenuation and inelastic mean free path in ice: @rice2018. Ice thickness from transmitted intensity: @brown2022.
- Mean inner potential of liquid water: @yesibolati2020. Calculations: @remsing2014, @kathmann2011, @leung2010, @sellner2014, @pham2014.
- The 1998 value for vitreous ice: F. Harscher and H. Lichte, Proc. ICEM-14, vol. 1, p. 553 (1998), as quoted by @duninborkowski2019. We have not read the original.
- Density of amorphous ice: @mishima1985. Vibration in ice: @herrero2011.
- Other bonded solids: @lu2026, @wanner2006, @lunt2009, @gruza2020, @kruse2006. A simulation that uses 3.5 V: @hettler2021.

## Bonding and charge

- Charges seen in maps: @yonekura2015, @bartesaghi2014. Ionic scattering factors: @peng1998, @yonekura2018.
- Aspherical atoms: @kulik2025. Electronic structure codes at scale: @gavini2023.

## Resolution and averaging

- What is visible at each resolution: @pintilie2021, @casanal2019, @baker2007.
- Particles needed for a resolution: @rosenthal2003.
- Subtomogram averages inside cells: @tegunov2021, @hoffmann2022, @tuijtel2024.

## Microscope and detector

- Coherence and aberrations: @glaeser2021, @nakane2020, @mastronarde2024, @zivanov2018, @grant2015mag.
- Energy filtering and inelastic scattering: @yonekura2006, @dickerson2022, @peet2019.
- Tilt schemes and lamella workflows: @hagen2017, @eisenstein2023, @klumpe2021, @hou2023.
- Detector and filter limits: Thermo Fisher datasheets of the Falcon 4i and the Selectris, and their application notes.

## Motion, charging, and damage

- Motion in holes: @brilot2012, @russo2014, @naydenova2020. Motion in lamellae: @kong2026. Motion of tilt series: @zheng2022. A conductive layer on lamellae: @wang2023.
- Motion of water under the beam: @mcmullan2015.
- Charging: @russo2018charge, @russo2018beeswarm.
- Damage: @grant2015, @hattne2018. Thinning of ice: @wright2006. Bubbles: @cheng2014, @leapman1995.

## Structures in the cell model

Protein Data Bank entries 6QZP, 5GJR, 5LE5, 3JAR, 8A2T, 1ZBB, 1KX5, and 1UBQ, with other soluble proteins listed in [`scene/templates.py`](https://github.com/ophusgroup/icecore/blob/main/scene/templates.py).
