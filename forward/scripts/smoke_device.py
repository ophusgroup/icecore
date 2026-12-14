"""Smoke test for a new machine: the same small multislice on the GPU and on the CPU.

    python scripts/smoke_device.py                 # default device: $ICEFWD_DEVICE, else cuda, mps, cpu
    ICEFWD_DEVICE=cuda:1 python scripts/smoke_device.py

A 48 A box of water around a protein fragment, 40 A thick, 512^2 pixels of 0.094 A, 2.5 A slices,
band-limit absorption on, run once on the default device and once on the CPU. Both runs are float32
(complex64), so they should agree to about 1e-5; the test fails above 1e-4. It also prints the time of
each run. Takes well under a minute. Run `pytest tests -q` as well: the golden tests check the physics
against abTEM on the CPU.
"""
from __future__ import annotations

import time

import numpy as np
import torch

from icefwd.ladder import LadderConfig, images, run_lamellae
from icefwd.optics import Optics
from icefwd.potential import default_device
from icefwd.standin import ArrayScene, load_template, water_block


def box(L=48.0, H=40.0):
    pos = water_block(L, H, 0.94, ("smoke", 0))
    Z = np.tile([8, 1, 1], len(pos) // 3)
    p, z = load_template("ubiquitin")
    p = p - p.mean(0) + [L / 2, L / 2, H / 2]
    pos = np.concatenate([pos, p])
    pos[:, :2] %= L
    pos[:, 2] = np.clip(pos[:, 2], 0.0, H - 1e-3) + 4000.0 - H / 2
    return pos, np.concatenate([Z, z]).astype(np.uint8)


def run(device, pos, Z, L, H):
    cfg = LadderConfig(n=512, extent=L, thicknesses_A=(H,), slice_A=2.5, z_mid=4000.0, inelastic=None,
                       species=tuple(np.unique(Z)), slab_A=10.0, device=device)
    t0 = time.perf_counter()
    res = run_lamellae(ArrayScene(pos, Z, L), cfg, progress=False)
    im = images(res, Optics(), device=device, rungs=(1, 4))
    psi = res["exit_waves"]["ms"][0].cpu().numpy()
    return psi, {k: v.cpu().numpy() for k, v in im.items()}, time.perf_counter() - t0


def main():
    L, H = 48.0, 40.0
    pos, Z = box(L, H)
    dev = default_device()
    print(f"torch {torch.__version__}, default device {dev}, {len(Z)} atoms")
    psi_d, im_d, t_d = run(dev, pos, Z, L, H)
    psi_c, im_c, t_c = run("cpu", pos, Z, L, H)
    d_psi = float(np.max(np.abs(psi_d - psi_c)))
    d_im = max(float(np.max(np.abs(im_d[k] - im_c[k]))) for k in im_c)
    print(f"{dev}: {t_d:.2f} s   cpu: {t_c:.2f} s")
    print(f"max |exit wave difference| {d_psi:.1e}, max |image difference| {d_im:.1e}")
    print(f"mean exit-wave intensity {np.mean(np.abs(psi_d) ** 2):.5f} (just below 1)")
    ok = d_psi < 1e-4 and d_im < 1e-4
    print("PASS" if ok else "FAIL")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
