"""Atom-level model of beam-induced motion, damage and charging, one state per dose fraction.

Every displacement is a deterministic function of (unmoved atom position, kind, frame, seed),
so the scene can stream atoms slab by slab and any slab, lamella or chunking gives the same
moved atoms. The atom identity is the unmoved position quantised to 1/64 A and hashed.

Terms (all lengths in Angstrom, dose N in e/A^2, z along the beam, mid-plane z_mid):

1. Collective motion of the lamella, smooth in x and y (thin-plate kinematics). The surface
   w(x, y) = w0 + tx (x - xc) + ty (y - yc) + kappa/2 |r - rc|^2 moves the plate along z, and a
   point at height z - z_mid moves in the plane by -(z - z_mid) grad w. A uniform tilt change
   therefore shears the lamella: the faces move in opposite directions and the mid-plane stays.
   Plus a rigid in-plane drift d(N). w0 is returned as a defocus change, not applied to atoms.
   Each amplitude follows the dose as A(N) = A_max (1 - exp(-N / N_burst)).
2. Random motion of every atom that grows with dose, separately for solutes and water:
   'gauss': random walk, variance per axis s * N (s in A^2 per e/A^2, B = 8 pi^2 s per e/A^2).
   'gg':    jump process calibrated so that its mean Fourier amplitude equals the critical
            exposure of Grant and Grigorieff (eLife 2015), exp(-N / (2 Ne(k))) with
            Ne(k) = a k^b + c. With rate lam = 1/(2c) per e/A^2 an atom jumps by a vector whose
            characteristic function is 1/(1 + (k/k0)^alpha), alpha = -b, k0 = (a/c)^(1/alpha):
            then lam (1 - phi_J(k)) = 1/(2 Ne(k)) exactly. The jump is a geometric-stable (Linnik)
            vector, W^(1/alpha) S with W ~ Exp(1) and S isotropic alpha-stable, generated as a
            Gaussian scale mixture. This is one calibration of the measured fading, not a
            measured atomic mechanism.
3. Charging is a phase, not a displacement: see charging.py.

The frame loop (frames.py) asks for all frames of one slab at once with `frames(pos0, kind)`,
which walks the random terms forward frame by frame, so the cost is linear in the number of frames.
"""
from __future__ import annotations

import math
from dataclasses import asdict, dataclass, field

import numpy as np

SOLUTE, WATER = 0, 1

# Grant and Grigorieff 2015, eLife 4:e06980, critical exposure at 300 kV (k in 1/A, Ne in e/A^2)
GG_A, GG_B, GG_C = 0.245, -1.665, 2.81


def critical_exposure(k):
    k = np.asarray(k, np.float64)
    with np.errstate(divide="ignore"):
        return GG_A * k ** GG_B + GG_C


def gg_envelope(k, N):
    """Mean Fourier amplitude after exposure N (e/A^2), Grant and Grigorieff."""
    return np.exp(-np.asarray(N, np.float64) / (2.0 * critical_exposure(k)))


def gauss_rate_for_gg(k):
    """Per-axis variance rate s (A^2 per e/A^2) of a Gaussian walk that matches GG at frequency k."""
    k = np.asarray(k, np.float64)
    return 1.0 / (4.0 * math.pi ** 2 * k ** 2 * critical_exposure(k))


# ----------------------------------------------------------------------------- hashing
_M1 = np.uint64(0xBF58476D1CE4E5B9)
_M2 = np.uint64(0x94D049BB133111EB)
_GOLD = np.uint64(0x9E3779B97F4A7C15)


def _mix(x):
    x = x ^ (x >> np.uint64(30))
    x = x * _M1
    x = x ^ (x >> np.uint64(27))
    x = x * _M2
    return x ^ (x >> np.uint64(31))


def atom_keys(pos, kind, seed, quantum=1.0 / 64.0):
    """64-bit identity of each atom from its unmoved position (quantised), kind and seed."""
    q = np.round(np.asarray(pos, np.float64) / quantum).astype(np.int64).view(np.uint64)
    with np.errstate(over="ignore"):
        h = _mix(q[:, 0] + _GOLD * np.uint64(seed + 1))
        h = _mix(h ^ q[:, 1])
        h = _mix(h ^ q[:, 2])
        h = _mix(h ^ (np.asarray(kind, np.uint64) + np.uint64(0x1234567)))
    return h


