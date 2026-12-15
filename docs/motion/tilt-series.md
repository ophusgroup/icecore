---
title: Models over a tilt series
description: Damage and water motion grow with dose. Which models hold up to the last tilt, and what they cost.
---

Dose accumulates over a tilt series, so an effect that is small in the first tilt can dominate the last. This table compares models for each effect, for a 100 nm lamella and 41 tilts of 3 e/Å².

| Effect | Model | Tilt 1: shapes / helices / side chains | Tilt 41: shapes / helices / side chains | Cost |
|---|---|---|---|---|
| Damage | none | 1.1 / 2.9 / 2.7% | **46 / 25** / 9.9% | 1× |
| | envelope, one multiplication | 1.1 / 2.7 / 3.2% | not run | ≈ 1× |
| | atom jumps, 10 frames | reference | reference | ≈ 6× |
| Water motion | same water every tilt | < 1 / 4.0 / **23%** | **22 / 27 / 44%** | 1× |
| | new water every tilt | < 1 / 4.0 / **23%** | < 1 / 4.0 / **23%** | ≈ 3×, or ≈ 1× with [surrogate water](../surrogates/water.md) |
| | water diffusion, 10 frames | reference | reference | ≈ 6× |
| Lamella motion | none, 2 mrad per image | 1.9 / 3.3 / **12%** | not measured | 1× |
| | none, 10 mrad per image | **16 / 30 / 36%** | not measured | 1× |
| | tilt and drift, 10 frames | reference | reference | ≈ 6× |
| Charging lens, size from thin ice | none | < 0.1% | < 0.1% | 1× |
| Charging of a lamella | none | not measured | not measured | 1× |

Errors are in % of the shot noise of one tilt, for 20 Å shapes, 7 Å helices, and 3 Å side chains. Bold is over 10%. Costs are relative to a static tilt of 34 s on one L40S GPU, which includes 16 s to read the atoms. Values for tilt 41, and all values for water, are estimates. The sizes of the lamella motion are guesses.

## What to use

- **Damage:** one envelope per tilt, ≈ 1×. It is the same in every particle, so averages feel it early. For 3 Å side chains the error is already 3% of the shot noise of one tilt by tilt 3.
- **Water:** new water at every tilt. Keeping the same water is over 10% from tilt 10 for 20 Å shapes, from tilt 2 for 7 Å helices, and from the first tilt for 3 Å side chains. Water differs around every particle, so its error averages out.
- **3 Å side chains:** 10 frames per tilt, ≈ 6×.

The texture of the water fades with dose. Its correlation falls to 1/e after 55, 6.7, and 1.2 e/Å² for 20 Å shapes, 7 Å helices, and 3 Å side chains, from the diffusion measured by @mcmullan2015.

Damage to specific bonds, hydrogen loss, and charge fluctuations are not modeled. Surrogate water is not tested at the border with proteins.
