"""Fast, seeded, seam-free generator for bulk vitreous water.

Method (an approximation in the spirit of tricor / ATOMODE, built to scale to ~1e9 molecules):

1. One oxygen per cell of a global grid, at a uniformly random position inside its cell
   (counter-based hash of the global cell index and the seed).  A fully jittered grid has the
   exact target density in every cell, no Bragg peaks and S(q -> 0) -> 0, so there are no
   long-wavelength density fluctuations, and it is defined everywhere without tiling.
2. A fixed number of damped-dynamics steps under a short-range tetrahedral network potential
   (Stillinger-Weber form with the monatomic-water "mW" parameters of Molinero and Moore 2009,
   sigma rescaled so the network is unstrained at the target density).  All updates are local.
3. A small hashed Gaussian displacement (thermal broadening).
4. Two hydrogens per oxygen, rigid geometry, hashed random orientation.

Seamlessness: z is processed in fixed global chunks; each chunk is relaxed together with a
halo of hashed neighbours and only the molecules whose grid cell belongs to the chunk are
emitted, so every molecule appears exactly once.  x and y are periodic.

Units are Angstrom.
"""
from __future__ import annotations

import math
import os

os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.expanduser(os.environ.get("ICECORE_DATA", "~/data/icecore")), "scene", "numba_cache"))

import numba as nb
import numpy as np

AMU_PER_A3_TO_G_CM3 = 1.66053907
M_H2O = 18.01528

# ---------------------------------------------------------------------------------------------
# counter-based hashing (splitmix64 finaliser); deterministic for any thread schedule
# ---------------------------------------------------------------------------------------------
_C1 = np.uint64(0xBF58476D1CE4E5B9)
_C2 = np.uint64(0x94D049BB133111EB)
_GOLD = np.uint64(0x9E3779B97F4A7C15)


@nb.njit(nb.uint64(nb.uint64), inline="always", cache=True)
def _mix(x):
    x = (x ^ (x >> np.uint64(30))) * _C1
    x = (x ^ (x >> np.uint64(27))) * _C2
    return x ^ (x >> np.uint64(31))


@nb.njit(nb.float64(nb.uint64, nb.uint64, nb.uint64), inline="always", cache=True)
def _u01(seed, idx, stream):
    h = _mix(seed ^ _mix(idx * _GOLD + stream * _C2 + np.uint64(1)))
    return ((h >> np.uint64(11)) + 0.5) * (1.0 / 9007199254740992.0)


# ---------------------------------------------------------------------------------------------
# initial positions
# ---------------------------------------------------------------------------------------------
@nb.njit(parallel=True, cache=True)
def _init_positions(seed, nx, ny, iz0, iz1, ax, ay, az, zoff, kj, shift):
    """Jittered-grid oxygens for global z-cell indices [iz0, iz1). Returns pos (N,3), gid (N,).

    The offset from the cell centre is a sum of kj uniform numbers per axis (width one cell each).  Its
    characteristic function is sinc^kj, which is zero at every reciprocal lattice point of the grid.  With
    kj = 1 that zero is simple and the relaxation brings back about 10 % of the Bragg amplitude of the grid;
    with kj = 4 the zero is of fourth order and about 0.3 % survives (the relaxation turns the lattice-periodic
    pair statistics of the start into a weak density wave).  That remainder has the same phase everywhere, so
    it adds coherently through a thick sample.

    With shift set, every row of the grid is displaced as a whole by a random fraction of a cell along its own
    axis: rows along x by a hash of (iy, iz), rows along y by a hash of (ix, iz), rows along z by a hash of
    (ix, iy).  A row is still an evenly spaced line of sites, so the long-wavelength density fluctuations stay
    suppressed, but the phase of every grid reflection is now random from row to row and nothing adds up.
    """
    nzl = iz1 - iz0
    n = nx * ny * nzl
    pos = np.empty((n, 3), np.float64)
    gid = np.empty(n, np.int64)
    for kz in nb.prange(nzl):
        iz = iz0 + kz
        for iy in range(ny):
            for ix in range(nx):
                m = (kz * ny + iy) * nx + ix
                g = (np.int64(iz) + zoff) * (nx * ny) + iy * nx + ix
                gu = np.uint64(g)
                jx = 0.0
                jy = 0.0
                jz = 0.0
                if shift:
                    izg = np.int64(iz) + zoff
                    jx = _u01(seed, np.uint64(izg * ny + iy), np.uint64(200)) - 0.5
                    jy = _u01(seed, np.uint64(izg * nx + ix), np.uint64(201)) - 0.5
                    jz = _u01(seed, np.uint64(iy * nx + ix), np.uint64(202)) - 0.5
                for q in range(kj):
                    st = np.uint64(0) if q == 0 else np.uint64(100 + 3 * q)
                    jx += _u01(seed, gu, st) - 0.5
                    jy += _u01(seed, gu, st + np.uint64(1)) - 0.5
                    jz += _u01(seed, gu, st + np.uint64(2)) - 0.5
                pos[m, 0] = (ix + 0.5 + jx) * ax
                pos[m, 1] = (iy + 0.5 + jy) * ay
                pos[m, 2] = (iz + 0.5 + jz) * az
                gid[m] = g
    return pos, gid