def _uniform(key, stream):
    with np.errstate(over="ignore"):
        h = _mix(key + _GOLD * np.uint64(stream + 1))
    return ((h >> np.uint64(11)).astype(np.float64) + 0.5) * (1.0 / 9007199254740992.0)


def _normals3(key, stream):
    """Three independent standard normals per key (Box-Muller on hashed uniforms)."""
    u = [_uniform(key, 8 * stream + i) for i in range(4)]
    r1 = np.sqrt(-2.0 * np.log(u[0]))
    r2 = np.sqrt(-2.0 * np.log(u[2]))
    return np.stack([r1 * np.cos(2 * math.pi * u[1]), r1 * np.sin(2 * math.pi * u[1]),
                     r2 * np.cos(2 * math.pi * u[3])], axis=1)


def _positive_stable(key, stream, a):
    """Positive a-stable variable (0 < a < 1) with Laplace transform exp(-t^a) (Kanter 1975)."""
    u = math.pi * _uniform(key, stream)
    w = -np.log(_uniform(key, stream + 1))
    return (np.sin(a * u) / np.sin(u) ** (1.0 / a)) * (np.sin((1.0 - a) * u) / w) ** ((1.0 - a) / a)


def linnik_jump(key, stream, alpha, k0):
    """Isotropic 3D vector J with E[exp(-2 pi i k.J)] = 1 / (1 + (|k| / k0)^alpha), k in cycles/A."""
    W = -np.log(_uniform(key, stream))                    # Exp(1): geometric-stable mixing
    A = _positive_stable(key, stream + 1, alpha / 2.0)    # sub-Gaussian stable: S = sqrt(2 A) G / (2 pi k0)
    G = _normals3(key, stream + 3)
    scale = W ** (1.0 / alpha) * np.sqrt(2.0 * A) / (2.0 * math.pi * k0)
    return G * scale[:, None]


# ----------------------------------------------------------------------------- parameters
@dataclass
class Collective:
    tilt_x_mrad: float = 0.0       # final change of the local plate slope dw/dx
    tilt_y_mrad: float = 0.0
    curvature_per_um: float = 0.0  # final kappa (1/um); 1/kappa is the radius of curvature
    dome_A: float = 0.0            # final uniform z motion w0, returned as a defocus change
    drift_x_A: float = 0.0         # final rigid in-plane drift
    drift_y_A: float = 0.0
    burst_dose: float = 2.0        # e/A^2; A(N) = A_max (1 - exp(-N / burst_dose)); <= 0 means linear in N
    total_dose: float = 3.0        # dose at which A = A_max when linear
    center: tuple = (500.0, 500.0)
    z_mid: float = 4000.0

    def ramp(self, N):
        if self.burst_dose > 0:
            return (1.0 - math.exp(-N / self.burst_dose)) / (1.0 - math.exp(-self.total_dose / self.burst_dose))
        return N / self.total_dose


@dataclass
class Random:
    mode: str = "gauss"            # 'gauss', 'gg' or 'off'
    s_A2_per_dose: float = 0.0     # gauss: per-axis variance per e/A^2


