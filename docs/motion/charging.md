---
title: Charging
description: The charge measured in thin ice acts as a weak lens. The charge of a lamella is not known and could matter.
---

```{figure} ../assets/figures/charging.png
:label: fig-charging
:alt: Apparent shift of a feature against the net charge per area, for three defocus values

Apparent shift of a feature 50 nm from the center of the charging lens, against the net charge per area, for three values of underfocus. The vertical line is the charge that matches the measured lens.
```

A uniformly charged patch of ice adds a phase

$$
\varphi(r) = \varphi_0 - c\,r^2, \qquad f = \frac{\pi}{\lambda c},
$$

where $r$ is the distance from the center, $c$ is set by the charge, $\lambda$ is the electron wavelength, and $f$ is the focal length of the lens this makes. @russo2018charge measured a lens of about 60 mm focal length for ice in 1.2 µm holes.

At 3 µm underfocus, a feature 50 nm from the lens center then appears shifted by 0.025 Å. A shift of 1 Å needs 40× that charge. At the measured size, leaving out this lens changes a 100 nm field by 0.03% of the shot noise of one tilt for 3 Å side chains, and by less for the coarser bands. Including it costs one multiplication.

This is not a limit for lamellae. It is one smooth lens, with the charge of thin ice over holes. It leaves out charges trapped inside the sample, electrons knocked out of it, patches of surface charge, and fields that change during the exposure. All of these make local electric fields which deflect the beam.

## How much charge would matter?

```{figure} ../assets/figures/charging_range.png
:label: fig-charging-range
:alt: Image error against charge for a smooth charge lens and for trapped charges at random positions, with a line at 10% of the shot noise of one tilt

Error of leaving charging out, for a 100 nm lamella at 3 µm underfocus. Left: the smooth lens above, with its charge multiplied by a factor, after one shift per image is removed. Right: single charges trapped at random positions in the lamella. The dashed line is 10% of the shot noise of one tilt.
```

- **Smooth charge.** 20× the charge of thin ice reaches 10% of the shot noise of one tilt for 3 Å side chains in a 100 nm field. The error power grows with the square of the field, so about 2.5× would be enough in an 800 nm field (estimate).
- **Trapped charges.** About 0.14 charges per nm³ reach 10% for 3 Å side chains, 0.15 for 20 Å shapes, and 0.27 for 7 Å helices. A series of 41 tilts at 3 e/Å² makes about 31 energy losses per nm³, so one trapped charge for every 200 losses is enough.

The trapped charges sit at independent positions, and ice with a relative permittivity of 3.1 reduces their field. Opposite charges which stay close together cancel and give less. Clusters and patches of charge give more. How many charges stay trapped in a lamella is not known, so we cannot say that charging is small.

Charge that fluctuates from place to place and during the exposure also blurs high resolution. @russo2018beeswarm estimate a 7% amplitude loss at 2.35 Å for 10 µm defocus, and a negligible loss at 2 to 4 µm.

```{admonition} Not measured
:class: warning
We found no measurement of charge on a lamella, which may charge far more than ice in a hole. A conductive platinum layer is reported to reduce the motion of lamellae strongly [@wang2023]. The lens leaves out the dielectric response of ice, and neither model includes image charges. Both would lower the phase.
```
