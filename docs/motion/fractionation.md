---
title: Dose fractionation
description: Each frame of a moving sample needs its own potential, so ten frames cost about six static tilts.
---

```{figure} ../assets/figures/dose-fractionation.png
:label: fig-fractionation
:alt: Time of a static tilt and of ten frames, split into steps

Time for one tilt of a 100 nm lamella: static, with 10 frames, and with 10 frames when the atoms are read again for each frame.
```

A detector records each tilt as a movie of several frames. Between frames the sample moves, so each frame needs its own potential and its own multislice pass.

| Step, one tilt of a 100 nm lamella | How often | Time |
|---|---|---|
| Read the atoms | once per tilt | 16 s |
| Move the atoms | every frame | 4 s, CPU |
| Build the potential | every frame | 10 s |
| Multislice | every frame | 4 s |

The atoms are made once per tilt series, which takes about 90 s on 32 CPU threads (estimate).

For 41 tilts of the 100 × 100 nm field and a 100 nm lamella, with tilts counted as untilted images, this adds up to 0.4 h static and 2.2 h with 10 frames. Experiments on lamellae have used 10 frames per tilt, for example @tuijtel2024 and @hoffmann2022.

Thermal vibration needs no extra frames. Its period is picoseconds and a frame lasts milliseconds, so every frame sees the same spread of positions.
