"""Checks of the displacement model (seconds on a CPU).

    python test_motion.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from motion_model import (GG_A, GG_B, GG_C, SOLUTE, WATER, Collective, MotionModel, Random,  # noqa: E402
                          atom_keys, critical_exposure, frame_doses, gg_envelope, linnik_jump)


def check(name, ok, detail=""):
    print(f"{'PASS' if ok else 'FAIL'}  {name}  {detail}")
    return ok


def main():
    rng = np.random.default_rng(0)
    n = 200_000
    pos = rng.uniform([0, 0, 3900], [1000, 1000, 4100], size=(n, 3)).astype(np.float32)
    kind = np.where(rng.random(n) < 0.3, SOLUTE, WATER).astype(np.uint8)
    doses = frame_doses(3.0, 6, dose_before=0.0)
    ok = True

    # 1. determinism and independence of chunking
    m = MotionModel(doses, seed=3, solute=Random("gg"), water=Random("gauss", 0.5),
                    collective=Collective(tilt_x_mrad=2.0, curvature_per_um=0.5, drift_x_A=5.0))
    a = [p for _, p in m.frames(pos, kind)]
    perm = rng.permutation(n)
    b = [p for _, p in m.frames(pos[perm], kind[perm])]
    same = all(np.array_equal(x[perm], y) for x, y in zip(a, b))
    ok &= check("same atom, same frame, any order or chunk -> same position", same)
    m2 = MotionModel(doses, seed=4, solute=Random("gg"), water=Random("gauss", 0.5))
    c = [p for _, p in m2.frames(pos, kind)]
    ok &= check("another seed -> other positions", not np.array_equal(a[-1], c[-1]))
    keys = atom_keys(pos, kind, 3)
    ok &= check("atom keys unique", len(np.unique(keys)) == n)

    # 2. gaussian walk variance = s * N per axis
    s = 0.5
    mw = MotionModel(doses, seed=1, water=Random("gauss", s))
    last = None
    for _, p in mw.frames(pos, kind):
        last = p
    u = (last - pos)[kind == WATER].astype(np.float64)
    var = u.var(0)
    ok &= check("gauss walk variance per axis", np.allclose(var, s * doses[-1], rtol=0.03),
                f"{var.round(3)} vs {s * doses[-1]:.3f}")

    # 3. jump process reproduces the Grant-Grigorieff envelope: <cos(2 pi k.u)> = exp(-N / 2 Ne(k))
    alpha, k0 = -GG_B, (GG_A / GG_C) ** (1 / -GG_B)
    key = atom_keys(pos, np.zeros(n, np.uint8), 7)
    J = linnik_jump(key, 11, alpha, k0)
    ks = np.array([0.02, 0.05, 0.1, 0.2, 0.3, 0.5])
    e = rng.normal(size=3)
    e /= np.linalg.norm(e)
    phi = np.array([np.cos(2 * math.pi * k * (J @ e)).mean() for k in ks])
    want = 1.0 / (1.0 + (ks / k0) ** alpha)
    ok &= check("Linnik jump characteristic function", np.allclose(phi, want, atol=0.01),
                f"max diff {np.abs(phi - want).max():.4f}")
    Nbig = 12.0
    mg = MotionModel(frame_doses(Nbig, 24), seed=2, solute=Random("gg"))
    sol = kind == SOLUTE
    for _, p in mg.frames(pos[sol], kind[sol]):
        last = p
    u = (last - pos[sol]).astype(np.float64)
    phi = np.array([np.cos(2 * math.pi * k * (u @ e)).mean() for k in ks])
    want = gg_envelope(ks, mg.doses[-1])
    ok &= check("jump walk mean amplitude = GG envelope", np.allclose(phi, want, atol=0.015),
                f"N = {mg.doses[-1]:.2f}: {phi.round(3)} vs {want.round(3)}")
    med = np.median(np.linalg.norm(J, axis=1))
    print(f"      one jump: median length {med:.2f} A, rate {1 / (2 * GG_C):.3f} per e/A^2, k0 = {k0:.3f} 1/A, "
          f"Ne(1/20) = {critical_exposure(0.05):.1f}, Ne(1/4) = {critical_exposure(0.25):.2f} e/A^2")

    # 4. bending: mid-plane does not move in plane, faces shear in opposite directions
    mb = MotionModel([3.0], collective=Collective(tilt_x_mrad=1.0, burst_dose=0, total_dose=3.0))
    pts = np.array([[500, 500, 4000], [500, 500, 3500], [500, 500, 4500], [600, 500, 4000]], np.float32)
    u = mb.collective_displacement(pts.astype(np.float64), 3.0)
    ok &= check("plate tilt: mid-plane fixed, faces +-t/2 * dtheta",
                np.allclose(u[:3, 0], [0, 0.5, -0.5], atol=1e-6) and abs(u[3, 2] - 0.1) < 1e-6,
                f"u_x = {u[:3, 0].round(3)}, u_z(x+100) = {u[3, 2]:.3f}")
    print("ALL PASS" if ok else "SOME FAILED")
    return 0 if ok else 1


if __name__ == "__main__" and "--numba" not in sys.argv:
    sys.exit(main())


def check_numba():
    import time
    from motion_model import _nb, random_walk
    if _nb is None:
        print("SKIP  numba not available")
        return True
    rng = np.random.default_rng(1)
    n = 100_000
    pos = rng.uniform([0, 0, 3900], [1000, 1000, 4100], size=(n, 3)).astype(np.float32)
    kind = np.where(rng.random(n) < 0.3, SOLUTE, WATER).astype(np.uint8)
    m = MotionModel(frame_doses(3.0, 6, 1.0), seed=5, solute=Random("gg"), water=Random("gauss", 0.7),
                    dose_before=1.0)
    ref = [p for _, p in m.frames(pos, kind)]
    walk = random_walk(m, pos, kind)
    t0 = time.perf_counter()
    walk = random_walk(m, pos, kind)
    dt = time.perf_counter() - t0
    err = max(np.abs((pos + walk[f] + m.collective_displacement(pos.astype(np.float64), N - 1.0)).astype(np.float32)
                     - ref[f]).max() for f, N in enumerate(m.doses))
    return check("numba walk = numpy walk", err < 1e-3, f"max diff {err:.2e} A, {dt / n / len(m.doses) * 1e9:.0f} ns per atom-frame")


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "--numba":
    sys.exit(0 if check_numba() else 1)
