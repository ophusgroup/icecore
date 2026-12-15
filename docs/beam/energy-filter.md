---
title: Energy filter
description: What the slit width, the filter's imperfections, and no filter at all cost.
---

```{figure} ../assets/figures/energy-filter.png
:label: fig-filter
:alt: Error against slit width, and signal over shot noise against slit width

Left: error of treating the image as zero-loss only, over the shot noise of one tilt, for each slit width. Right: signal power over the shot noise power of one tilt, for a 200 nm lamella. Both rest on an estimated loss spectrum.
```

The filter removes electrons that lost energy in the sample, which raises the contrast of frozen protein at 300 kV [@yonekura2006] and is current practice in tomography [@dickerson2022]. A slit centered on the zero-loss peak (ZLP) passes losses up to half its width. The passed electrons keep the elastic contrast, at a focus shifted by $C_c\,\Delta E/E$, where $C_c$ = 2.7 mm is the chromatic aberration, $\Delta E$ the energy loss, and $E$ the beam energy.

| Filter, 200 nm lamella | 20 Å shapes | 7 Å helices, sheets | 3 Å side chains |
|---|---|---|---|
| No filter | 15% | 9.4% | 8.4% |
| 30 eV slit | 1.4% | 1.1% | 1.0% |
| 20 eV slit | 0.13% | 0.10% | 0.10% |

Values are the error in % of the shot noise of one tilt.

Without a filter the error grows to 29% for 20 Å shapes at 400 nm, and it is likely a lower bound. Centered slits of 10 to 20 eV cost under 1% up to 400 nm. These numbers depend on where the losses begin: with an onset of 6 to 7 eV in place of 7.5 eV, a 20 eV slit costs 0.2 to 0.3% at 200 nm.

The filter also sets the signal. For 20 Å shapes at 200 nm, the signal power over the shot noise power is 1.45 in the zero-loss image and 1.13 with no filter.

## Imperfections of the filter

| Artifact | Limit on the [Thermo Fisher datasheet](https://assets.thermofisher.com/TFS-Assets/MSD/Datasheets/selectris-imaging-filters-extended-ds0352.pdf), 300 kV | Error at 200 nm, largest band, % of the shot noise of one tilt |
|---|---|---|
| Non-isochromaticity, change of the ZLP energy across the field | < 1 eV (Selectris), < 0.3 eV (Selectris X) | 0.02%, 20 eV slit |
| Drift of the ZLP | < ±1.5 eV per 24 h | 0.05%, 20 eV slit |
| 5 eV slit clips the ZLP | 2.5 eV, both limits added | half the dose lost |
| Geometric distortion | < 0.5% (Selectris), < 0.1% (Selectris X) | 11% for 3 Å side chains, after aligning each particle |
| Chromatic distortion, image position changes with energy | < 0.4% (Selectris), < 0.1% (Selectris X) | 4% for 3 Å side chains (estimate) |

A 5 eV slit is narrow enough to be clipped by drift. A 10 eV slit neither clips nor passes losses within these limits.

```{admonition} Estimates in this page
:class: note
The loss spectrum is one peak at 21 eV fitted to the two slit widths of @rice2018, with a sharp onset. The datasheet gives no energy range for the chromatic distortion, and we spread it over 10 eV.
```

## Cost

One image per passed loss energy, 4 ms each at 4096² pixels on one L40S GPU. A model of a real filter also needs its calibration: ZLP centering, isochromaticity, and a distortion map.

```{include} ../parts/isolated-atoms.md
```
