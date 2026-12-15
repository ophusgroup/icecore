"""Slide tiles: the two errors of continuum water in particle 1, particle 2 and an average of 100 (a sketch).

    /Users/cophus/repos/tempest/.venv/bin/python fig_error_tiles.py

Projected potential of one enolase in 120 A of water at 3 A, the same setup as fig_tiles.py. Not multislice images.
    speckle    continuum minus atomic water; each particle has its own water (a random 120 A slab of one of the
               three water boxes, random shift, flip and quarter turn; waters within 2.15 A of a protein heavy atom removed)
    contrast   the protein against the water around it, times the contrast error at 800 nm (continuum_summary.json,
               47%); the same in every particle
All six tiles have one grey scale. Writes err_speckle_{1,2,avg}.png, err_contrast.png and error_tiles_info.json.
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np
from scipy.spatial import cKDTree

import common as C
from icefwd.potential import WATER_UA, Grid, SliceBuilder

T_SLAB, R_CARVE, N_AVG, N, CROP, RES = 120.0, 2.15, 100, 512, 100.0, 3.0


def main():
    rng = np.random.default_rng(1)
    boxes = [np.load(C.CACHE / "boxes" / f"water_L128_s{s}.npz") for s in (2, 3, 4)]
    L = float(boxes[0]["L"])
    dx = L / N
    t = np.load(C.DATA / "scene" / "templates" / "enolase_dimer.npz")
    pp, pz = t["pos"].astype(np.float64), t["Z"]
    pp = pp - pp.mean(0) + np.array([L / 2, L / 2, T_SLAB / 2])
    heavy = pp[pz > 1]
    tree = cKDTree(heavy)
    species = tuple(sorted({1, 6, 7, 8, 15, 16} | {int(z) for z in np.unique(pz)})) + (WATER_UA,)
    sb = SliceBuilder(Grid(N, L, device="cpu"), 300e3, species=species, bandlimit_absorption=False, inelastic=None)

    def proj(xy, code, w=None):
        return sb.real(sb.spectra(np.asarray(xy, np.float32), np.asarray(code), weights=w)["V"]).cpu().numpy()

    q1 = np.fft.fftfreq(N, d=dx)
    f = np.clip((1 - np.hypot(q1[:, None], q1[None, :]) * RES) / 0.2, 0, 1)
    f = 0.5 - 0.5 * np.cos(np.pi * f)

    def lowpass(v):
        return np.fft.ifft2(np.fft.fft2(v) * f).real

    # continuum water: uniform density wherever the carve allows a water oxygen (as in fig_tiles.py)
    dz = 0.5
    xs, zs = (np.arange(N) + 0.5) * dx, (np.arange(int(T_SLAB / dz)) + 0.5) * dz
    X, Y = np.meshgrid(xs, xs, indexing="ij")
    excl = np.zeros((N, N))
    for z in zs:
        dd, _ = tree.query(np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, z)]), distance_upper_bound=R_CARVE)
        excl += np.isfinite(dd).reshape(X.shape) * dz
    n_w = float(boxes[0]["density_g_cm3"]) / (18.01528 * 1.66053907)
    cont = proj(np.column_stack([X.ravel(), Y.ravel()]), np.full(N * N, WATER_UA),
                w=(n_w * (T_SLAB - excl) * dx * dx).ravel().astype(np.float32))
    Vp = proj(pp[:, :2] % L, pz.astype(np.int64))

    def atomic():
        b = boxes[rng.integers(3)]
        p = b["pos"].astype(np.float64).reshape(-1, 3, 3)                     # molecules, (O, H, H)
        p = p - np.array([0, 0, rng.uniform(0, float(b["thick"]) - T_SLAB)])     # a random 120 A slab of the box
        p = p[(p[:, 0, 2] >= 0) & (p[:, 0, 2] < T_SLAB)]
        p = p + np.append(rng.uniform(0, L, 2), 0)
        p[..., :2] -= L * np.floor(p[:, :1, :2] / L)                          # wrap whole molecules by the oxygen
        if rng.random() < 0.5:
            p[..., 0] = L - p[..., 0]
        for _ in range(rng.integers(4)):
            p = np.stack([p[..., 1], L - p[..., 0], p[..., 2]], -1)
        O = p[:, 0]
        dd, _ = tree.query(O, distance_upper_bound=R_CARVE)
        p = p[~np.isfinite(dd)]
        return proj(p.reshape(-1, 3)[:, :2] % L, np.tile([8, 1, 1], len(p)))

    err = []
    for k in range(N_AVG):
        e = lowpass(cont - atomic())
        err.append(e - e.mean())
    scale = json.loads((C.CACHE / "continuum_summary.json").read_text())["contrast_too_high"]["8000"]
    prot = lowpass(Vp + cont)
    prot = scale * (prot - np.median(prot[:60]))                              # the rows far from the protein are water
    c0, c1 = int((L - CROP) / 2 / dx), int((L + CROP) / 2 / dx)
    tiles = {"speckle_1": err[0], "speckle_2": err[1], "speckle_avg": np.mean(err, 0), "contrast": prot}
    crops = {k: v[c0:c1, c0:c1].T for k, v in tiles.items()}
    vm = float(np.percentile(np.abs(crops["contrast"]), 99.5))
    C.apply()
    for k, im in crops.items():
        fig = plt.figure(figsize=(3, 3))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.imshow(im, cmap="gray", vmin=-vm, vmax=vm, origin="lower", interpolation="lanczos")
        ax.axis("off")
        fig.savefig(C.SLIDES / f"err_{k}.png", dpi=200)
        plt.close(fig)
    info = dict(n_average=N_AVG, contrast_scale=scale, resolution_A=RES, slab_A=T_SLAB, grey_range_VA=vm,
                rms_VA={k: float(v.std()) for k, v in crops.items()})
    (C.SLIDES / "error_tiles_info.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
