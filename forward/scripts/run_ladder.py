"""Run the forward-model ladder on nested lamellae for one or more water seeds.

    python scripts/run_ladder.py --scene standin --footprint 256 --pixel 0.25 --seeds 0 1
    python scripts/run_ladder.py --scene real --footprint 512 --pixel 0.25 --seeds 0 1

Each seed is one full forward run on one scene state (one frame). Results go to
$ICECORE_DATA/forward/ (default ~/data/icecore/forward/)runs/<tag>/seed<k>/ : lamella accumulators (rungs 1-3),
exit waves (rungs 4-5), timings and a json summary. Images for any optics are formed
afterwards by scripts/analyze_ladder.py.
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
import time
import warnings
from dataclasses import asdict
from pathlib import Path

import numpy as np

from icefwd.ladder import LadderConfig, run_lamellae
from icefwd.potential import InelasticModel
from icefwd.standin import Solute, StandinScene

warnings.filterwarnings("ignore", message="An output with one or more elements was resized")
from icefwd.paths import RUNS


def standin_scene(footprint, seed, include_others=True):
    F = footprint
    sol = [Solute("proteasome_20S", (F / 2, F / 2, 4000.0), 0)]
    if include_others:
        rng = np.random.default_rng(1234)
        names = ["GAPDH_tetramer", "HSP90_dimer", "enolase_dimer", "eEF1A", "LDH_tetramer",
                 "tubulin_dimer", "aldolase_tetramer", "TIM_dimer"]
        # a few other complexes at random depths, overlapping the target in projection
        for i in range(int(round(12 * (F / 256) ** 2))):
            z = 4000.0 + rng.choice([-1, 1]) * rng.uniform(250, 3800)
            sol.append(Solute(names[i % len(names)], (rng.uniform(0, F), rng.uniform(0, F), z), i + 1))
    return StandinScene(footprint=F, z_extent=8000.0, water_seed=seed, solutes=sol)


def real_scene(name, seed, variant="atomic", target="proteasome_20S", root=None):
    """Cell scene for one grid row: 'atomic' (row c), 'target' (row c, target only, for the
    rest-of-cell noise), 'continuum' (row b), 'beads' (row a)."""
    from icefwd.realscene import BeadScene, ContinuumWaterScene, RealScene, TargetOnlyScene

    cls = {"atomic": RealScene, "target": TargetOnlyScene, "continuum": ContinuumWaterScene,
           "beads": BeadScene}[variant]
    return cls(name, water_seed=seed, water_cache=(variant == "atomic"), target=target, root=root)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="standin", help="'standin' or the name of a built cell scene, e.g. cell1000")
    ap.add_argument("--n", type=int, default=None, help="grid size (overrides footprint/pixel)")
    ap.add_argument("--thicknesses", type=float, nargs="+", default=None, help="lamella thicknesses in nm")
    ap.add_argument("--target", default="proteasome_20S", help="reference target for the window metrics")
    ap.add_argument("--scene-root", default=None, help="scene snapshot folder (scripts/snapshot_scene.py)")
    ap.add_argument("--row", default="c", choices=["a", "b", "c"],
                    help="grid row: c atomic water, b continuum water, a residue beads in continuum water")
    ap.add_argument("--footprint", type=float, default=256.0)
    ap.add_argument("--pixel", type=float, default=0.25)
    ap.add_argument("--slice", type=float, default=2.5)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1])
    ap.add_argument("--no-absorption", action="store_true")
    ap.add_argument("--target-only", action="store_true",
                    help="drop all solutes except the reference target (their volume becomes water); "
                         "used to separate the rest-of-cell noise")
    ap.add_argument("--tag", default=None)
    args = ap.parse_args()
    sc0 = None
    if args.scene != "standin":
        sc0 = real_scene(args.scene, args.seeds[0], root=args.scene_root)
        args.footprint = sc0.footprint
    n = args.n or int(round(args.footprint / args.pixel))
    px = args.footprint / n
    tag = args.tag or f"{args.scene}_F{int(args.footprint)}_px{px:.3g}_dz{args.slice}"
    for seed in args.seeds:
        out = RUNS / tag / (f"target_seed{seed}" if args.target_only else f"seed{seed}")
        if (out / "summary.json").exists():
            print("exists:", out)
            continue
        out.mkdir(parents=True, exist_ok=True)
        if args.scene == "standin":
            sc = standin_scene(args.footprint, seed, include_others=not args.target_only)
        else:
            variant = "target" if args.target_only else {"a": "beads", "b": "continuum", "c": "atomic"}[args.row]
            sc = real_scene(args.scene, seed, variant, target=args.target, root=args.scene_root)
        kw = {} if args.thicknesses is None else dict(thicknesses_A=tuple(10.0 * t for t in args.thicknesses))
        cfg = LadderConfig(n=n, extent=args.footprint, slice_A=args.slice,
                           bandlimit_absorption=not args.no_absorption, inelastic=InelasticModel(), **kw)
        print(f"{tag} seed {seed}: n = {n}", flush=True)
        t0 = time.time()
        res = run_lamellae(sc, cfg)
        wall = time.time() - t0
        t1 = time.time()
        np.savez(out / "lamella.npz", **{f"{k}_{i}": v[i].numpy() for k, v in res["lamella"].items()
                                         for i in range(v.shape[0])})
        np.savez(out / "exit_waves.npz", **{f"{v}_{i}": w.numpy() for v, ws in res["exit_waves"].items()
                                            for i, w in enumerate(ws) if w is not None})
        from icefwd import potential as _P
        summary = dict(
            bonding_mode=_P.BONDING_MODE, bonding={str(k): v for k, v in _P.BONDING.items()},
            tag=tag, seed=seed, scene=args.scene, n=n, extent=args.footprint, dx=res["grid"]["dx"],
            slice_A=args.slice, thicknesses=res["thicknesses"], sigma=res["sigma"],
            atoms=res["atoms"], wall_s=wall, save_s=time.time() - t1, timings_s=res["timings"],
            atoms_per_s_potential=res["atoms"] / max(res["timings"].get("potential", 1e-9), 1e-9),
            peak_device_GB=res["peak_device_bytes"] / 1e9,
            peak_rss_GB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9,
            sigma_out=res["sigma_out"], inelastic=res["inelastic"],
            cfg={k: (v if not hasattr(v, "__dict__") else vars(v)) for k, v in asdict(cfg).items()},
            manifest=sc.manifest() if hasattr(sc, "manifest") else None,
            scene_fingerprint=sc.scene_fingerprint() if hasattr(sc, "scene_fingerprint") else None,
            target_only=bool(args.target_only), row=args.row, scene_root=args.scene_root,
            beads=None if not hasattr(sc, "fit_info") else dict(
                exclusion=sc.fit_info, types=sc.groups, counts=sc.bead_counts,
                lipid_beads=sc.LIPID_BEADS, lipid_bead_heavy_atoms=sc.lipid_bead_heavy),
        )
        (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
        print(f"  done: {wall:.0f} s, {res['atoms']:,} atoms, timings {res['timings']}", flush=True)


if __name__ == "__main__":
    main()
