# Run plan: protein slides

> **Done (14 Dec, 05:30).** All three jobs finished on 13 December (`protein_orient_20S` 22:13, `protein_orient_ribo` 22:38, `protein_ribo_px025` 22:38, exit 0) and were copied to `~/data/icecore/talk/protein/mallard/`. Results are in `README.md`; `fig_stamp.py` now plots the 200 directions.

> **v04 (14 Dec).** The deck now uses the shot noise of one tilt, bands at 20, 7 and 3 Å and the 10% / N pass line (`talk/deck/CONVENTIONS.md`); the 4 Å band, counting noise and N_max below are the v03 wording, kept as the record. `orient_sweep.py` on mallard was synced with the new bands and stamps up to 32 before the jobs started. For the full-lamella stamp test, the 3 Å band and an average of 10,000 call for stamps of about 1.3 nm (ribosome), not 5 nm.

Target machine: `mallard.stanford.edu`, one L40S through `$B/submit.sh` (`B=/data/users/cophus/icecore`). Colin released the hold on 13 December; the three jobs below were submitted at 19:54 (mallard time), behind the forward reruns and the water, motion and hero jobs in the one-at-a-time queue. Connection (since the Mac crash on 13 December): `ssh -o ControlPath=$HOME/.ssh/cm-mallard-b -o BatchMode=yes cophus@mallard.stanford.edu '<command>'`, with the same `-e` option for rsync. No GPU work of this topic on the Mac while the forward runs are going. The slides as they stand need none of these jobs; they add an orientation average to the stamp result and check the pixel size of the ribosome box.

## Tested on mallard (13 December, 17:58, through `run.sh`, under a minute each)

- `box_study.py` on the 20S (1024² of 0.25 Å): 15 s wall, mostly scene loading. Every exit wave (all atoms, united atoms, beads, maps, stamps) matches the Mac run to a relative difference of 1e-5 (float32 rounding), and the error powers of united atoms and beads agree to 1e-5.
- `orient_sweep.py`: 4.5 to 5.1 s per orientation for the 20S (1024² of 0.25 Å) and 4.7 to 4.9 s for the ribosome (1024² of 0.5 Å), with a GPU peak of 2.1 GB. Orientation 0 (the scene orientation) reproduces the Mac numbers: one stamp at 2.75e-4 (20S) and 1.12e-3 (ribosome) of the counting noise, with 2 and 6 stamps needed at 4 Å.

## Jobs

Run from `ICE_CWD=$B/repo/talk/protein` after syncing this folder. `--zlp 0.699` is ⟨I_zlp⟩ of the 100 nm lamella from benchmark row (c) on the Mac, so the noise matches the slides.

| Job | Command (arguments to `submit.sh`) | Expected time | GPU memory |
|---|---|---|---|
| `protein_orient_20S` | `protein_orient_20S python orient_sweep.py --target proteasome_20S --box 256 --n 1024 --n-orient 200 --zlp 0.699` | 17 min | 2 GB |
| `protein_orient_ribo` | `protein_orient_ribo python orient_sweep.py --target ribosome_80S --box 512 --n 1024 --n-orient 200 --zlp 0.699` | 17 min | 2.1 GB |
| `protein_ribo_px025` | `protein_ribo_px025 python box_study.py --target ribosome_80S --box 512 --n 2048 --no-reps --stamps 1 2 3 4 5 6 8 10 12 16 --tag _px025` | 1 to 2 min (estimate, 4× the pixels) | about 6 GB (estimate) |

- **Orientation sweeps.** The slide reports one orientation per molecule. In the scene orientation the 20S barrel axis lies almost along the beam, which makes this nearly the thickest case. The sweep gives the distribution of stamps needed over random orientations (orientation 0 is the scene orientation). Outputs: `$B/data/talk/protein/orient_<target>_n1024_L<box>.npz` and `.json`, saved after every orientation.
- **Ribosome at 0.25 Å.** The ribosome box used 0.5 Å pixels to keep the Mac run short. This job repeats it at 0.25 Å, the benchmark pixel size. Output: `box_ribosome_80S_n2048_L512_px025.npz`, then `analyze_box.py box_ribosome_80S_n2048_L512_px025 --t 1000` (a run of a few seconds, which can go through `run.sh`).
- **Sync before:** `rsync -a --exclude __pycache__ -e "ssh -o ControlPath=$HOME/.ssh/cm-mallard-b -o BatchMode=yes" ~/repos/icecore/talk/protein/ cophus@mallard.stanford.edu:/data/users/cophus/icecore/repo/talk/protein/`
- **Copy back:** `rsync -a -e "ssh -o ControlPath=$HOME/.ssh/cm-mallard-b -o BatchMode=yes" cophus@mallard.stanford.edu:/data/users/cophus/icecore/data/talk/protein/ ~/data/icecore/talk/protein/mallard/`

