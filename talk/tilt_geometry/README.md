# Tilt geometry slides

Minimum sample geometry for a ±60° tilt series and its cost, for the Biohub talk (Dec 15 2026).

| Script | Output |
|---|---|
| `tilt_numbers.py` (numpy) | `numbers.json`: sizes X, Y, D, margin R, zero-loss, defocus gradient (beam session data), cost scaled from `forward/runs/cell1000mip_rowc/cost.json` (L40S, bonding correction, the deck's reference) |
| `fig_backup.py` (matplotlib) | `Talks/2026_CZI_cryoET/tilt_geometry/fig_zero_loss.png`, `fig_defocus.png` |
| `build_slides.py vNN` (python-pptx) | `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_tilt_geometry_vNN.pptx` |
| `render.sh deck out` | Quick Look renders |
| `check_fit.py deck [slide]` | text that needs more than 97% of its box, or overlaps other text, measured with the Arial and Cambria Math font files |

Cost model (every time on the slides): absorptive multislice, lookup-table projected potentials, 2.5 Å slices, one L40S, atoms already made. Time per slice ∝ pixels (38.9 ms of grid work per 4096² slice: potential, transmission and one wave of propagation from the bonding-corrected pass) plus 23 ns per atom (Mac rung 1 deposit); memory scaled from 5.7 GB at 4096². Rotated atoms, box W + 2R wide and (W + 2R) tan θ + t / cos θ deep. One 200 nm benchmark image is 36 s on the L40S; the same model alone on the M3 Max takes 109 s (cost_mac, rung 5), and the 14 s on the slice-convergence slide is water alone (2 elements, no zero-loss absorption, talk/physics_ladder/slice_cost_dz.py).

PowerPoint sizes a line from the font's Windows metrics, and Cambria Math's are 5.6 em tall (Arial 1.1 em), so a percentage line spacing pushes any line with a Cambria Math run far down its box. Quick Look does not show this. Every label here gets an exact spacing in points (`exact()` in `build_slides.py`).

`numbers.json` → `headline` holds what the main slide quotes, for other slides: one 41-tilt series of an 800 nm field at ±60° on a 200 nm lamella, 11.5 L40S GPU hours at 0.98 Å pixels (26 GB, 20 and 7 Å bands only) or 114 GPU hours at 0.244 Å (416 GB: 10 L40S or tiles of the field). `L_ice_14mrad_20eV` is ice in this model at Rice's aperture and slit (346 nm against the measured 322 nm), from `talk/golden_tests/aperture_loss.py`.
