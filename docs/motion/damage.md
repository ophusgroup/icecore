---
title: Radiation damage
description: What damage does to ice and to protein over a tilt series, and how much of it a simple envelope covers.
---

Damage is not in the benchmark images, and it is large by the end of a tilt series. By tilt 41 of a series at 3 e/Å² per tilt, ignoring it costs 46% of the shot noise of one tilt for 20 Å shapes and 25% for 7 Å helices.

The standard model multiplies the signal amplitude by $\exp(-N/2N_e)$, where $N$ is the dose so far and $N_e$ is the critical dose. @grant2015 measured 39, 9.1, and 4.3 e/Å² for details of 20, 7, and 3 Å. It is one multiplication per tilt.

## Protein

| Effect left out | Tilt 1: shapes / helices / side chains | Tilt 41: shapes / helices / side chains | Cost of including it |
|---|---|---|---|
| Damage envelope | 0.03 / 0.2 / 0.2% | **46 / 25** / 9.9% | ≈ 1× |
| Atom jumps in each frame | 1.1 / 2.7 / 3.2% | not run | ≈ 6× |
| Loss of carboxyl groups and sulfur (estimate) | 0 / 0.07 / 0.02% | 0 / 0 / 0% | ≈ 1× |

## Ice

| Effect left out | Tilt 1: shapes / helices / side chains | Tilt 41: shapes / helices / side chains | Cost of including it |
|---|---|---|---|
| Thinning (estimate) | 0.02 / 0.03 / 0.05% | 0.9 / 1.0 / 2.1% | ≈ 1× |
| Hydrogen bubbles | 0% | visible if reached | ≈ 3×, or ≈ 1× with continuum water |
| Radiolysis chemistry | not modeled | not modeled | |

Values are in % of the shot noise of one tilt, for one 20S proteasome in a 100 nm lamella. Bold is over 10%. Zero means under 0.01%. Costs are relative to a static tilt on one L40S GPU.

- **Thinning.** Ice loses about 100 Å per 170 e/Å² at 300 kV [@wright2006; @mcmullan2015], which is 71 Å over this series.
- **Bubbles.** Hydrogen bubbles appear near 51 e/Å² at 120 kV in DNA-filled phage [@cheng2014], and near 10⁴ e/nm² at 100 kV in hydrated tissue [@leapman1995]. Scaled to 300 kV this is about 90 to 200 e/Å² (estimate), within reach of a 123 e/Å² series. Pure ice takes far more.
- **Specific damage.** Aspartate and glutamate lose CO₂ over about 50 e/Å² (estimate, from the densities of @bartesaghi2014; see also @hattne2018). We found no measured dose for sulfur loss and gave it the same constant. Disulfide bonds are not included.

The envelope is the same in every copy, so an average of $N$ particles needs it to 10% / $N$. Atom jumps differ between copies and average out.

For a forward model, add the envelope. Thinning is small. Expect bubbles from about 90 e/Å².