**Inputs on mallard (all present):** `$B/data/forward/scene_snapshots/cell1000_0c86c335` (scene files, templates, frozen scene code) and `$B/repo/forward` (`icefwd`, read-only). Device and data paths come from `run.sh` (`ICEFWD_DEVICE`, `ICECORE_DATA`). Without the Dropbox talk folder, figures go to `$ICECORE_DATA/talk/protein/figs`.

## Benchmark row (a), from the forward session

Row (a), the residue beads, was lost in the Mac crash at slice 1200 of 3200 (`cell1000s_rowa` is an empty folder). The forward session reruns it on mallard as `cell1000m_rowa` and copies the run folder to the Mac, into `~/data/icecore/forward/runs/`; it says when. Nothing needs fetching from mallard for this slide.

When it is there, check that it used the same scene snapshot as the Mac's row (b): `seed1/summary.json` must show `scene_fingerprint.instances_sha1` = `0c86c335693a`, `cellscene.py` = `bdaefc153c88`, `water.py` = `b5f615231a9e`. Then, on the CPU, analysis and figures only:
```bash
cd ~/repos/icecore/talk/protein && PYTHONPATH=~/repos/abTEM:~/repos/abTEM/.venv/lib/python3.12/site-packages ~/repos/tempest/.venv/bin/python check_rows.py --pair cell1000m_rowc cell1000s_rowc --pair cell1000m_rowa cell1000s_rowb
```
```bash
cd ~/repos/icecore/talk/protein && ROWA=cell1000m_rowa ROWB=cell1000s_rowb SKIP_BOX=1 ./make_all.sh
```
`check_rows.py` prints the fingerprints, then the machine difference (first pair) and the bead error (second pair) in the 20 A and 4 A bands, in units of the counting noise of one tilt; it writes `check_rows.json`.
The bead curve in the left panel of the representation figure then changes from an estimate (dashed) to rows (a) minus (b) (solid), and the notes say so.

**Why (a) minus (b) and not (a) minus (c).** Rows (a) and (b) both use continuum water and differ only in the macromolecules (beads against atoms), so their difference is the protein representation error. Row (c) has atomic water as well, so (a) minus (c) mixes in the water representation, which is the water slide's question. The forward session suggests `cell1000m_rowc` as the reference for row (a); that is the right reference for the whole forward model, and it is the source for the mean zero-loss intensity if the Mac's `cell1000s_rowc` is missing. Rows (a) on mallard and (b) on the Mac come from two machines. Earlier row (b) runs on the two agreed to a correlation of 0.99992 (orchestrator's comparison). Checked for row (c) at 20:50: `check_rows.py --pair cell1000m_rowc cell1000s_rowc` gives the same scene fingerprint, a correlation of 1.000000 and a difference of 6e-8 (20 Å band) and 2e-8 (4 Å band) of the counting noise at 100 nm, so the machine difference is negligible. The counting noise now comes from `cell1000m_rowc`, the deck's reference (<I_zlp> = 0.69909 at 100 nm, against 0.69905 from `cell1000s_rowc`).

## Optional: stamps in the full lamella (not run, needs forward code)

**Question.** In the box test each molecule sees a plane wave. In a lamella, the wave that reaches a molecule has already passed through the cell above it, and molecules overlap in projection. Does a stamp model of all macromolecules still match atomic solutes inside a 25 to 800 nm lamella?

**Job.** A new sample row "s" for the benchmark: every macromolecule instance of `cell1000` replaced by K stamps, with K set so that no stamp is thicker than 5 nm (the ribosome limit at 4 Å). Each stamp is the projected potential (and band-limit absorption) of its slab of atoms, applied in the 2.5 Å slice that holds its potential-weighted depth. The water is continuum water as in row (b), so the comparison with row (b) isolates the stamp error.
- Grid: 4096² of 0.2441 Å, 2.5 Å slices, 300 kV, the six nested lamellae, rungs 4 and 5, one seed.
- Compare images of row s against row (b) at every thickness, with `analyze_ladder.py` and the `talk/noise` window spectra on the 20S and ribosome targets.

**Code needed.** A `StampScene` in `forward/icefwd/` that yields slice spectra rather than atoms, since the ladder consumes atoms through `iter_slabs`. This belongs to the forward session; `common.stamps()` here outlines the stamp step.

**Cost (estimate from the orchestrator's mallard timings, 25 nm `cell1000`):** 0.02 s per slice for transmission and propagation, so about 1 to 2 minutes for 3200 slices, plus the continuum-water mask. On the Mac that mask cost about 0.3 s per slice (row b: 1640 s of 2760 s), which would be about 15 minutes if it runs at the same speed on the L40S. Making the stamps takes seconds per thousand instances on the GPU. Memory: the 25 nm run peaked at 5.7 GB, and six nested lamellae should stay well below the 46 GB of one L40S; use the forward session's measured peak for its 800 nm rows once they exist.
