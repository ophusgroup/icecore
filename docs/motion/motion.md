---
title: Beam-induced motion
description: How much a static model misses while the sample moves during one tilt.
---

```{figure} ../assets/figures/motion-error.png
:label: fig-motion
:alt: Error of a static tilt against ten frames of moving atoms, for each kind of motion

Error of a static tilt against 10 frames of moving atoms, over the shot noise of one tilt. 100 nm lamella, 3 e/Å² in the tilt, each frame aligned by one shift. The water bars move each atom on its own, which is an upper bound for 20 Å shapes and 7 Å helices. The table below gives the estimate that keeps the liquid.
```

The benchmark images are static. Here we move the atoms during the exposure, in 10 frames, and compare the sum with a static image.

```{admonition} Guessed sizes
:class: warning
The tilt and drift of a lamella during one exposure are guesses from ice domes in holes [@naydenova2020]. We found no measurement on lamellae. Motion is not part of the benchmark images or the [trade-off tables](../tradeoffs/grids.md).
```

## All terms in one model

Each term moves the atoms, so one pass over the atoms per frame can hold all of them.

| Term | Size, and where it was measured | 20 Å shapes | 7 Å helices, sheets | 3 Å side chains |
|---|---|---|---|---|
| Lamella tilt and drift | 2 mrad, guess from holes | 1.9% | 3.3% | 12% |
| | 10 mrad, guess from holes | 16% | 30% | 36% |
| Local motion in patches of 100 to 200 nm | 1 Å per tilt, lamellae (estimate) | < 1% | < 1% | < 1% |
| | 6 Å per tilt, lamellae (estimate) | < 1% | 13% | 35% |
| Water diffusion | 1.1 Å² per e/Å², holes (estimate) | < 1% | 4.0% | 23% |
| Radiation damage, first tilt | critical dose 4.3 e/Å² for 3 Å side chains | 1.1% | 2.9% | 2.7% |
| Charging lens | focal length 60 mm, thin ice in holes | < 0.1% | < 0.1% | < 0.1% |
| Charging of a lamella | not measured | unknown | unknown | unknown |

Values are the error of a static first tilt without the term, in % of the shot noise of one tilt.

- **Lamella tilt.** Aligning the frames removes the drift. It cannot remove the shift that grows with depth, ±5 Å at the faces of a 100 nm lamella for 10 mrad.
- **Local motion.** @kong2026 measured shifts in lamellae of up to 20 Å after full-frame alignment, with means per image from below 1 to above 6 Å. Aligning patches removes most of it.
- **Water diffusion.** The size is that of @mcmullan2015, 0.37 Å² per e/Å² along each axis. The values keep the liquid structure. Moving each atom on its own gives 4%, 10%, and 22%, an upper bound for the two coarser bands.
- **First electrons.** Much of the motion falls at the start of the exposure [@brilot2012], in the first 4 e/Å² [@russo2014; @naydenova2020]. That burst is inside the lamella rows.
- **Motion over the series.** The sample also deforms gradually from tilt to tilt, which alignment software corrects [@zheng2022]. It is not included here.

## Cost

Ten frames cost about 6× a static tilt: 193 against 34 s for a 100 nm lamella on one L40S GPU, whatever the number of terms. See [](fractionation.md).

Damage and a constant charge do not need frames. [](damage.md) and [](charging.md) treat each as one multiplication. Charge that changes during the exposure would need frames, and we found no measurement of it in a lamella.