# ---------------------------------------------------------------------------------------------
# neighbour list (periodic in x, y; open in z)
# ---------------------------------------------------------------------------------------------
@nb.njit(cache=True)
def _bin_atoms(pos, Lx, Ly, zlo, zhi, rc):
    ncx = max(1, int(Lx / rc))
    ncy = max(1, int(Ly / rc))
    ncz = max(1, int((zhi - zlo) / rc))
    cx = Lx / ncx
    cy = Ly / ncy
    cz = (zhi - zlo) / ncz
    n = pos.shape[0]
    cell = np.empty(n, np.int64)
    counts = np.zeros(ncx * ncy * ncz + 1, np.int64)
    for i in range(n):
        ix = int(math.floor(pos[i, 0] / cx)) % ncx
        iy = int(math.floor(pos[i, 1] / cy)) % ncy
        iz = int((pos[i, 2] - zlo) / cz)
        if iz < 0:
            iz = 0
        elif iz >= ncz:
            iz = ncz - 1
        c = (iz * ncy + iy) * ncx + ix
        cell[i] = c
        counts[c + 1] += 1
    start = np.cumsum(counts)
    fill = start[:-1].copy()
    order = np.empty(n, np.int64)
    for i in range(n):
        c = cell[i]
        order[fill[c]] = i
        fill[c] += 1
    return ncx, ncy, ncz, start, order


