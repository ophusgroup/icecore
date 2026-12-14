Reference: rung 5 of `cell1000mip_rowc` (absorptive multislice, atomic water). Pass line: error power below 0.1 of the shot-noise power of one tilt (3 e/Å², zero-loss image).

**t_max, 20 Å band (16–25 Å)** (wall time at t_max)

| Row | Weak phase projection | Strong phase projection | Single scatt., CTF per slab | Multislice | Absorptive multislice |
|---|---|---|---|---|---|
| Coarse-grained proteins, continuum water | 40 nm | 51 nm | 40 nm | 51 nm | 51 nm |
| Atomic proteins, continuum water | 58 nm | 78 nm | 58 nm | 83 nm | 83 nm |
| Atomic proteins, atomic water | 100 nm | 155 nm | 102 nm | >800 nm | reference |

**t_max, 7 Å band (5.6–8.75 Å)** (wall time at t_max)

| Row | Weak phase projection | Strong phase projection | Single scatt., CTF per slab | Multislice | Absorptive multislice |
|---|---|---|---|---|---|
| Coarse-grained proteins, continuum water | <25 nm | <25 nm | <25 nm | <25 nm | <25 nm |
| Atomic proteins, continuum water | 48 nm | 53 nm | 51 nm | 60 nm | 60 nm |
| Atomic proteins, atomic water | 91 nm | 101 nm | 134 nm | >800 nm | reference |

**t_max, 3 Å band (2.4–3.75 Å)** (wall time at t_max)

| Row | Weak phase projection | Strong phase projection | Single scatt., CTF per slab | Multislice | Absorptive multislice |
|---|---|---|---|---|---|
| Coarse-grained proteins, continuum water | <25 nm | <25 nm | <25 nm | <25 nm | <25 nm |
| Atomic proteins, continuum water | <25 nm | <25 nm | <25 nm | <25 nm | <25 nm |
| Atomic proteins, atomic water | 35 nm | 36 nm | 149 nm | >800 nm | reference |

**Cost of the sample potential per row** (one nested 25-800 nm pass, 4096², all rungs; seconds for the whole pass). Times from different machines do not compare; the clean per-rung times are in `runs/cost_mac/cost_table.json`.

| Row | Machine | Scatterers | Scene streaming (s) | Atoms or beads to potential (s) | Continuum water (s) | Multislice, 12 waves (s) | Wall (s) |
|---|---|---|---|---|---|---|---|
| Coarse-grained proteins, continuum water | L40S workstation, GPU not shared | 1.16e+07 | 193 | 261 | 80 | 87 | 630 |
| Atomic proteins, continuum water | L40S workstation, GPU not shared | 2.04e+08 | 61 | 70 | 98 | 87 | 324 |
| Atomic proteins, atomic water | L40S workstation, GPU not shared | 7.9e+08 | 149 | 105 | 0 | 87 | 350 |
