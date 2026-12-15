# Tilt geometry slides

Minimum sample geometry for a ±60° tilt series and its cost, for the Biohub talk (Dec 15 2026).

| Script | Output |
|---|---|
| `tilt_numbers.py` (numpy) | `numbers.json`: sizes X, Y, D, margin R, zero-loss, defocus gradient (beam session data), cost scaled from `forward/runs/cell1000mip_rowc/cost.json` (L40S, bonding correction, the deck's reference) |
| `fig_backup.py` (matplotlib) | `Talks/2026_CZI_cryoET/tilt_geometry/fig_zero_loss.png`, `fig_defocus.png` |
| `build_slides.py vNN` (python-pptx) | `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_tilt_geometry_vNN.pptx` |
| `render.sh deck out` | Quick Look renders |
| `check_fit.py deck [slide]` | text that needs more than 97% of its box, or overlaps other text, measured with the Arial and Cambria Math font files |

Cost model (every time on the slides): absorptive multislice, lookup-table projected potentials, 2.5 Å slices, one L40S, atoms already made. Source: forward's HPC table (`forward/hpc_times.json`, from the clean cell1000mip_rowc pass): 42.8 ms per 4096² slice all in (potential, one transmission, one propagation, atom binning), 34 s per 200 nm image. Split into 39 ns per atom (binning 16 ns from forward, plus the potential at 512² pixels on the same L40S, 23 ns) and 33.1 ms of grid work per 4096² slice ∝ pixels; memory scaled from 5.7 GB at 4096². Checked against separate L40S runs of the same cell (coarse_pixel_mip_timing, binning included): model 137 against 132 s at 0.244 Å, 37.5 against 34.1 s at 0.98 Å (`cost_model_check_cell_3200_slices`). Rotated atoms, box W + 2R wide and (W + 2R) tan θ + t / cos θ deep. The 14 s on the slice-convergence slide is water alone (2 elements, no zero-loss absorption, talk/physics_ladder/slice_cost_dz.py).

PowerPoint sizes a line from the font's Windows metrics, and Cambria Math's are 5.6 em tall (Arial 1.1 em), so a percentage line spacing pushes any line with a Cambria Math run far down its box. Quick Look does not show this. Every label here gets an exact spacing in points (`exact()` in `build_slides.py`).

`numbers.json` → `headline` holds what the main slide quotes, for other slides: one 41-tilt series of an 800 nm field at ±60° on a 200 nm lamella, 13.9 L40S GPU hours at 0.98 Å pixels (26 GB, 20 and 7 Å bands only) or 101 GPU hours at 0.244 Å (416 GB: 10 L40S or tiles of the field). The slides call these 1 Å and 0.25 Å pixels (`slide_label`). No Mac times (v07: HPC only). `L_ice_14mrad_20eV` is ice in this model at 14 mrad and Rice's 20 eV slit (344 nm against the measured 322 nm; 325 to 362 nm for L_in = 435 ± 30 nm), from `talk/physics_ladder/aperture_loss_vs_angle.py` (L_out 1639 nm at 14 mrad, 0.94 g/cm³, scene water S(q)).

v07 (Colin: slide 7 too busy): two top lines, the drawing with plain-number labels, a three-row table (atoms, 1 Å and 0.25 Å hours) under one caption line, one take-home. The equations for X, Y, D and R are in the notes.

Layout (v07, PowerPoint for Mac): content ends above 6.12 in; one take-home line at 6.24 in, 0.56 in tall (bottom 6.80 in), clear of the Stanford logo at 6.97 in. `build_slides.py` asserts this on every build (`take_home()`, `CONTENT_BOTTOM`).
