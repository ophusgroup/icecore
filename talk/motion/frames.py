"""Dose-fractionated forward model: one exit wave per frame from moved atoms, in one pass through the scene.

    python frames.py --scene tiny  --device cpu  --out <dir>          # test box, under a minute on a laptop CPU
    python frames.py --scene cell1000 --scene-root <snapshot> --device cuda --n 4096 --extent 1000 \
                     --thickness 1000 --frames 8 --dose-per-tilt 3 --dose-before 0 --motion all --out <dir>

The scene is streamed once. For each slab, the unmoved atoms are displaced for every frame
(motion_model.MotionModel.frames), and each frame's slices are built and applied to that frame's own
multislice wave. A static wave (unmoved atoms) is carried along as the image-level reference. What is
reused between frames: the scene stream (atoms and water generated once), the slice binning of the
static atoms, the propagator and the potential kernels. What is not: the deposit and FFTs of every
slice (the potential build), the transmission function and the wave step, so the cost is about
(frames + 1) times one static run of the same lamella, plus the scene stream once.

Multislice is rung 5 of the forward ladder (2.5 A slices, band-limit absorptive term, zero-loss
inelastic attenuation), imported read-only from ../../forward (icefwd). Charging adds a phase at the
mid-plane slice (charging.py). Atoms whose moved z leaves their slab are kept in the nearest slice of
that slab (the slab is 50 A, the random motion a few A).

Outputs in --out: frames.npz (exit waves, static exit wave, doses, defocus changes, model parameters)
and summary.json (timings, atom count, grid, device).
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import time
from dataclasses import asdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
sys.path.insert(0, str(REPO / "forward"))
sys.path.insert(0, str(HERE))

import torch                                                      # noqa: E402

from icefwd import physics as ph                                  # noqa: E402
from icefwd.potential import Grid, InelasticModel, SliceBuilder, sync  # noqa: E402

import charging                                                   # noqa: E402
from motion_model import SOLUTE, WATER, Collective, MotionModel, Random, frame_doses  # noqa: E402

Z_MID = 4000.0
SPECIES = (1, 6, 7, 8, 11, 12, 15, 16, 17, 19, 20, 25, 26, 30)


# ----------------------------------------------------------------------------- scenes with atom kinds
class KindedCellScene:
    """cellscene.Scene with solutes and water streamed separately so each atom carries its kind."""

    def __init__(self, name, scene_root=None, water_seed=1, water_cache=True):
        code = Path(scene_root) / "code" if scene_root else None
        where = code if code is not None and (code / "cellscene.py").exists() else REPO / "scene"
        sys.path.insert(0, str(where))
        import cellscene                                             # noqa: E402
        if scene_root:
            cellscene.DATA = Path(scene_root)
        self.sc = cellscene.Scene.load(name, water_cache=water_cache)
        self.water_seed = water_seed
        self.extent = float(self.sc.Lx)

    def iter_slabs(self, z0, z1, slab_A):
        sol = self.sc.iter_slabs(z0, z1, slab_A, water=False)
        wat = self.sc.iter_slabs(z0, z1, slab_A, solutes=False, water_seed=self.water_seed)
        top = np.nextafter(np.float32(z1), np.float32(-np.inf))
        for (a0, a1, ps, Zs), (b0, b1, pw, Zw) in zip(sol, wat):
            assert abs(a0 - b0) < 1e-6 and abs(a1 - b1) < 1e-6
            pos = np.concatenate([ps, pw])
            pos[:, 2] = np.clip(pos[:, 2], np.float32(z0), top)
            kind = np.concatenate([np.full(len(Zs), SOLUTE, np.uint8), np.full(len(Zw), WATER, np.uint8)])
            yield pos, np.concatenate([Zs, Zw]), kind


class KindedStandin:
    """Test box: one protein from the scene templates in stand-in water (icefwd.standin)."""

    def __init__(self, footprint=64.0, protein="calmodulin", water_seed=0):
        from icefwd.standin import Solute, StandinScene
        sol = [Solute(protein, (footprint / 2, footprint / 2, Z_MID), 1)]
        kw = dict(footprint=footprint, water_seed=water_seed, solutes=sol, block_height=50.0, library_size=2)
        self.s = StandinScene(include_water=False, **kw)
        self.w = StandinScene(include_solutes=False, **kw)
        self.extent = footprint

    def iter_slabs(self, z0, z1, slab_A):
        for (ps, Zs), (pw, Zw) in zip(self.s.iter_slabs(z0, z1, slab_A), self.w.iter_slabs(z0, z1, slab_A)):
            kind = np.concatenate([np.full(len(Zs), SOLUTE, np.uint8), np.full(len(Zw), WATER, np.uint8)])
            yield np.concatenate([ps, pw]), np.concatenate([Zs, Zw]), kind


# ----------------------------------------------------------------------------- frame loop
def run_frames(scene, models: dict, n, extent, thickness, slice_A=2.5, slab_A=50.0,
               device="cpu", charges: dict | None = None, energy_ev=300e3, progress=True):
    """Exit waves (complex64, n x n, unit incident wave) of the static lamella and of every frame of
    every motion model, from one pass through the scene.

    models: {name: MotionModel}. charges: {name: list of projected charge densities per frame (e/A^2)}
    for a uniformly charged disk larger than the field and centred on it, applied as a phase at the
    mid-plane slice."""
    grid = Grid(n, extent, device=device)
    sb = SliceBuilder(grid, energy_ev, SPECIES, True, InelasticModel())
    lam = ph.wavelength(energy_ev)
    dz = slice_A
    z_top = Z_MID - thickness / 2.0
    n_slices = int(round(thickness / dz))
    s_mid = int(round((Z_MID - z_top) / dz))          # charging phase applied before this slice
    prop = grid.tensor(np.exp(-1j * math.pi * lam * grid.q_full ** 2 * dz) * grid.antialias(grid.q_full),
                       dtype=torch.complex64)
    charges = charges or {}
    new = lambda: torch.ones((n, n), dtype=torch.complex64, device=device)   # noqa: E731
    psi = {"static": [new()]}
    phase_c = {}
    for name, m in models.items():
        psi[name] = [new() for _ in m.doses]
        if charges.get(name) is not None:
            phase_c[name] = [grid.tensor(np.exp(1j * charging.phase_map(n, extent, c, energy_ev=energy_ev)),
                                         dtype=torch.complex64) for c in charges[name]]
    t = dict(scene=0.0, displace=0.0, potential=0.0, transmission=0.0, multislice=0.0)
    atoms = 0
    s_index = 0
    t_start = time.perf_counter()
    n_in_slab = int(round(slab_A / dz))
    t0 = time.perf_counter()
    for pos, Z, kind in scene.iter_slabs(z_top, z_top + n_slices * dz, slab_A):
        t["scene"] += time.perf_counter() - t0
        atoms += len(Z)
        s_hi = min(s_index + n_in_slab, n_slices) - 1

        def states():
            yield "static", 0, pos
            for name, m in models.items():
                for f, p in m.frames(pos, kind):
                    yield name, f, p

        it = states()
        while True:
            t0 = time.perf_counter()
            try:
                name, j, p = next(it)
            except StopIteration:
                break
            # slice index within the slab as uint8: numpy's stable sort is then a radix sort
            sl = np.floor((p[:, 2] - np.float32(z_top + s_index * dz)) * np.float32(1.0 / dz))
            sl = np.clip(sl, 0, s_hi - s_index).astype(np.uint8)
            order = np.argsort(sl, kind="stable")
            p_s, Z_s = p[order], Z[order]
            bounds = np.concatenate([[0], np.cumsum(np.bincount(sl, minlength=s_hi - s_index + 1))])
            t["displace"] += time.perf_counter() - t0
            w = psi[name]
            for s in range(s_index, s_hi + 1):
                a, b = bounds[s - s_index], bounds[s - s_index + 1]
                t0 = time.perf_counter()
                spec = sb.spectra(p_s[a:b, :2], Z_s[a:b])
                sync(device); t["potential"] += time.perf_counter() - t0
                t0 = time.perf_counter()
                tr = sb.transmission(spec, inelastic=True)
                sync(device); t["transmission"] += time.perf_counter() - t0
                t0 = time.perf_counter()
                if name in phase_c and s == s_mid:
                    w[j] = w[j] * phase_c[name][j]
                w[j] = torch.fft.ifft2(torch.fft.fft2(w[j] * tr) * prop)
                sync(device); t["multislice"] += time.perf_counter() - t0
        s_index += n_in_slab
        if progress:
            print(f"  z = {z_top + s_index * dz:7.1f} A  slices {min(s_index, n_slices)}/{n_slices}  atoms {atoms:,}  "
                  f"{time.perf_counter() - t_start:6.1f} s", flush=True)
        t0 = time.perf_counter()
    waves = {k: torch.stack(v).cpu().numpy() for k, v in psi.items()}
    return dict(waves=waves, timings=t, atoms=atoms, wall=time.perf_counter() - t_start, dx=grid.dx,
                states=sum(len(v) for v in psi.values()))


# ----------------------------------------------------------------------------- presets
def motion_preset(name, doses, seed=1, dose_before=0.0, total=3.0):
    """Motion models for the comparison. Magnitudes and their sources: magnitudes.md.

    damage  proteins jump so that their mean amplitude follows Grant and Grigorieff 2015
    water   water walks 0.37 A^2 per e/A^2 per axis (McMullan et al. 2015; about 1 A^2 in 3D, Naydenova et al. 2020)
    random  damage and water
    bend2, bend10  the plate tilts by 2 or 10 mrad and drifts 10 A, mostly in the first 2 e/A^2 of the tilt
            (estimate from 10-50 A domes over 1 um radius, Naydenova et al. 2020; not measured for lamellae)
    charge  no motion; the charge phase comes from --charge
    all     damage, water, bend10 and the charge phase
    """
    coll = Collective(total_dose=total)
    sol = Random("off")
    wat = Random("off")
    if name in ("damage", "random", "all"):
        sol = Random("gg")
    if name in ("water", "random", "all"):
        wat = Random("gauss", 0.37)
    tilt = {"bend2": 2.0, "bend10": 10.0, "all": 10.0}.get(name)
    if tilt:
        coll = Collective(tilt_x_mrad=tilt, drift_x_A=10.0, burst_dose=2.0, total_dose=total)
    if name not in ("damage", "water", "random", "bend2", "bend10", "charge", "all"):
        raise ValueError(f"unknown motion preset {name}")
    return MotionModel(doses=doses, seed=seed, collective=coll, solute=sol, water=wat, dose_before=dose_before)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--scene", default="tiny", help="'tiny' (test box) or a cellscene name such as cell1000")
    ap.add_argument("--scene-root", default=None, help="scene snapshot folder (forward/scripts/snapshot_scene.py)")
    ap.add_argument("--water-seed", type=int, default=1)
    ap.add_argument("--no-water-cache", action="store_true", help="generate the water without reading or writing the cache")
    ap.add_argument("--device", default="cpu", help="torch device: cpu, cuda, cuda:1, mps")
    ap.add_argument("--n", type=int, default=128)
    ap.add_argument("--extent", type=float, default=None, help="field of view in A (default: scene footprint)")
    ap.add_argument("--thickness", type=float, default=200.0, help="lamella thickness in A about z = 4000")
    ap.add_argument("--frames", type=int, default=4)
    ap.add_argument("--dose-per-tilt", type=float, default=3.0)
    ap.add_argument("--dose-before", type=float, default=0.0, help="dose from earlier tilts (e/A^2)")
    ap.add_argument("--motion", default="all",
                    help="comma-separated presets (damage, water, random, bend2, bend10, charge, all; see motion_preset) "
                         "or JSON files of MotionModel "
                         "fields; all are run in the same pass through the scene")
    ap.add_argument("--charge", type=float, default=9.0e-6,
                    help="net charge (e/A^2), the same in every frame, for the presets charge and all; "
                         "default 9e-6, the lens of f = 60 mm measured by Russo and Henderson 2018")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()

    if args.scene == "tiny":
        scene = KindedStandin()
    else:
        scene = KindedCellScene(args.scene, args.scene_root, args.water_seed, water_cache=not args.no_water_cache)
    extent = args.extent or scene.extent
    doses = frame_doses(args.dose_per_tilt, args.frames, args.dose_before)
    models, charges = {}, {}
    for name in args.motion.split(","):
        if name.endswith(".json"):
            d = json.loads(Path(name).read_text())
            key = Path(name).stem
            models[key] = MotionModel(doses=doses, seed=args.seed, dose_before=args.dose_before,
                                      collective=Collective(**d.get("collective", {})),
                                      solute=Random(**d.get("solute", {})), water=Random(**d.get("water", {})))
            q = d.get("charge_e_per_A2", 0.0)
        else:
            key = name
            models[key] = motion_preset(name, doses, args.seed, args.dose_before, args.dose_per_tilt)
            q = args.charge if name in ("charge", "all") else 0.0
        if q:
            charges[key] = [q for _ in doses]      # saturates within 1e-3 to 1e-1 e/A^2 (Russo and Henderson 2018)
    out = Path(args.out).expanduser()
    out.mkdir(parents=True, exist_ok=True)
    res = run_frames(scene, models, args.n, extent, args.thickness, device=args.device, charges=charges)
    arrays = dict(static=res["waves"]["static"][0], doses=np.array(doses), dx=res["dx"], thickness=args.thickness)
    for k, m in models.items():
        arrays[f"frames_{k}"] = res["waves"][k]
        arrays[f"defocus_change_{k}"] = np.array([m.defocus_change(N - args.dose_before) for N in doses])
        arrays[f"charge_{k}"] = np.array(charges.get(k, [0.0] * len(doses)))
    np.savez(out / "frames.npz", **arrays)
    summary = dict(args=vars(args), models={k: m.as_dict() for k, m in models.items()}, charges=charges,
                   timings_s=res["timings"], atoms=res["atoms"], states=res["states"], wall_s=res["wall"],
                   n=args.n, extent=extent, dx=res["dx"], device=args.device, torch=torch.__version__)
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
    print(json.dumps({k: summary[k] for k in ("timings_s", "atoms", "states", "wall_s")}, indent=1))


if __name__ == "__main__":
    main()
