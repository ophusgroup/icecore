---
title: Charging
description: The charge measured in ice holes acts as a weak lens. Lamellae have not been measured.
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

At 3 µm underfocus, a feature 50 nm from the lens center then appears shifted by 0.025 Å. A shift of 1 Å needs 40× that charge. At the measured size, charging changes the image by under 0.1% of the shot noise of one tilt, so it can be left out. Including it costs one multiplication.

Charge that fluctuates from place to place blurs high resolution. @russo2018beeswarm estimate a 7% amplitude loss at 2.35 Å for 10 µm defocus, and a negligible loss at 2 to 4 µm.

```{admonition} Not measured
:class: warning
We found no measurement of charge on a lamella, which may charge far more than ice in a hole. A conductive platinum layer is reported to reduce the motion of lamellae strongly [@wang2023]. The dielectric response of ice and image charges are left out here, and both would lower the phase.
```
