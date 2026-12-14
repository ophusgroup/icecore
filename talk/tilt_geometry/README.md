# Tilt geometry slides

Minimum sample geometry for a ±60° tilt series and its cost, for the Biohub talk (Dec 15 2026).

| Script | Output |
|---|---|
| `tilt_numbers.py` (numpy) | `numbers.json`: sizes X, Y, D, margin R, zero-loss, defocus gradient (beam session data), cost scaled from `forward/runs/cell1000m_rowc/cost.json` (L40S) |
| `fig_backup.py` (matplotlib) | `Talks/2026_CZI_cryoET/tilt_geometry/fig_zero_loss.png`, `fig_defocus.png` |
| `build_slides.py vNN` (python-pptx) | `Talks/2026_CZI_cryoET/20261215_CZI_cryoET_tilt_geometry_vNN.pptx` |
| `render.sh deck out` | Quick Look renders |

Cost model: time per slice ∝ pixels (34.6 ms per 4096² slice on the L40S) plus 23 ns per atom (Mac rung 1 deposit); memory scaled from 5.7 GB at 4096². Rotated atoms, box W + 2R wide and (W + 2R) tan θ + t / cos θ deep.
