"""Three ways to build one slice's elastic potential from isolated neutral atoms (Kirkland factors).

  stamp   2D lookup table: each element's projected potential, band-limited, precomputed as small 2D patches
          on the image grid at 5 x 5 sub-pixel shifts (0.2 pixel). Each atom takes the nearest shift and its
          patch is added into the one slice that holds the atom. No FFT, no integral per atom.
          Patch: +-3 A (25 x 25 pixels at 0.244 A, 7 x 7 at 0.98 A), cosine taper over its outer 30%, and a
          smooth term that restores the part of the integral cut off with the tail, so the mean inner
          potential is right.
  fft     2D projection: atoms as points on the slice grid (cubic B-spline), one FFT per element, times the
          projected scattering factor, summed, one FFT back. This is the benchmark's engine (icefwd
          SliceBuilder) and what abTEM does with projection="infinite" (bilinear points).
  int3d   3D integration: each atom's 3D potential integrated over the part of every slice it reaches, which
          is what abTEM does with projection="finite".
stamp and fft both put the whole atom, projected along the beam, in one slice; only int3d splits it in depth.

This module holds the builders; projection_error.py compares the images, projection_cost.py times them.
"""
from __future__ import annotations

import math

import numpy as np
import torch

from icefwd import physics as ph

SHIFTS = 5
REACH = 3.0             # A, half width of the patch
TAPER = 0.7             # the taper starts at this fraction of the half width


def patches(z, dx, band, reach=REACH, shifts=SHIFTS, fix=True, box=256):
    """(shifts, shifts, P, P) patches of element z in V A. `band(q)`: the grid's band limit.
    Shift (a, b): atom at ((a - 2) / 5, (b - 2) / 5) pixels from the patch's central pixel."""
    R = int(round(reach / dx))
    qx = np.fft.fftfreq(box, dx)
    qy = np.fft.rfftfreq(box, dx)
    q = np.hypot(qx[:, None], qy[None, :])
    v = ph.projected_potential_ft(z, q) * band(q)
    v0 = float(ph.projected_potential_ft(z, np.zeros(1))[0])            # V A^3, the patch integral
    o = np.arange(-R, R + 1)
    out = np.zeros((shifts, shifts, o.size, o.size), np.float64)
    for a in range(shifts):
        for b in range(shifts):
            sx = ((a + 0.5) / shifts - 0.5) * dx
            sy = ((b + 0.5) / shifts - 0.5) * dx
            V = np.fft.irfft2(v * np.exp(-2j * np.pi * (qx[:, None] * sx + qy[None, :] * sy)), s=(box, box)) / dx ** 2
            p = V[np.ix_(o % box, o % box)]
            if fix:
                r = np.hypot(o[:, None] * dx - sx, o[None, :] * dx - sy)
                r0, r1 = TAPER * (R + 0.5) * dx, (R + 0.5) * dx
                w = 0.5 * (1 + np.cos(np.pi * np.clip((r - r0) / (r1 - r0), 0, 1)))
                p = p * w
                p = p + w * (v0 / dx ** 2 - p.sum()) / w.sum() if R else np.full((1, 1), v0 / dx ** 2)
            out[a, b] = p
    return out


class Stamp:
    """The 2D lookup table, with torch index_add_ (runs on cuda, mps and cpu)."""

    def __init__(self, n, dx, elements, band, device, reach=REACH, fix=True):
        self.n, self.dx, self.dev = n, dx, device
        self.R = int(round(reach / dx))
        self.P = 2 * self.R + 1
        self.np_table = np.stack([patches(z, dx, band, reach, fix=fix) for z in elements]).astype(np.float32)
        self.table = torch.as_tensor(self.np_table.reshape(-1, self.P * self.P), device=device)
        self.channel = np.full(256, -1, np.int64)
        for i, z in enumerate(elements):
            self.channel[z] = i
        self.channel[110], self.channel[111] = self.channel[8], self.channel[1]      # icefwd water codes
        self.ch_t = torch.as_tensor(self.channel.astype(np.int32), device=device)
        self.m = n + 2 * self.R                                   # grid with a border, folded back at the end
        o = torch.arange(self.P, dtype=torch.int32, device=device)
        self.off = (o[:, None] * self.m + o[None, :]).reshape(-1)

    def locate(self, xy, Z):
        """Table row and top-left grid index of every atom (on the device)."""
        u = torch.as_tensor(np.asarray(xy, np.float32) * np.float32(1.0 / self.dx), device=self.dev)
        c = self.ch_t[torch.as_tensor(np.asarray(Z, np.int32), device=self.dev)]
        i0 = torch.floor(u + 0.5)
        s = torch.clamp(((u - i0 + 0.5) * SHIFTS).to(torch.int32), 0, SHIFTS - 1)
        i0 = torch.remainder(i0.to(torch.int32), self.n)
        return c * SHIFTS * SHIFTS + s[:, 0] * SHIFTS + s[:, 1], i0[:, 0] * self.m + i0[:, 1]

    def fold(self, g):
        R, n = self.R, self.n
        g = g.view(self.m, self.m)
        g[n:n + R] += g[:R]                                        # wrap the border back (periodic cell)
        g[R:2 * R] += g[n + R:]
        g[:, n:n + R] += g[:, :R]
        g[:, R:2 * R] += g[:, n + R:]
        return g[R:R + n, R:R + n]

    def build(self, xy, Z, chunk=65536):
        row, base = self.locate(xy, Z)
        g = torch.zeros(self.m * self.m, dtype=torch.float32, device=self.dev)
        for a in range(0, row.numel(), chunk):
            idx = (base[a:a + chunk, None] + self.off).reshape(-1)
            g.index_add_(0, idx, self.table.index_select(0, row[a:a + chunk]).reshape(-1))
        return self.fold(g)                                        # V A, projected potential on the grid
