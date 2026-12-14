Reference: rung 5 of `cell1000m_rowc` (absorptive multislice, atomic water). Pass line: error power below 0.1 of the shot-noise power of one tilt (3 e/Å², zero-loss image).

**t_max, 20 Å band (16–25 Å)** (wall time at t_max)

| Row | Weak phase projection | Strong phase projection | Single scatt., CTF per slab | Multislice | Absorptive multislice |
|---|---|---|---|---|---|
| Coarse-grained proteins, continuum water | 32 nm | 42 nm | 32 nm | 42 nm | 42 nm |
| Atomic proteins, continuum water | 48 nm | 67 nm | 48 nm | 70 nm | 70 nm |
| Atomic proteins, atomic water | 85 nm | 141 nm | 87 nm | >800 nm | reference |

**t_max, 7 Å band (5.6–8.75 Å)** (wall time at t_max)

| Row | Weak phase projection | Strong phase projection | Single scatt., CTF per slab | Multislice | Absorptive multislice |
|---|---|---|---|---|---|
| Coarse-grained proteins, continuum water | <25 nm | <25 nm | <25 nm | <25 nm | <25 nm |
| Atomic proteins, continuum water | 41 nm | 46 nm | 43 nm | 50 nm | 50 nm |
| Atomic proteins, atomic water | 82 nm | 95 nm | 113 nm | >800 nm | reference |

**t_max, 3 Å band (2.4–3.75 Å)** (wall time at t_max)

| Row | Weak phase projection | Strong phase projection | Single scatt., CTF per slab | Multislice | Absorptive multislice |
|---|---|---|---|---|---|
| Coarse-grained proteins, continuum water | <25 nm | <25 nm | <25 nm | <25 nm | <25 nm |
| Atomic proteins, continuum water | <25 nm | <25 nm | <25 nm | <25 nm | <25 nm |
| Atomic proteins, atomic water | 34 nm | 35 nm | 131 nm | >800 nm | reference |

**Cost of the sample potential per row** (one nested 25-800 nm pass, 4096², all rungs; seconds for the whole pass). Times from different machines do not compare; the clean per-rung times are in `runs/cost_mac/cost_table.json`.

| Row | Machine | Scatterers | Scene streaming (s) | Atoms or beads to potential (s) | Continuum water (s) | Multislice, 12 waves (s) | Wall (s) |
|---|---|---|---|---|---|---|---|
| Coarse-grained proteins, continuum water | L40S workstation, GPU not shared | 1.16e+07 | 178 | 261 | 81 | 87 | 615 |
| Atomic proteins, continuum water | this Mac, GPU shared with other runs | 2.04e+08 | 92 | 756 | 1643 | 245 | 2759 |
| Atomic proteins, atomic water | L40S workstation, GPU not shared | 7.9e+08 | 608 | 93 | 0 | 87 | 795 |
