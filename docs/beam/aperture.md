---
title: Objective aperture
description: Electrons beyond 10 mrad carry no signal for 3 to 20 Å details, and add noise.
---

```{figure} ../assets/figures/aperture.png
:label: fig-aperture
:alt: Zero-loss fraction, decay length, contrast and signal to noise for three apertures, and image change against 10 mrad

A 10 mrad aperture, a 14.3 mrad aperture, and no aperture. Upper row: zero-loss electrons kept, decay length of the zero-loss image, and signal-to-noise power per tilt relative to 10 mrad. Lower row: change of the image against 10 mrad, over the shot noise of one tilt.
```

Cryo electron tomography uses an objective aperture of 70 or 100 µm, which is about 10 or 14.3 mrad on a Krios. Of the papers from 2021 to 2026 we read that state it, about 19 used 70 µm and 23 used 100 µm, for example @klumpe2021 and @hou2023. None worked without one, except with a phase plate. Simulators differ: InSilicoTEM defaults to 10.6 mrad [@vulovic2013], while Parakeet and abTEM apply no aperture.

Without an aperture, the electrons scattered to high angles form a flat background. It carries no signal for details of 3 to 20 Å, and it adds counts, so the shot noise grows.

| Lamella thickness (nm) | 100 | 200 | 400 | 800 |
|---|---|---|---|---|
| Signal-to-noise power per tilt with no aperture, against 10 mrad | 0.92× | 0.84× | 0.71× | 0.50× |

The decay length $L$ of the zero-loss image, with $\langle I \rangle = \exp(-t/L)$ for thickness $t$, is 280 nm for 10 mrad, 300 nm for 14.3 mrad, and 370 nm with no aperture.

The images themselves change by at most 8.9% of the shot noise of one tilt, for 20 Å shapes at 400 nm, and nearly all of that is the flat background. The illumination is coherent here, so this is an upper bound.

A simulation must use the aperture of the data it is compared with. One run gives all three apertures, so the choice has no compute cost.
