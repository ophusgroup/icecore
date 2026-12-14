Reference: rung 5 of `cell1000m_rowc` (multislice with zero-loss attenuation, atomic water). Acceptable: error power below shot-noise power at 3 e/Å² per tilt.

**t_max, near 20 Å (16–25 Å)** (wall time at t_max)

| Row | Weak phase projection | Strong phase projection | Single scatt., CTF per slab | Multislice | Multislice + inelastic |
|---|---|---|---|---|---|
| Atomic proteins, continuum water | >800 nm | >800 nm | >800 nm | >800 nm | >800 nm |
| Atomic proteins, atomic water | >800 nm | >800 nm | >800 nm | >800 nm | reference |

**t_max, near 4 Å (3.2–5 Å)** (wall time at t_max)

| Row | Weak phase projection | Strong phase projection | Single scatt., CTF per slab | Multislice | Multislice + inelastic |
|---|---|---|---|---|---|
| Atomic proteins, continuum water | >800 nm | >800 nm | >800 nm | >800 nm | >800 nm |
| Atomic proteins, atomic water | 153 nm | 166 nm | >800 nm | >800 nm | reference |

**Cost of the sample potential per row** (one nested 25-800 nm pass, 4096², all rungs; seconds for the whole pass). Times from different machines do not compare; the clean per-rung times are in `runs/cost_mac/cost_table.json`.

| Row | Machine | Scatterers | Scene streaming (s) | Atoms or beads to potential (s) | Continuum water (s) | Multislice, 12 waves (s) | Wall (s) |
|---|---|---|---|---|---|---|---|
| Atomic proteins, continuum water | this Mac, GPU shared with other runs | 2.04e+08 | 92 | 756 | 1643 | 245 | 2759 |
| Atomic proteins, atomic water | L40S workstation, GPU not shared | 7.9e+08 | 608 | 93 | 0 | 87 | 795 |
