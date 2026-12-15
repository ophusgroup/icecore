---
title: References
description: The literature behind the benchmark, by topic.
---

Each entry links to the paper. Values that came from a paper are cited where they are used.

## Simulation methods and codes

- Potentials, scattering factors, and image formation: @kirkland2010. Multislice: @cowley1957. Band limit of 2/3: @orszag1971.
- abTEM: @madsen2021, with the projected potential of @vandenbroek2015. PRISM: @ophus2017.
- Simulators for cryo electron microscopy: InSilicoTEM [@vulovic2013], cisTEM [@himes2021], Parakeet [@parkhurst2021], and TEM-simulator [@rullgard2011].

## Ice and water

- Attenuation and inelastic mean free path in ice: @rice2018. Ice thickness from transmitted intensity: @brown2022.
- Ice as a random field: @parkhurst2024. Hydration layers: @shang2012.
- Mean inner potential of liquid water: @yesibolati2020. Calculations: @remsing2014, @kathmann2011, @leung2010, @sellner2014, @pham2014.
- The 1998 value for vitreous ice: @harscher1998, as quoted by @duninborkowski2019. We have not read the original.
- Density of amorphous ice: @mishima1985. Vibration in ice: @herrero2011.
- Other bonded solids: @lu2026, @wanner2006, @lunt2009, @gruza2020, @kruse2006. A simulation paper that cites the 1998 study: @hettler2021.

## Bonding and charge

- Charges seen in maps: @yonekura2015, @bartesaghi2014. Ionic scattering factors: @peng1998, @yonekura2018.
- Aspherical atoms: @kulik2025. Electronic structure codes at scale: @gavini2023.

## Resolution and averaging

- What is visible at each resolution: @pintilie2021, @casanal2019, @baker2007.
- Particles needed for a resolution: @rosenthal2003.
- Subtomogram averages inside cells: @tegunov2021, @hoffmann2022, @tuijtel2024.

## Microscope and detector

- Coherence and aberrations: @glaeser2021, @nakane2020, @mastronarde2024, @zivanov2018, @zivanov2020, @grant2015mag.
- Energy filtering and inelastic scattering: @yonekura2006, @dickerson2022, @peet2019.
- Tilt schemes and lamella workflows: @hagen2017, @eisenstein2023, @klumpe2021, @hou2023.
- Detector and filter limits: Thermo Fisher datasheets of the [Falcon 4i](https://assets.thermofisher.com/TFS-Assets/MSD/Datasheets/falcon-detector-datasheet-ds0371.pdf) and the [Selectris](https://assets.thermofisher.com/TFS-Assets/MSD/Datasheets/selectris-imaging-filters-extended-ds0352.pdf), and the Falcon 4i [application note](https://sites.bu.edu/cryoem/files/2024/09/Falcon4i_Apps_Note_v1.6.pdf).

## Motion, charging, and damage

- Motion in holes: @brilot2012, @russo2014, @naydenova2020. Motion in lamellae: @kong2026. Motion of tilt series: @zheng2022. A conductive layer on lamellae: @wang2023.
- Motion of water under the beam: @mcmullan2015.
- Charging: @russo2018charge, @russo2018beeswarm.
- Damage: @grant2015, @hattne2018. Thinning of ice: @wright2006. Bubbles: @cheng2014, @leapman1995.

## Structures in the cell model

The atomic models are entries of the Protein Data Bank [@berman2000]:

| Structure | Entry | Paper |
|---|---|---|
| 80S ribosome | [6QZP](https://www.rcsb.org/structure/6QZP) | @natchiar2017 |
| 26S proteasome | [5GJR](https://www.rcsb.org/structure/5GJR) | @huang2016 |
| 20S proteasome | [5LE5](https://www.rcsb.org/structure/5LE5) | @schrader2016 |
| Microtubule | [3JAR](https://www.rcsb.org/structure/3JAR) | @zhang2015 |
| Actin filament | [8A2T](https://www.rcsb.org/structure/8A2T) | @oosterheert2022 |
| Tetranucleosome | [1ZBB](https://www.rcsb.org/structure/1ZBB) | @schalch2005 |
| Nucleosome | [1KX5](https://www.rcsb.org/structure/1KX5) | @davey2002 |
| Ubiquitin | [1UBQ](https://www.rcsb.org/structure/1UBQ) | @vijaykumar1987 |

The other soluble molecules are thioredoxin [1ERT](https://www.rcsb.org/structure/1ERT), calmodulin [1CLL](https://www.rcsb.org/structure/1CLL), cyclophilin A [2CPL](https://www.rcsb.org/structure/2CPL), tRNA [1EHZ](https://www.rcsb.org/structure/1EHZ), triosephosphate isomerase [1HTI](https://www.rcsb.org/structure/1HTI), eEF1A [1F60](https://www.rcsb.org/structure/1F60), enolase [2PSN](https://www.rcsb.org/structure/2PSN), GAPDH [1U8F](https://www.rcsb.org/structure/1U8F), aldolase [1ALD](https://www.rcsb.org/structure/1ALD), lactate dehydrogenase [1I10](https://www.rcsb.org/structure/1I10), and HSP90 [2CG9](https://www.rcsb.org/structure/2CG9). The code that prepares them is [`scene/templates.py`](https://github.com/ophusgroup/icecore/blob/main/scene/templates.py).

The membranes use a POPC bilayer simulated with the CHARMM36 force field [@klauda2010], from the Klauda lab.
