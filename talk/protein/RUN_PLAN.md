# Run plan: protein slides

Nothing heavy is needed for the two slides as they stand. The box studies (one molecule in a 256 or 512 Å box) run in about 1 minute each on the CPU. This plan lists the one heavier test that would check the stamp idea inside a real lamella, for when Colin decides where heavy runs go.

## Already queued elsewhere

- **Benchmark row (a), residue beads** (forward session, `runs/cell1000s_rowa`). When it finishes, run `SKIP_BOX=1 ./make_all.sh`: the bead curve in the left panel of the representation figure changes from an estimate (dashed) to rows (a) minus (b) (solid). On 13 December at 17:55 it was at slice 980 of 3200, with about 2 to 3 hours left on the loaded Mac.

## Optional: stamps in the full lamella (not run)

**Question.** In the box test each molecule sees a plane wave. In a lamella the wave that reaches a molecule has already passed through the cell above it, and molecules overlap in projection. Does a stamp model of all macromolecules still match atomic solutes inside a 25 to 800 nm lamella?

**Job.** A new sample row "s" for the benchmark: every macromolecule instance of `cell1000` replaced by K stamps, with K set so that no stamp is thicker than 5 nm (the ribosome limit at 4 Å). Each stamp is the projected potential (and band-limit absorption) of its slab of atoms, on the simulation grid, applied in the 2.5 Å slice that holds its potential-weighted depth. The water is continuum water as in row (b), so the comparison with row (b) isolates the stamp error.
- Grid: 4096² of 0.2441 Å, 2.5 Å slices, 300 kV, the six nested lamellae, rungs 4 and 5, one seed.
- Compare: images of row s against row (b) at every thickness, analyzed with `analyze_ladder.py` and `talk/noise` window spectra on the 20S and ribosome targets.

**Code needed.** A `StampScene` in `forward/icefwd/` that yields slice spectra rather than atoms (the ladder now consumes atoms through `iter_slabs`). This belongs to the forward session. An outline of the stamp step is `common.stamps()` here.

**Cost (estimate from measured timings).**
- Stamps: about 13,300 instances. One stamp is a deposit of the instance's atoms into K local projections plus one FFT each; the box study builds all 73 slices of the 20S in 6.5 s on the busy CPU, so all instances are roughly 1 to 2 hours on the CPU, or minutes on a GPU. Store about 2 GB at 1 Å stamp pixels, or about 30 GB at 0.25 Å.
- Lamella run: like row (b), which took 46 minutes of wall time on the M3 Max under load (potential 750 s, continuum water 1640 s, multislice 120 s). Stamps replace the 750 s of atomic potential; the continuum water stays.
- Memory: row (b) peaked at 99 GB of device memory on the M3 Max. A Linux GPU needs 80 GB or more, or fewer lamellae per pass.

**Inputs on the machine that runs it.** The scene snapshot `~/data/icecore/forward/scene_snapshots/cell1000_0c86c335` (scene files, templates, frozen scene code), the repo (`forward/`, `talk/protein/`), and `runs/cell1000s_rowb` for the comparison. Device and data paths are arguments (`--device`, `ICECORE_DATA`, `--scene-root`).
