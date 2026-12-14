"""Slide tiles: projected potential of one protein in 120 A of water, for the three water models.

    /Users/cophus/repos/tempest/.venv/bin/python fig_tiles.py [--protein enolase_dimer] [--device cpu]

Water: the pure water box water_L128_s2.npz (make_water_box.py, the scene's water generator), z from 0 to
120 A. Protein: a scene template (hydrogens included), centred in the slab. Water molecules whose oxygen
is within 2.15 A of a protein heavy atom are removed (the scene's carve rule for proteins).
    explicit      O and H atoms of every water
    united atom   one scatterer per water at its oxygen, v_O(q) + 2 v_H(q) sinc(2 pi q r_OH)
    continuum     uniform water density (0.94 g/cm^3) wherever the carve allows a water oxygen,
                  rasterized on 0.25 A voxels, with the same molecular potential
All three use the forward session's potential engine (icefwd, read-only), 512^2 pixels of 0.25 A.
Writes tile_<model>.png (same grey scale) and tiles_info.json.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
from scipy.spatial import cKDTree

import common as C
from icefwd.potential import WATER_UA, Grid, SliceBuilder
from icefwd import physics as ph

T_SLAB = 120.0
R_CARVE = 2.15


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--protein", default="enolase_dimer")
    ap.add_argument("--box", default=str(C.CACHE / "boxes" / "water_L128_s2.npz"))
    ap.add_argument("--device", default="cpu")
    ap.add_argument("--crop", type=float, default=100.0)
    ap.add_argument("--lowpass", type=float, default=3.0, help="resolution of a cosine low-pass (A); 0 = none")
    a = ap.parse_args()
    box = np.load(a.box)
    L = float(box["L"])
    n = 512
    pos, Z = box["pos"], box["Z"]
    zo = pos[0::3, 2]
    keep = np.repeat(zo < T_SLAB, 3)
    pos, Z = pos[keep], Z[keep]
    t = np.load(C.DATA / "scene" / "templates" / f"{a.protein}.npz")
    pp, pz = t["pos"].astype(np.float64), t["Z"]
    pp = pp - pp.mean(0) + np.array([L / 2, L / 2, T_SLAB / 2])
    heavy = pp[pz > 1]
    tree = cKDTree(heavy[:, :2], boxsize=None)
    # carve waters by oxygen distance to protein heavy atoms (3D)
    t3 = cKDTree(heavy)
    O = pos[0::3].astype(np.float64)
    d, _ = t3.query(O, distance_upper_bound=R_CARVE + 1e-6)
    wkeep = ~np.isfinite(d)
    nO = int(wkeep.sum())
    wk3 = np.repeat(wkeep, 3)
    wpos, wZ = pos[wk3], Z[wk3]
    g = Grid(n, L, device=a.device)
    species = tuple(sorted({1, 6, 7, 8, 15, 16} | {int(z) for z in np.unique(pz)})) + (WATER_UA,)
    sb = SliceBuilder(g, 300e3, species=species, bandlimit_absorption=False, inelastic=None)
    prot_xy, prot_Z = pp[:, :2] % L, pz.astype(np.int64)
    V = {}

    def proj(xy, code, w=None):
        return sb.real(sb.spectra(np.asarray(xy, np.float32), np.asarray(code), weights=w)["V"]).cpu().numpy()

    Vp = proj(prot_xy, prot_Z)
    V["explicit"] = Vp + proj(wpos[:, :2], wZ.astype(np.int64))
    V["united"] = Vp + proj(wpos[0::3, :2], np.full(nO, WATER_UA))
    # continuum: solvent voxels of 0.25 A (x, y) by 0.5 A (z), farther than R_CARVE from every heavy atom
    dx = L / n
    dzv = 0.5
    xs = (np.arange(n) + 0.5) * dx
    zs = (np.arange(int(T_SLAB / dzv)) + 0.5) * dzv
    excl_len = np.zeros((n, n))
    lo = heavy.min(0) - R_CARVE
    hi = heavy.max(0) + R_CARVE
    ix = np.where((xs > lo[0]) & (xs < hi[0]))[0]
    iy = np.where((xs > lo[1]) & (xs < hi[1]))[0]
    iz = np.where((zs > lo[2]) & (zs < hi[2]))[0]
    for k in iz:     # one z plane at a time keeps memory small
        X, Y = np.meshgrid(xs[ix], xs[iy], indexing="ij")
        pts = np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, zs[k])])
        dd, _ = t3.query(pts, distance_upper_bound=R_CARVE)
        excl_len[np.ix_(ix, iy)] += np.isfinite(dd).reshape(X.shape) * dzv
    n_w = float(box["density_g_cm3"]) / (18.01528 * 1.66053907)          # molecules / A^3
    col = n_w * (T_SLAB - excl_len) * dx * dx                             # molecules per pixel column
    XX, YY = np.meshgrid(xs, xs, indexing="ij")
    V["continuum"] = Vp + proj(np.column_stack([XX.ravel(), YY.ravel()]), np.full(n * n, WATER_UA),
                               w=col.ravel().astype(np.float32))
    # low-pass (cosine edge from 0.8/r to 1/r) to the resolution of interest, then crop and save with one grey scale
    if a.lowpass > 0:
        q1 = np.fft.fftfreq(n, d=dx)
        qq = np.sqrt(q1[:, None] ** 2 + q1[None, :] ** 2)
        qc = 1.0 / a.lowpass
        f = np.clip((qc - qq) / (0.2 * qc), 0, 1)
        f = 0.5 - 0.5 * np.cos(np.pi * f)
        V = {k: np.fft.ifft2(np.fft.fft2(v) * f).real for k, v in V.items()}
    c0 = int((L - a.crop) / 2 / dx)
    c1 = c0 + int(a.crop / dx)
    crops = {k: v[c0:c1, c0:c1].T for k, v in V.items()}
    lo_, hi_ = np.percentile(crops["explicit"], [0.5, 99.7])
    import matplotlib.pyplot as plt
    C.apply()
    for k, im in crops.items():
        fig = plt.figure(figsize=(3, 3))
        ax = fig.add_axes([0, 0, 1, 1])
        ax.imshow(im, cmap="gray", vmin=lo_, vmax=hi_, origin="lower", interpolation="lanczos")
        ax.axis("off")
        C.SLIDES.mkdir(parents=True, exist_ok=True)
        fig.savefig(C.SLIDES / f"tile_{k}.png", dpi=200)
        plt.close(fig)
    info = dict(protein=a.protein, lowpass_A=a.lowpass, slab_A=T_SLAB, crop_A=a.crop, pixel_A=dx, waters=nO,
                water_atoms_explicit=int(len(wZ)), scatterers_united=nO, grey_range_VA=[float(lo_), float(hi_)],
                mean_V={k: float(v.mean()) for k, v in V.items()},
                rms_background={k: float(v[:40, :40].std()) for k, v in V.items()})
    (C.SLIDES / "tiles_info.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
