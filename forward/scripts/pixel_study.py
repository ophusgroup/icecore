"""Pixel size and high-angle scattering: how coarse can the grid be?

A 64 x 64 A column of stand-in water (0.94 g/cm3) with one ubiquitin on the mid-plane is
imaged as nested lamellae (25 to 800 nm) by multislice at pixel sizes 0.05 to 0.5 A,
with and without the band-limit absorptive term. The wave inside a 10 mrad objective
aperture lives on the same reciprocal grid (dq = 1/64 A^-1) at every pixel size, so
waves are compared coefficient by coefficient. abTEM at the finest pixel is the
independent reference.

Outputs: $ICECORE_DATA/forward/ (default ~/data/icecore/forward/)runs/pixel_study/*.npz, then figures by
scripts/fig_pixel_study.py.
"""
from __future__ import annotations

import argparse
import json
import time
import warnings
from pathlib import Path

import numpy as np

from icefwd import physics as ph
from icefwd.ladder import LadderConfig, run_lamellae
from icefwd.standin import Solute, StandinScene

warnings.filterwarnings("ignore", message="An output with one or more elements was resized")

from icefwd.paths import RUNS

OUT = RUNS / "pixel_study"
L = 64.0
E = 300e3
THICK = (250.0, 500.0, 1000.0, 2000.0, 4000.0, 8000.0)
Q_KEEP = 0.75          # 1/A: keep wave coefficients up to here (aperture is 0.51)


def scene(seed=0):
    return StandinScene(footprint=L, z_extent=8000.0, water_seed=seed,
                        solutes=[Solute("ubiquitin", (L / 2, L / 2, 4000.0))])


def keep_index(n):
    k = np.fft.fftfreq(n, d=L / n)
    kk = np.sqrt(k[:, None] ** 2 + k[None, :] ** 2)
    m = kk <= Q_KEEP
    ix, iy = np.nonzero(m)
    # integer reciprocal indices, identical for every n
    return m, np.round(k[ix] * L).astype(int), np.round(k[iy] * L).astype(int)


def coeffs(psi: np.ndarray):
    n = psi.shape[0]
    m, hx, hy = keep_index(n)
    c = np.fft.fft2(psi)[m] / n ** 2
    order = np.lexsort((hy, hx))
    return c[order], hx[order], hy[order]


def run_engine(dx, absorption, seed=0, dz=2.5):
    n = int(round(L / dx))
    cfg = LadderConfig(n=n, extent=L, thicknesses_A=THICK, slice_A=dz, inelastic=None,
                       bandlimit_absorption=absorption, species=(1, 6, 7, 8, 16))
    t0 = time.time()
    res = run_lamellae(scene(seed), cfg, progress=False)
    wall = time.time() - t0
    out = {}
    for k, t in enumerate(res["thicknesses"]):
        c, hx, hy = coeffs(res["exit_waves"]["ms"][k].numpy())
        out[f"c_{int(t)}"] = c
    return out, hx, hy, wall, res["timings"]


def lamella_atoms(sc, t):
    pos, Z = [], []
    for p, z in sc.iter_slabs(4000.0 - t / 2, 4000.0 + t / 2, 100.0):
        pos.append(p)
        Z.append(z)
    return np.concatenate(pos).astype(np.float64), np.concatenate(Z)


def run_abtem(dx, seed=0, dz=2.5):
    import abtem
    from ase import Atoms
    abtem.config.set({"precision": "float32", "device": "cpu"})
    n = int(round(L / dx))
    sc = scene(seed)
    out = {}
    t0 = time.time()
    for t in THICK:
        pos, Z = lamella_atoms(sc, t)
        pos[:, 2] -= 4000.0 - t / 2
        atoms = Atoms(numbers=Z, positions=pos, cell=[L, L, t], pbc=True)
        pot = abtem.Potential(atoms, gpts=n, parametrization="kirkland", projection="infinite",
                              slice_thickness=[dz] * int(round(t / dz)))
        psi = np.asarray(abtem.PlaneWave(energy=E).multislice(pot).compute().array)
        c, hx, hy = coeffs(psi)
        out[f"c_{int(t)}"] = c
        print(f"    abTEM dx={dx} t={t:.0f}: {time.time() - t0:.0f} s", flush=True)
    return out, hx, hy, time.time() - t0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dx", type=float, nargs="*",
                    default=[0.05, 0.0625, 0.1, 0.125, 0.16, 0.2, 0.25, 0.32, 0.4, 0.5])
    ap.add_argument("--abtem", type=float, nargs="*", default=[0.05, 0.25])
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--dz", type=float, default=2.5)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    meta = {"L": L, "thicknesses": THICK, "energy": E, "seed": args.seed, "dz": args.dz,
            "wavelength": ph.wavelength(E)}
    for dx in args.dx:
        for absorption in (False, True):
            f = OUT / f"engine_dx{dx:.4f}_abs{int(absorption)}_seed{args.seed}_dz{args.dz}.npz"
            if f.exists():
                continue
            out, hx, hy, wall, timings = run_engine(dx, absorption, args.seed, args.dz)
            np.savez(f, hx=hx, hy=hy, wall=wall, timings=json.dumps(timings), meta=json.dumps(meta), **out)
            print(f"engine dx={dx} absorption={absorption}: {wall:.1f} s", flush=True)
    for dx in args.abtem:
        f = OUT / f"abtem_dx{dx:.4f}_seed{args.seed}_dz{args.dz}.npz"
        if f.exists():
            continue
        out, hx, hy, wall = run_abtem(dx, args.seed, args.dz)
        np.savez(f, hx=hx, hy=hy, wall=wall, meta=json.dumps(meta), **out)
        print(f"abTEM dx={dx}: {wall:.1f} s", flush=True)


if __name__ == "__main__":
    main()
