# Proposed interface for atom-level motion in `scene/` and `forward/`

Nothing here has been changed in `scene/` or `forward/`. `talk/motion/frames.py` works with the interfaces as they are, and these are the changes that would make the motion run cleaner and cheaper.

## What a displacement needs

A displacement must be a deterministic function of (atom identity, unmoved position, kind, frame, seed), so that any slab, lamella or chunking gives the same moved atoms. `motion_model.py` uses the unmoved position quantised to 1/64 Å as the identity, which works because the scene yields the same float32 positions on every pass with the same chunk grid.

## Scene (`cellscene.Scene.iter_slabs`)

1. `with_kind=True`: yield a uint8 kind per atom (0 macromolecule, 1 lipid, 2 water, 3 nucleic acid). Today we stream solutes and water as two calls and zip them.
2. `with_ids=True`: yield a stable uint64 id per atom: (instance id, atom index in the template) for solutes, (chunk, molecule index, atom in molecule) for water. With it, the hydrogens of a water molecule can move with their oxygen, and the identity no longer depends on float rounding.
3. `halo=h`: also yield the atoms within h Å above and below the slab, flagged, so a consumer can move atoms across a slab face and re-bin them. Today an atom moved out of its 50 Å slab stays in the nearest slice of that slab.

## Forward (`icefwd.ladder`)

1. `run_states(scene, cfg, states)`: one pass through the scene that carries one multislice wave per state. A state is `(name, displace, phase)`: `displace(pos, Z, kind, ids) -> pos` and an optional phase screen applied at a given z. The static lamella is the state with no displacement. `frames.py:run_frames` is a working version of this for rung 5 only.
2. A defocus offset per state in `images()`, for the uniform z motion of the lamella.
3. A shortcut for smooth motion: the collective term (dome, tilt, drift) moves every atom of one 2.5 Å slice by nearly the same vector across a 100 nm field. It can be applied as a phase ramp on the static slice spectrum, `V(q) exp(-2 pi i q.u(z))`, with no new deposit. Only the random terms need the atoms deposited again. This should be tested against the full deposit.

## Cost

Per frame and state, the deposit, FFTs, transmission and wave step all repeat. The scene stream, the water generation, the potential kernels and the propagator are shared. Numbers are in `RUN_PLAN.md` and `cost_model.json`.