@dataclass
class MotionModel:
    doses: list                    # dose at the middle of each frame (e/A^2), increasing
    seed: int = 1
    collective: Collective = field(default_factory=Collective)
    solute: Random = field(default_factory=Random)
    water: Random = field(default_factory=Random)
    dose_before: float = 0.0       # dose already given before the first frame (earlier tilts)

    def as_dict(self):
        return asdict(self)

    # ---------------------------------------------------------------- collective field
    def has_collective(self):
        c = self.collective
        return any(v != 0 for v in (c.tilt_x_mrad, c.tilt_y_mrad, c.curvature_per_um, c.drift_x_A, c.drift_y_A))

    def collective_displacement(self, pos, N):
        c = self.collective
        a = c.ramp(N)
        x = pos[:, 0] - c.center[0]
        y = pos[:, 1] - c.center[1]
        h = pos[:, 2] - c.z_mid
        tx, ty = 1e-3 * c.tilt_x_mrad * a, 1e-3 * c.tilt_y_mrad * a
        kap = 1e-4 * c.curvature_per_um * a                 # 1/um -> 1/A
        dwdx = tx + kap * x
        dwdy = ty + kap * y
        u = np.empty_like(pos, dtype=np.float64)
        u[:, 0] = -h * dwdx + c.drift_x_A * a
        u[:, 1] = -h * dwdy + c.drift_y_A * a
        u[:, 2] = tx * x + ty * y + 0.5 * kap * (x * x + y * y)
        return u

    def defocus_change(self, N):
        """Uniform z motion of the plate at dose N (A, positive = towards the beam source)."""
        return self.collective.dome_A * self.collective.ramp(N)

    # ---------------------------------------------------------------- random walk
    def _step(self, key, kind_model: Random, dN, frame):
        if kind_model.mode == "off" or dN <= 0:
            return 0.0
        if kind_model.mode == "gauss":
            return _normals3(key, 1000 + frame) * math.sqrt(kind_model.s_A2_per_dose * dN)
        if kind_model.mode == "gg":
            alpha, k0 = -GG_B, (GG_A / GG_C) ** (1.0 / -GG_B)
            lam = 1.0 / (2.0 * GG_C)
            # number of jumps in dN is Poisson(lam dN); for lam dN << 1 use at most two jumps
            u = _uniform(key, 2000 + 16 * frame)
            p0 = math.exp(-lam * dN)
            p1 = p0 * lam * dN
            n_j = (u > p0).astype(np.int64) + (u > p0 + p1).astype(np.int64)
            out = np.zeros((len(key), 3))
            for j in (1, 2):
                m = n_j >= j
                if m.any():
                    out[m] += linnik_jump(key[m], 2000 + 16 * frame + 4 * j, alpha, k0)
            return out
        raise ValueError(kind_model.mode)

    def frames(self, pos0, kind):
        """Yield (frame index, moved positions float32) for every frame, walking the random terms forward."""
        pos0 = np.asarray(pos0, np.float32)
        kind = np.asarray(kind, np.uint8)
        if _nb is not None and len(pos0):
            walk = random_walk(self, pos0, kind)
            p64 = pos0.astype(np.float64) if self.has_collective() else None
            for f, N in enumerate(self.doses):
                u = walk[f]
                if p64 is not None:
                    u = u + self.collective_displacement(p64, N - self.dose_before)
                yield f, (pos0 + u).astype(np.float32)
            return
        key = atom_keys(pos0, kind, self.seed)
        acc = np.zeros((len(pos0), 3))
        models = (self.solute, self.water)
        N_prev = self.dose_before
        for f, N in enumerate(self.doses):
            dN = N - N_prev
            for k in (SOLUTE, WATER):
                m = kind == k
                if m.any():
                    acc[m] += self._step(key[m], models[k], dN, f)
            N_prev = N
            u = acc + self.collective_displacement(pos0, N - self.dose_before)
            yield f, (pos0 + u).astype(np.float32)


def frame_doses(dose_per_tilt=3.0, n_frames=10, dose_before=0.0):
    """Dose at the middle of each frame for one tilt split into equal frames."""
    d = dose_per_tilt / n_frames
    return [dose_before + d * (i + 0.5) for i in range(n_frames)]


# ----------------------------------------------------------------------------- compiled random walk
# The same walk as MotionModel.frames, compiled with numba and parallel over atoms. It gives the
# same positions as the numpy path to float rounding (test_motion.py checks this). numba is already
# a dependency of the scene code (cellscene).
try:
    import numba as _nb
except ImportError:                                  # pragma: no cover
    _nb = None

