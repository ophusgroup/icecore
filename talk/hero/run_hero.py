"""Hero run: zero-loss multislice exit waves of one scene through nested lamellae, for slide images only.

    python run_hero.py --scene cell2000 --scene-root SNAPSHOT --n 8192 --device cuda --tag cell2000_hero
    python run_hero.py ... --dry-run          # check inputs, print memory and disk estimates, run nothing

Same physics and output format as forward/scripts/run_ladder.py (row c, atomic water), but it propagates only
the waves asked for (default rung 5, `ms_in`) and skips the rung 1-3 accumulators, which the slides do not
need. That saves 8 GB of device memory at 8192^2. Writes <out>/seed<k>/exit_waves.npz and summary.json, so
render_images.py, fig_*.py and make_movie.py work on it unchanged.

Nothing here is tied to a machine: --device (cuda, mps, cpu), --scene-root and --out are arguments, and
$ICECORE_DATA sets the default data root. The forward package (icefwd) is imported read-only from --forward.
The scene code (cellscene.py, water.py) comes from <scene-root>/code, frozen by forward/scripts/snapshot_scene.py.
"""
from __future__ import annotations

import argparse
import json
import resource
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
FORWARD = HERE.parents[1] / "forward"


def estimates(n, thicknesses_A, waves, projections, atoms_per_A3=0.1, extent=None, slice_A=2.5):
    """Rough device memory, host memory and output size in GB (complex64 waves)."""
    wave = n * n * 8 / 1e9
    K = len(thicknesses_A)
    dev = 8.7 * (n / 8192) ** 2 + (K - 1) * wave * len(waves)    # one-wave slice cost measured at 8192^2: 8.7 GB
    if projections:
        dev += 5 * K * n * (n // 2 + 1) * 8 / 1e9
    host = K * wave * len(waves) + 12 * (n / 4096) ** 2           # exit waves + measured 12 GB RSS at 4096^2
    disk = K * wave * len(waves)
    out = dict(device_GB=round(dev, 1), host_GB=round(host, 1), exit_waves_GB=round(disk, 1),
               images_GB=round(K * n * n * 4 / 1e9, 1))
    if extent:
        out["atoms_estimate"] = f"{atoms_per_A3 * extent * extent * max(thicknesses_A):.2e}"
        out["wave_steps"] = int(sum(thicknesses_A) / slice_A) * len(waves)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene", default="cell2000")
    ap.add_argument("--scene-root", required=True, help="scene snapshot folder (forward/scripts/snapshot_scene.py)")
    ap.add_argument("--n", type=int, default=8192)
    ap.add_argument("--slice", type=float, default=2.5)
    ap.add_argument("--thicknesses", type=float, nargs="+", default=[25, 50, 100, 200, 400, 800],
                    help="lamella thicknesses in nm, nested about the mid-plane (half-thickness a multiple of the slice)")
    ap.add_argument("--seed", type=int, default=1, help="water seed (the benchmark uses 1)")
    ap.add_argument("--waves", nargs="+", default=["ms_in"], choices=["ms", "ms_in"],
                    help="ms_in = rung 5 (zero-loss, the reference); ms = rung 4")
    ap.add_argument("--projections", action="store_true", help="also accumulate rungs 1-3 (8 GB more at 8192^2)")
    ap.add_argument("--target", default="proteasome_20S")
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--tag", default=None)
    ap.add_argument("--out", default=None, help="run folder (default $ICECORE_DATA/forward/runs/<tag>)")
    ap.add_argument("--forward", default=str(FORWARD), help="path of the forward/ folder (icefwd)")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    root = Path(args.scene_root).expanduser()
    th = [10.0 * t for t in args.thicknesses]
    for t in th:
        if abs(t / 2 / args.slice - round(t / 2 / args.slice)) > 1e-6:
            sys.exit(f"half-thickness {t / 2} A is not a multiple of the {args.slice} A slice")
    need = [root / "scenes" / args.scene / "manifest.json", root / "scenes" / args.scene / "instances.npz",
            root / "code" / "cellscene.py", root / "code" / "water.py", root / "templates"]
    missing = [str(p) for p in need if not p.exists()]
    man = json.loads(need[0].read_text()) if need[0].exists() else {}
    extent = man.get("config", {}).get("Lx") or man.get("config", {}).get("footprint")
    print("inputs:", "all present" if not missing else f"MISSING {missing}")
    print("estimates:", estimates(args.n, th, args.waves, args.projections, extent=extent))
    if args.dry_run or missing:
        return

    sys.path.insert(0, args.forward)
    sys.path.insert(0, str(Path(args.forward) / "scripts"))
    from icefwd.ladder import LadderConfig, run_lamellae
    from icefwd.paths import RUNS
    from icefwd.potential import InelasticModel
    from run_ladder import real_scene

    sc = real_scene(args.scene, args.seed, "atomic", target=args.target, root=str(root))
    tag = args.tag or f"{args.scene}_hero_n{args.n}"
    out = (Path(args.out).expanduser() if args.out else RUNS / tag) / f"seed{args.seed}"
    if (out / "summary.json").exists():
        sys.exit(f"exists: {out}")
    out.mkdir(parents=True, exist_ok=True)
    cfg = LadderConfig(n=args.n, extent=sc.footprint, slice_A=args.slice, thicknesses_A=tuple(th),
                       inelastic=InelasticModel(), waves=tuple(args.waves), projections=args.projections,
                       device=args.device)
    print(f"{tag} seed {args.seed}: n = {args.n}, pixel {sc.footprint / args.n:.4f} A, device {args.device}", flush=True)
    t0 = time.time()
    res = run_lamellae(sc, cfg)
    wall = time.time() - t0
    np.savez(out / "exit_waves.npz", **{f"{v}_{i}": w.numpy() for v, ws in res["exit_waves"].items()
                                        for i, w in enumerate(ws) if w is not None})
    if args.projections:
        np.savez(out / "lamella.npz", **{f"{k}_{i}": v[i].numpy() for k, v in res["lamella"].items()
                                         for i in range(v.shape[0])})
    summary = dict(
        tag=tag, seed=args.seed, scene=args.scene, n=args.n, extent=sc.footprint, dx=res["grid"]["dx"],
        slice_A=args.slice, thicknesses=res["thicknesses"], sigma=res["sigma"], atoms=res["atoms"], wall_s=wall,
        timings_s=res["timings"], peak_device_GB=res["peak_device_bytes"] / 1e9,
        peak_rss_GB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / (1e9 if sys.platform == "darwin" else 1e6),
        sigma_out=res["sigma_out"], inelastic=res["inelastic"],
        cfg={k: (v if not hasattr(v, "__dict__") else vars(v)) for k, v in asdict(cfg).items()},
        manifest=sc.manifest() if hasattr(sc, "manifest") else None,
        scene_fingerprint=sc.scene_fingerprint() if hasattr(sc, "scene_fingerprint") else None,
        target_only=False, row="c", scene_root=str(root), made_by="talk/hero/run_hero.py")
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(f"done: {wall:.0f} s, {res['atoms']:,} atoms, timings {res['timings']}", flush=True)


if __name__ == "__main__":
    main()