@nb.njit(parallel=True, cache=True)
def _build_nlist(pos, Lx, Ly, zlo, zhi, rlist, nl, nn, rev):
    """Fill the full neighbour list nl (N, maxn), counts nn, and reverse slots rev (nl[nl[i,a], rev[i,a]] == i).

    Returns the number of atoms whose list overflowed (0 = fine).
    """
    ncx, ncy, ncz, start, order = _bin_atoms(pos, Lx, Ly, zlo, zhi, rlist)
    n = pos.shape[0]
    maxn = nl.shape[1]
    r2 = rlist * rlist
    hx = 0.5 * Lx
    hy = 0.5 * Ly
    for c in nb.prange(ncx * ncy * ncz):
        iz = c // (ncx * ncy)
        iy = (c // ncx) % ncy
        ix = c % ncx
        for a in range(start[c], start[c + 1]):
            i = order[a]
            cnt = 0
            for dz in range(-1, 2):
                jz = iz + dz
                if jz < 0 or jz >= ncz:
                    continue
                for dy in range(-1, 2):
                    if ncy < 3 and dy > ncy - 2:
                        continue
                    jy = (iy + dy) % ncy
                    for dx in range(-1, 2):
                        if ncx < 3 and dx > ncx - 2:
                            continue
                        jx = (ix + dx) % ncx
                        c2 = (jz * ncy + jy) * ncx + jx
                        for b in range(start[c2], start[c2 + 1]):
                            j = order[b]
                            if j == i:
                                continue
                            ddx = pos[j, 0] - pos[i, 0]
                            if ddx > hx:
                                ddx -= Lx
                            elif ddx < -hx:
                                ddx += Lx
                            ddy = pos[j, 1] - pos[i, 1]
                            if ddy > hy:
                                ddy -= Ly
                            elif ddy < -hy:
                                ddy += Ly
                            ddz = pos[j, 2] - pos[i, 2]
                            if ddx * ddx + ddy * ddy + ddz * ddz < r2:
                                if cnt < maxn:
                                    nl[i, cnt] = j
                                cnt += 1
            nn[i] = cnt
    over = 0
    for i in range(n):
        if nn[i] > maxn:
            over += 1
    if over == 0:
        for i in nb.prange(n):
            for a in range(nn[i]):
                j = nl[i, a]
                for b in range(nn[j]):
                    if nl[j, b] == i:
                        rev[i, a] = b
                        break
    return over


# ---------------------------------------------------------------------------------------------
# Stillinger-Weber-type forces in two race-free passes
# ---------------------------------------------------------------------------------------------
SW_A = 7.049556277
SW_B = 0.6022245584
SW_GAMMA = 1.2
SW_LAMBDA = 23.15
SW_COS0 = -1.0 / 3.0
SW_ACUT = 1.8
_MAX3 = 24


_NTAB = 8192


def _make_tables(sigma, r3c, gs3):
    """Tables on a uniform r grid [0, rc2]: pair dphi/dr and the three-body radial factor g(r)."""
    rc2 = SW_ACUT * sigma
    r = np.linspace(0.0, rc2, _NTAB + 1)
    t2 = np.zeros(_NTAB + 2)
    t3 = np.zeros(_NTAB + 2)
    with np.errstate(divide="ignore", invalid="ignore", over="ignore"):
        m = (r > 0.3) & (r < rc2 - 1e-6)
        rr = r[m]
        sr4 = (sigma / rr) ** 4
        t2[:-1][m] = SW_A * np.exp(sigma / (rr - rc2)) * (-4.0 * SW_B * sr4 / rr - (SW_B * sr4 - 1.0) * sigma / (rr - rc2) ** 2)
        m3 = r < r3c - 1e-6
        t3[:-1][m3] = np.exp(gs3 / (r[m3] - r3c))
    return t2, t3, _NTAB / rc2


@nb.njit(parallel=True, fastmath=True, cache=True)
def _sw_pass1(pos, nl, nn, Lx, Ly, sigma, lam, r3c, gs3, r3list, soft, F, fnb, scratch, t2, t3, inv_dr):
    """Pair forces and centre-atom three-body forces on i; forces on the neighbours go to fnb[i, slot].

    Two-body: A (B (s/r)^4 - 1) exp(s/(r - a s)), cut at a s (soft = lower cap on r, for the first steps).
    Three-body: lam (cos - cos0)^2 exp(gs3/(rij - r3c)) exp(gs3/(rik - r3c)), cut at r3c.
    Forces in units of epsilon / Angstrom.  Radial functions come from linear-interpolation tables.
    """
    n = pos.shape[0]
    hx = 0.5 * Lx
    hy = 0.5 * Ly
    rc2 = SW_ACUT * sigma
    rc2sq = (rc2 - 1e-4) ** 2
    for i in nb.prange(n):
        s = scratch[nb.get_thread_id()]
        m = nn[i]
        xi = pos[i, 0]
        yi = pos[i, 1]
        zi = pos[i, 2]
        fx = 0.0
        fy = 0.0
        fz = 0.0
        k3 = 0
        for a in range(m):
            j = nl[i, a]
            fnb[i, a, 0] = 0.0
            fnb[i, a, 1] = 0.0
            fnb[i, a, 2] = 0.0
            dx = pos[j, 0] - xi
            if dx > hx:
                dx -= Lx
            elif dx < -hx:
                dx += Lx
            dy = pos[j, 1] - yi
            if dy > hy:
                dy -= Ly
            elif dy < -hy:
                dy += Ly
            dz = pos[j, 2] - zi
            r2 = dx * dx + dy * dy + dz * dz
            if r2 >= rc2sq:
                continue
            r = math.sqrt(r2)
            ir = 1.0 / r
            re = r if r > soft else soft
            u = re * inv_dr
            k = int(u)
            w = u - k
            dphi = t2[k] + w * (t2[k + 1] - t2[k])
            sc = dphi * ir
            fx += sc * dx
            fy += sc * dy
            fz += sc * dz
            if r < r3list and k3 < _MAX3:
                u = r * inv_dr
                k = int(u)
                w = u - k
                d3 = r - r3c
                s[k3, 0] = dx * ir
                s[k3, 1] = dy * ir
                s[k3, 2] = dz * ir
                s[k3, 3] = ir
                s[k3, 4] = t3[k] + w * (t3[k + 1] - t3[k])
                s[k3, 5] = -gs3 / (d3 * d3)
                s[k3, 6] = a
                k3 += 1
        for p in range(k3):
            ia = int(s[p, 6])
            ax = s[p, 0]
            ay = s[p, 1]
            az = s[p, 2]
            ira = s[p, 3]
            ga = lam * s[p, 4]
            dga = s[p, 5]
            pjx = 0.0
            pjy = 0.0
            pjz = 0.0
            for q in range(p + 1, k3):
                bx = s[q, 0]
                by = s[q, 1]
                bz = s[q, 2]
                cs = ax * bx + ay * by + az * bz
                dc = cs - SW_COS0
                pref = ga * s[q, 4]
                e2 = pref * dc * dc
                hc = 2.0 * pref * dc
                ca = e2 * dga - hc * cs * ira      # coefficient of unit vector a in -F_j
                cb = hc * ira
                fjx = -(ca * ax + cb * bx)
                fjy = -(ca * ay + cb * by)
                fjz = -(ca * az + cb * bz)
                irb = s[q, 3]
                ca2 = e2 * s[q, 5] - hc * cs * irb
                cb2 = hc * irb
                fkx = -(ca2 * bx + cb2 * ax)
                fky = -(ca2 * by + cb2 * ay)
                fkz = -(ca2 * bz + cb2 * az)
                fx -= fjx + fkx
                fy -= fjy + fky
                fz -= fjz + fkz
                pjx += fjx
                pjy += fjy
                pjz += fjz
                ib = int(s[q, 6])
                fnb[i, ib, 0] += fkx
                fnb[i, ib, 1] += fky
                fnb[i, ib, 2] += fkz
            fnb[i, ia, 0] += pjx
            fnb[i, ia, 1] += pjy
            fnb[i, ia, 2] += pjz
        F[i, 0] = fx
        F[i, 1] = fy
        F[i, 2] = fz


@nb.njit(parallel=True, fastmath=True, cache=True)
def _sw_pass2_step(pos, vel, F, fnb, nl, nn, rev, dt, dmax, zf_lo, zf_hi):
    """Gather the three-body forces from neighbours, then one damped-dynamics step per atom.

    Each atom reads fnb (written in pass 1) and writes only its own row, so the update is race-free.
    Returns the largest displacement.
    """
    n = pos.shape[0]
    big = 0.0
    for i in nb.prange(n):
        z = pos[i, 2]
        if z < zf_lo or z > zf_hi:
            continue
        fx = F[i, 0]
        fy = F[i, 1]
        fz = F[i, 2]
        for a in range(nn[i]):
            j = nl[i, a]
            b = rev[i, a]
            fx += fnb[j, b, 0]
            fy += fnb[j, b, 1]
            fz += fnb[j, b, 2]
        vx = vel[i, 0]
        vy = vel[i, 1]
        vz = vel[i, 2]
        if vx * fx + vy * fy + vz * fz < 0.0:
            vx = 0.0
            vy = 0.0
            vz = 0.0
        vx += fx * dt
        vy += fy * dt
        vz += fz * dt
        sx = vx * dt
        sy = vy * dt
        sz = vz * dt
        s = math.sqrt(sx * sx + sy * sy + sz * sz)
        if s > dmax:
            f = dmax / s
            vx *= f
            vy *= f
            vz *= f
            sx *= f
            sy *= f
            sz *= f
            s = dmax
        vel[i, 0] = vx
        vel[i, 1] = vy
        vel[i, 2] = vz
        pos[i, 0] += sx
        pos[i, 1] += sy
        pos[i, 2] += sz
        big = max(big, s)
    return big


@nb.njit(cache=True)
def _sw_energy(pos, Lx, Ly, sigma, lam, r3c, gs3):
    """Total energy (serial, O(N^2) to O(N^3); for force checks on small systems only)."""
    n = pos.shape[0]
    rc2 = SW_ACUT * sigma
    e = 0.0
    for i in range(n):
        for j in range(n):
            if j == i:
                continue
            dx = pos[j, 0] - pos[i, 0]
            dx -= Lx * round(dx / Lx)
            dy = pos[j, 1] - pos[i, 1]
            dy -= Ly * round(dy / Ly)
            dz = pos[j, 2] - pos[i, 2]
            r = math.sqrt(dx * dx + dy * dy + dz * dz)
            if j > i and r < rc2 - 1e-4:
                sr4 = (sigma / r) ** 4
                e += SW_A * (SW_B * sr4 - 1.0) * math.exp(sigma / (r - rc2))
            if r >= r3c - 1e-4:
                continue
            for k in range(j + 1, n):
                if k == i:
                    continue
                ex = pos[k, 0] - pos[i, 0]
                ex -= Lx * round(ex / Lx)
                ey = pos[k, 1] - pos[i, 1]
                ey -= Ly * round(ey / Ly)
                ez = pos[k, 2] - pos[i, 2]
                r2 = math.sqrt(ex * ex + ey * ey + ez * ez)
                if r2 >= r3c - 1e-4:
                    continue
                cs = (dx * ex + dy * ey + dz * ez) / (r * r2)
                e += lam * (cs - SW_COS0) ** 2 * math.exp(gs3 / (r - r3c)) * math.exp(gs3 / (r2 - r3c))
    return e


# ---------------------------------------------------------------------------------------------
# hydrogens and thermal jitter
# ---------------------------------------------------------------------------------------------
@nb.njit(parallel=True, cache=True)
def _finalize(seed, posO, gid, sig_th, r_oh, half_angle, Lx, Ly, out):
    """Write O, H, H for each molecule into out (3N, 3) float32; wraps x, y."""
    n = posO.shape[0]
    ch = math.cos(half_angle)
    sh = math.sin(half_angle)
    for i in nb.prange(n):
        g = np.uint64(gid[i])
        # thermal jitter: Box-Muller from hashed uniforms
        u1 = _u01(seed, g, np.uint64(10))
        u2 = _u01(seed, g, np.uint64(11))
        u3 = _u01(seed, g, np.uint64(12))
        u4 = _u01(seed, g, np.uint64(13))
        rr = math.sqrt(-2.0 * math.log(u1))
        jx = rr * math.cos(2 * math.pi * u2)
        jy = rr * math.sin(2 * math.pi * u2)
        jz = math.sqrt(-2.0 * math.log(u3)) * math.cos(2 * math.pi * u4)
        ox = posO[i, 0] + sig_th * jx
        oy = posO[i, 1] + sig_th * jy
        oz = posO[i, 2] + sig_th * jz
        # random orientation: bisector b uniform on the sphere, then random spin about it
        cz = 2.0 * _u01(seed, g, np.uint64(20)) - 1.0
        ph = 2 * math.pi * _u01(seed, g, np.uint64(21))
        sz = math.sqrt(max(0.0, 1.0 - cz * cz))
        bx = sz * math.cos(ph)
        by = sz * math.sin(ph)
        bz = cz
        # a perpendicular unit vector
        if abs(bz) < 0.9:
            px = -by
            py = bx
            pz = 0.0
        else:
            px = 0.0
            py = -bz
            pz = by
        pn = math.sqrt(px * px + py * py + pz * pz)
        px /= pn
        py /= pn
        pz /= pn
        qx = by * pz - bz * py
        qy = bz * px - bx * pz
        qz = bx * py - by * px
        ps = 2 * math.pi * _u01(seed, g, np.uint64(22))
        cx_ = math.cos(ps)
        sx_ = math.sin(ps)
        tx = cx_ * px + sx_ * qx
        ty = cx_ * py + sx_ * qy
        tz = cx_ * pz + sx_ * qz
        oxw = ox % Lx
        oyw = oy % Ly
        out[3 * i, 0] = oxw
        out[3 * i, 1] = oyw
        out[3 * i, 2] = oz
        for s, sgn in ((1, 1.0), (2, -1.0)):
            hx_ = ox + r_oh * (ch * bx + sgn * sh * tx)
            hy_ = oy + r_oh * (ch * by + sgn * sh * ty)
            hz_ = oz + r_oh * (ch * bz + sgn * sh * tz)
            out[3 * i + s, 0] = hx_ % Lx
            out[3 * i + s, 1] = hy_ % Ly
            out[3 * i + s, 2] = hz_


# ---------------------------------------------------------------------------------------------
# public class
# ---------------------------------------------------------------------------------------------
class WaterGenerator:
    """Bulk vitreous water on a periodic (Lx, Ly) footprint, any z, reproducible from `seed`."""

    def __init__(
        self,
        Lx: float,
        Ly: float,
        density: float = 0.94,
        seed: int = 0,
        n_steps: int = 20,
        chunk_cells: int = 40,
        halo_cells: int = 12,
        jitter_order: int = 4,
        row_shift: bool = True,
        sigma_thermal: float = 0.05,
        sw_sigma: float | None = None,
        sw_lambda: float = SW_LAMBDA,
        r3cut: float | None = None,
        dt: float = 0.09,
        dmax: float = 0.30,
        r_oh: float = 0.98,
        hoh_deg: float = 106.0,
        skin: float = 0.8,
        r3list: float = 99.0,
    ):
        self.Lx = float(Lx)
        self.Ly = float(Ly)
        self.density = float(density)
        self.seed = int(seed)
        self.n_dens = density / (M_H2O * AMU_PER_A3_TO_G_CM3)
        a0 = self.n_dens ** (-1.0 / 3.0)
        self.nx = int(round(Lx / a0))
        self.ny = int(round(Ly / a0))
        self.ax = Lx / self.nx
        self.ay = Ly / self.ny
        self.az = 1.0 / (self.n_dens * self.ax * self.ay)
        self.n_steps = int(n_steps)
        self.chunk_cells = int(chunk_cells)
        self.halo_cells = int(halo_cells)
        self.jitter_order = int(jitter_order)
        self.row_shift = bool(row_shift)
        self.sigma_thermal = float(sigma_thermal)
        # sigma = 2.34 A (mW uses 2.3925) puts the first O-O peak at 2.78 A at 0.94 g/cm3 after the short relaxation
        self.sw_sigma = float(sw_sigma) if sw_sigma is not None else 2.34
        self.sw_lambda = float(sw_lambda)
        self.r3cut = float(r3cut) if r3cut is not None else SW_ACUT * self.sw_sigma
        # three-body radial decay: keep the mW value exp(gamma sigma/(r - a sigma)) at r = 1.15 sigma
        r_ref = 1.15 * self.sw_sigma
        self.gs3 = SW_GAMMA * self.sw_sigma / (SW_ACUT * self.sw_sigma - r_ref) * (self.r3cut - r_ref)
        self.skin = float(skin)
        self.r3list = float(r3list)   # three-body terms only between neighbours closer than this
        self.soft_start, self.soft_end, self.soft_ramp = 2.4, 1.6, 0.1
        self.dt = float(dt)
        self.dmax = float(dmax)
        self.r_oh = float(r_oh)
        self.hoh = math.radians(hoh_deg)
        self.chunk_dz = self.chunk_cells * self.az
        self._zoff = 1 << 20  # keeps global ids positive for negative z cells

    # -- oxygen positions of one global z-chunk (relaxed, before jitter) -------------------
    def chunk_oxygens(self, ic: int, n_steps: int | None = None, return_all: bool = False):
        n_steps = self.n_steps if n_steps is None else n_steps
        h = self.halo_cells
        iz0 = ic * self.chunk_cells
        iz1 = iz0 + self.chunk_cells
        seed = np.uint64(self.seed)
        pos, gid = _init_positions(seed, self.nx, self.ny, iz0 - h, iz1 + h, self.ax, self.ay, self.az, self._zoff, self.jitter_order, self.row_shift)
        zlo = (iz0 - h) * self.az
        zhi = (iz1 + h) * self.az
        self._relax(pos, zlo, zhi, n_steps)
        if return_all:
            return pos, gid
        nxy = self.nx * self.ny
        keep = slice(h * nxy, (h + self.chunk_cells) * nxy)
        return pos[keep], gid[keep]

    def _relax(self, pos, zlo, zhi, n_steps, freeze=True):
        n = pos.shape[0]
        rc = SW_ACUT * self.sw_sigma
        maxn = 34
        vel = np.zeros_like(pos)
        F = np.zeros_like(pos)
        fnb = np.zeros((n, maxn, 3), np.float32)
        scratch = np.zeros((nb.get_num_threads(), _MAX3, 7), np.float64)
        band = (1.5 + 0.5 * (self.jitter_order - 1) + 0.5 * self.row_shift) * self.az     # molecules this close to the open ends do not move
        zf_lo = zlo + band if freeze else -1e30
        zf_hi = zhi - band if freeze else 1e30
        nl = np.empty((n, maxn), np.int32)
        nn = np.zeros(n, np.int32)
        rev = np.zeros((n, maxn), np.uint8)
        budget = 1e9
        t2, t3, inv_dr = _make_tables(self.sw_sigma, self.r3cut, self.gs3)
        for it in range(n_steps):
            if budget > 0.5 * self.skin:
                over = _build_nlist(pos, self.Lx, self.Ly, zlo - 8.0, zhi + 8.0, rc + self.skin, nl, nn, rev)
                if over:   # rare dense spot in the random start: widen the list and rebuild
                    maxn = int(nn.max()) + 4
                    nl = np.empty((n, maxn), np.int32)
                    rev = np.zeros((n, maxn), np.uint8)
                    fnb = np.zeros((n, maxn, 3), np.float32)
                    over = _build_nlist(pos, self.Lx, self.Ly, zlo - 8.0, zhi + 8.0, rc + self.skin, nl, nn, rev)
                    assert over == 0
                budget = 0.0
            soft = max(self.soft_end, self.soft_start - self.soft_ramp * it)
            _sw_pass1(pos, nl, nn, self.Lx, self.Ly, self.sw_sigma, self.sw_lambda, self.r3cut, self.gs3, min(self.r3list, self.r3cut - 1e-4), soft, F, fnb, scratch, t2, t3, inv_dr)
            budget += _sw_pass2_step(pos, vel, F, fnb, nl, nn, rev, self.dt, self.dmax, zf_lo, zf_hi)
        return pos

    # -- periodic test box (for validation against the reference) --------------------------
    def chunk_range(self, z_min: float, z_max: float, margin: float = 12.0):
        i0 = int(math.floor((z_min - margin) / self.chunk_dz))
        i1 = int(math.floor((z_max + margin) / self.chunk_dz))
        return range(i0, i1 + 1)

    def chunk_atoms(self, ic: int):
        """Final atoms of chunk ic: (pos float32 (3N,3) ordered O,H,H per molecule, Z uint8)."""
        posO, gid = self.chunk_oxygens(ic)
        out = np.empty((3 * posO.shape[0], 3), np.float32)
        _finalize(np.uint64(self.seed), posO, gid, self.sigma_thermal, self.r_oh, 0.5 * self.hoh, self.Lx, self.Ly, out)
        return out
