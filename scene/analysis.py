"""Small analysis helpers: g(r), coordination, S(q). Units Angstrom."""
from __future__ import annotations

import numpy as np
from scipy.spatial import cKDTree


def _tile_xy(pos, Lx, Ly, pad):
    """Replicate points within `pad` of the periodic x, y faces (z is open)."""
    p = pos.copy()
    p[:, 0] %= Lx
    p[:, 1] %= Ly
    out = [p]
    for sx in (-1, 0, 1):
        for sy in (-1, 0, 1):
            if sx == 0 and sy == 0:
                continue
            q = p + np.array([sx * Lx, sy * Ly, 0.0])
            m = (q[:, 0] > -pad) & (q[:, 0] < Lx + pad) & (q[:, 1] > -pad) & (q[:, 1] < Ly + pad)
            out.append(q[m])
    return p, np.concatenate(out)


def gr_periodic_xy(pos, Lx, Ly, z0, z1, rmax=10.0, dr=0.05, n_dens=None, pos_b=None):
    """g(r) for centres with z in [z0+rmax, z1-rmax] against all atoms (periodic x, y; open z)."""
    pos = np.asarray(pos, np.float64)
    other = pos if pos_b is None else np.asarray(pos_b, np.float64)
    centres, _ = _tile_xy(pos, Lx, Ly, 0.0)
    m = (centres[:, 2] > z0 + rmax) & (centres[:, 2] < z1 - rmax)
    centres = centres[m]
    _, tiled = _tile_xy(other, Lx, Ly, rmax + 0.1)
    tree = cKDTree(tiled)
    edges = np.arange(0.0, rmax + dr / 2, dr)
    cum = tree.count_neighbors(cKDTree(centres), edges, cumulative=True).astype(np.float64)
    hist = np.diff(cum)
    if pos_b is None:
        hist[0] -= 0  # self pairs are at r = 0 exactly, counted in cum[0]
    r = 0.5 * (edges[1:] + edges[:-1])
    if n_dens is None:
        n_dens = len(other) / (Lx * Ly * (other[:, 2].max() - other[:, 2].min()))
    shell = 4.0 / 3.0 * np.pi * (edges[1:] ** 3 - edges[:-1] ** 3)
    return r, hist / (len(centres) * n_dens * shell)


def coordination(pos, Lx, Ly, rc, return_min=False):
    pos = np.asarray(pos, np.float64)
    p, tiled = _tile_xy(pos, Lx, Ly, rc + 0.1)
    tree = cKDTree(tiled)
    zmid = (p[:, 2] > p[:, 2].min() + rc) & (p[:, 2] < p[:, 2].max() - rc)
    if return_min:
        d, _ = tree.query(p[zmid], k=2)
        return float(d[:, 1].min())
    cnt = tree.query_ball_point(p[zmid], rc, return_length=True) - 1
    return cnt


def sq_from_positions(pos, box, q_max=8.0, z_window=None, n_dens=None):
    """Spherically averaged S(q) of points in an orthorhombic box, via FFT of a gridded density.

    Fully periodic box by default.  With z_window=(z0, z1) the points are taken from that z range, weighted by
    a Hann window along z (x, y stay periodic), and the windowed mean density n_dens is subtracted, which
    removes the finite-thickness artefact down to q ~ 4 pi / (z1 - z0).  Returns q, S.
    """
    pos = np.asarray(pos, np.float64).copy()
    box = np.asarray(box, np.float64).copy()
    if z_window is not None:
        z0, z1 = z_window
        m = (pos[:, 2] >= z0) & (pos[:, 2] < z1)
        pos = pos[m]
        pos[:, 2] -= z0
        box[2] = z1 - z0
        w = np.sin(np.pi * pos[:, 2] / box[2]) ** 2
    else:
        w = np.ones(len(pos))
    grid = np.maximum(8, np.ceil(box * q_max / np.pi * 1.5)).astype(int)
    grid += grid % 2
    f = (pos / box) % 1.0 * grid
    i0 = np.floor(f).astype(int)
    d = f - i0
    rho = np.zeros(grid, np.float64)
    for sx in (0, 1):
        wx = d[:, 0] if sx else 1 - d[:, 0]
        for sy in (0, 1):
            wy = d[:, 1] if sy else 1 - d[:, 1]
            for sz in (0, 1):
                wz = d[:, 2] if sz else 1 - d[:, 2]
                idx = ((i0[:, 0] + sx) % grid[0]) * (grid[1] * grid[2]) + ((i0[:, 1] + sy) % grid[1]) * grid[2] + (i0[:, 2] + sz) % grid[2]
                rho += np.bincount(idx, weights=w * wx * wy * wz, minlength=rho.size).reshape(grid)
    if z_window is not None:
        if n_dens is None:
            n_dens = len(pos) / np.prod(box)
        zc = np.arange(grid[2]) * box[2] / grid[2]
        rho -= n_dens * np.prod(box / grid) * (np.sin(np.pi * zc / box[2]) ** 2)[None, None, :]
    Fk = np.fft.rfftn(rho)
    kx = np.fft.fftfreq(grid[0], d=box[0] / grid[0]) * 2 * np.pi
    ky = np.fft.fftfreq(grid[1], d=box[1] / grid[1]) * 2 * np.pi
    kz = np.fft.rfftfreq(grid[2], d=box[2] / grid[2]) * 2 * np.pi
    KX, KY, KZ = np.meshgrid(kx, ky, kz, indexing="ij")
    win = (np.sinc(KX * box[0] / grid[0] / 2 / np.pi) * np.sinc(KY * box[1] / grid[1] / 2 / np.pi) * np.sinc(KZ * box[2] / grid[2] / 2 / np.pi)) ** 2
    S = np.abs(Fk) ** 2 / np.maximum(win, 1e-3) ** 2 / np.sum(w ** 2)
    q = np.sqrt(KX ** 2 + KY ** 2 + KZ ** 2)
    S.flat[0] = np.nan
    dq = 2 * np.pi / box.min() * 1.5
    edges = np.arange(dq / 2, q_max, dq)
    idx = np.digitize(q.ravel(), edges)
    ok = np.isfinite(S.ravel())
    cnt = np.bincount(idx[ok], minlength=len(edges) + 1)[1:-1]
    tot = np.bincount(idx[ok], weights=S.ravel()[ok], minlength=len(edges) + 1)[1:-1]
    return 0.5 * (edges[1:] + edges[:-1]), tot / np.maximum(cnt, 1)