if _nb is not None:
    _U = _nb.uint64

    @_nb.njit(inline="always")
    def _mix_s(x):
        x = x ^ (x >> _U(30))
        x = x * _U(0xBF58476D1CE4E5B9)
        x = x ^ (x >> _U(27))
        x = x * _U(0x94D049BB133111EB)
        return x ^ (x >> _U(31))

    @_nb.njit(inline="always")
    def _uni_s(key, stream):
        h = _mix_s(key + _U(0x9E3779B97F4A7C15) * _U(stream + 1))
        return (float(h >> _U(11)) + 0.5) * (1.0 / 9007199254740992.0)

    @_nb.njit(inline="always")
    def _key_s(x, y, z, kind, seed, inv_q):
        qx = _U(np.int64(np.round(np.float64(x) * inv_q)))
        qy = _U(np.int64(np.round(np.float64(y) * inv_q)))
        qz = _U(np.int64(np.round(np.float64(z) * inv_q)))
        h = _mix_s(qx + _U(0x9E3779B97F4A7C15) * _U(seed + 1))
        h = _mix_s(h ^ qy)
        h = _mix_s(h ^ qz)
        return _mix_s(h ^ (_U(kind) + _U(0x1234567)))

    @_nb.njit(inline="always")
    def _norm3_s(key, stream, out):
        u0 = _uni_s(key, 8 * stream)
        u1 = _uni_s(key, 8 * stream + 1)
        u2 = _uni_s(key, 8 * stream + 2)
        u3 = _uni_s(key, 8 * stream + 3)
        r1 = np.sqrt(-2.0 * np.log(u0))
        r2 = np.sqrt(-2.0 * np.log(u2))
        out[0] = r1 * np.cos(2 * np.pi * u1)
        out[1] = r1 * np.sin(2 * np.pi * u1)
        out[2] = r2 * np.cos(2 * np.pi * u3)

    @_nb.njit(inline="always")
    def _linnik_s(key, stream, alpha, k0, out):
        W = -np.log(_uni_s(key, stream))
        a = alpha / 2.0
        u = np.pi * _uni_s(key, stream + 1)
        w = -np.log(_uni_s(key, stream + 2))
        A = (np.sin(a * u) / np.sin(u) ** (1.0 / a)) * (np.sin((1.0 - a) * u) / w) ** ((1.0 - a) / a)
        _norm3_s(key, stream + 3, out)
        sc = W ** (1.0 / alpha) * np.sqrt(2.0 * A) / (2.0 * np.pi * k0)
        out[0] *= sc
        out[1] *= sc
        out[2] *= sc

    @_nb.njit(parallel=True, cache=True)
    def _walk_nb(pos, kind, seed, dN, mode, srate, alpha, k0, lam, quantum):
        """Cumulative random displacement (F, N, 3) float64. mode/srate per kind: 0 off, 1 gauss, 2 gg."""
        N = pos.shape[0]
        F = dN.shape[0]
        out = np.zeros((F, N, 3))
        inv_q = 1.0 / quantum
        for i in _nb.prange(N):
            k = kind[i]
            key = _key_s(pos[i, 0], pos[i, 1], pos[i, 2], k, seed, inv_q)
            acc0 = 0.0
            acc1 = 0.0
            acc2 = 0.0
            v = np.empty(3)
            for f in range(F):
                d = dN[f]
                if d > 0 and mode[k] == 1:
                    _norm3_s(key, 1000 + f, v)
                    s = np.sqrt(srate[k] * d)
                    acc0 += v[0] * s
                    acc1 += v[1] * s
                    acc2 += v[2] * s
                elif d > 0 and mode[k] == 2:
                    u = _uni_s(key, 2000 + 16 * f)
                    p0 = np.exp(-lam * d)
                    p1 = p0 * lam * d
                    nj = (1 if u > p0 else 0) + (1 if u > p0 + p1 else 0)
                    for j in range(1, nj + 1):
                        _linnik_s(key, 2000 + 16 * f + 4 * j, alpha, k0, v)
                        acc0 += v[0]
                        acc1 += v[1]
                        acc2 += v[2]
                out[f, i, 0] = acc0
                out[f, i, 1] = acc1
                out[f, i, 2] = acc2
        return out


def random_walk(model: "MotionModel", pos0, kind, quantum=1.0 / 64.0):
    """Cumulative random displacements of every frame, (F, N, 3), with numba when it is available."""
    codes = {"off": 0, "gauss": 1, "gg": 2}
    mode = np.array([codes[model.solute.mode], codes[model.water.mode]], np.int64)
    srate = np.array([model.solute.s_A2_per_dose, model.water.s_A2_per_dose], np.float64)
    dN = np.diff(np.concatenate([[model.dose_before], np.asarray(model.doses, np.float64)]))
    alpha = -GG_B
    k0 = (GG_A / GG_C) ** (1.0 / alpha)
    return _walk_nb(np.asarray(pos0, np.float32), np.asarray(kind, np.uint8), np.int64(model.seed), dN, mode,
                    srate, alpha, k0, 1.0 / (2.0 * GG_C), quantum)
