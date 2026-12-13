"""Small stand-in scene with the same interface as the lamella-scene module.

Water: periodic blocks (footprint x footprint x block_height) of uniformly random
oxygens relaxed to a minimum O-O distance, rigid H2O with random orientations. Each
block along z is drawn from a small seeded library with a random lateral shift and a
random symmetry of the square (so projections of different blocks are uncorrelated).
Blocks are not matched across their z faces, so a few too-close pairs sit at block
boundaries. This is a test scene, not a water model.

Solutes: atom templates from $ICECORE_DATA/scene/templates (npz with pos, Z), placed with
a seeded random rotation. Water oxygens within `exclusion` of a solute heavy atom are
removed. The solute set is independent of the water seed, so changing water_seed with
solutes fixed gives the solvent-noise pair.

Conventions as the real scene: Angstrom, z is the beam direction, x and y periodic.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from . import physics as ph

from .paths import TEMPLATES as TEMPLATE_DIR
OH = 0.9572
HOH = np.deg2rad(104.52)


def _rng(*keys) -> np.random.Generator:
    h = hashlib.sha256(repr(keys).encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def random_rotations(rng, n):
    q = rng.normal(size=(n, 4))
    q /= np.linalg.norm(q, axis=1, keepdims=True)
    w, x, y, z = q.T
    return np.stack([
        np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)], -1),
        np.stack([2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)], -1),
        np.stack([2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1),
    ], 1)


def water_block(L: float, H: float, density: float, seed, r_min: float = 2.55, iters: int = 40):
    """Periodic block of oxygens relaxed to a minimum O-O distance, plus H positions.

    Returns pos (3N, 3) float64 ordered O, H, H per molecule.
    """
    rng = _rng("water_block", L, H, density, seed)
    n = int(round(ph.water_number_density(density) * L * L * H))
    box = np.array([L, L, H])
    o = rng.uniform(0, 1, size=(n, 3)) * box
    for _ in range(iters):
        tree = cKDTree(o, boxsize=box)
        pairs = tree.query_pairs(r_min, output_type="ndarray")
        if len(pairs) == 0:
            break
        d = o[pairs[:, 1]] - o[pairs[:, 0]]
        d -= box * np.round(d / box)
        r = np.linalg.norm(d, axis=1, keepdims=True)
        push = 0.5 * (r_min - r + 0.02) * d / np.maximum(r, 1e-6)
        disp = np.zeros_like(o)
        np.add.at(disp, pairs[:, 1], push)
        np.add.at(disp, pairs[:, 0], -push)
        o = np.mod(o + disp, box)
    R = random_rotations(rng, n)
    h1 = np.array([OH * np.sin(HOH / 2), 0.0, OH * np.cos(HOH / 2)])
    h2 = np.array([-OH * np.sin(HOH / 2), 0.0, OH * np.cos(HOH / 2)])
    pos = np.empty((n, 3, 3))
    pos[:, 0] = o
    pos[:, 1] = o + R @ h1
    pos[:, 2] = o + R @ h2
    return pos.reshape(-1, 3)


def load_template(name: str):
    d = np.load(TEMPLATE_DIR / f"{name}.npz")
    pos = d["pos"].astype(np.float64)
    pos -= pos.mean(0)
    return pos, d["Z"].astype(np.uint8)


@dataclass
class Solute:
    name: str
    center: tuple[float, float, float]
    rot_seed: int = 0


@dataclass
class StandinScene:
    footprint: float = 256.0
    z_extent: float = 8000.0
    water_seed: int = 0
    density: float = 0.94
    solutes: list[Solute] = field(default_factory=list)
    include_water: bool = True
    include_solutes: bool = True
    block_height: float = 100.0
    library_size: int = 4
    exclusion: float = 3.0

    def __post_init__(self):
        self._lib = {}
        self._sol_pos, self._sol_Z, self._manifest = [], [], []
        for i, s in enumerate(self.solutes):
            p, Z = load_template(s.name)
            R = random_rotations(_rng("solute", s.name, s.rot_seed), 1)[0]
            p = p @ R.T + np.asarray(s.center)
            p[:, :2] = np.mod(p[:, :2], self.footprint)
            self._sol_pos.append(p)
            self._sol_Z.append(Z)
            rad = float(np.sqrt(((p0 := (p - np.asarray(s.center))) [:, :2] ** 2).sum(1)).max()) if len(p) else 0.0
            self._manifest.append(dict(id=i, name=s.name, center=list(s.center), n_atoms=len(Z),
                                       radius=rad, role="reference" if i == 0 else "other",
                                       z_min=float(p[:, 2].min()), z_max=float(p[:, 2].max())))
        if self._sol_pos:
            self._sol_pos = np.concatenate(self._sol_pos)
            self._sol_Z = np.concatenate(self._sol_Z)
            heavy = self._sol_pos[self._sol_Z > 1]
            self._heavy_tree = cKDTree(np.column_stack([heavy[:, 0], heavy[:, 1], heavy[:, 2]]),
                                       boxsize=[self.footprint, self.footprint, 1e9])
        else:
            self._sol_pos = np.zeros((0, 3))
            self._sol_Z = np.zeros(0, np.uint8)
            self._heavy_tree = None

    # --------------------------------------------------------------------- water
    def _library(self, k):
        if k not in self._lib:
            self._lib[k] = water_block(self.footprint, self.block_height, self.density, (self.water_seed, k))
        return self._lib[k]

    def _water_block(self, b):
        rng = _rng("block", self.water_seed, b)
        pos = self._library(int(rng.integers(self.library_size))).copy()
        L = self.footprint
        if rng.random() < 0.5:
            pos[:, 0] = L - pos[:, 0]
        if rng.random() < 0.5:
            pos[:, 1] = L - pos[:, 1]
        if rng.random() < 0.5:
            pos[:, [0, 1]] = pos[:, [1, 0]]
        if rng.random() < 0.5:
            pos[:, 2] = self.block_height - pos[:, 2]
        pos[:, :2] = np.mod(pos[:, :2] + rng.uniform(0, L, 2), L)
        pos[:, 2] += b * self.block_height
        return pos

    def _water(self, z0, z1):
        b0 = int(np.floor((z0 - 2.0) / self.block_height))
        b1 = int(np.floor((z1 + 2.0) / self.block_height))
        out = []
        for b in range(max(b0, 0), b1 + 1):
            if b * self.block_height >= self.z_extent:
                break
            mol = self._water_block(b).reshape(-1, 3, 3)
            oz = mol[:, 0, 2]
            mol = mol[(oz > z0 - 2.0) & (oz < z1 + 2.0) & (oz < self.z_extent)]
            if self._heavy_tree is not None and len(mol):
                d, _ = self._heavy_tree.query(mol[:, 0], distance_upper_bound=self.exclusion)
                mol = mol[~np.isfinite(d)]
            out.append(mol.reshape(-1, 3))
        pos = np.concatenate(out) if out else np.zeros((0, 3))
        Z = np.tile(np.array([8, 1, 1], np.uint8), len(pos) // 3)
        pos[:, :2] = np.mod(pos[:, :2], self.footprint)
        return pos, Z

    # ---------------------------------------------------------------- interface
    def iter_slabs(self, z_min: float, z_max: float, dz: float):
        """Yield (positions float32 (N,3), Z uint8 (N,)) for atoms with z in [z, z+dz)."""
        z = z_min
        while z < z_max - 1e-9:
            z1 = min(z + dz, z_max)
            pos, Z = [], []
            if self.include_water:
                p, zz = self._water(z, z1)
                pos.append(p)
                Z.append(zz)
            if self.include_solutes and len(self._sol_Z):
                pos.append(self._sol_pos)
                Z.append(self._sol_Z)
            if pos:
                p = np.concatenate(pos)
                zz = np.concatenate(Z)
                m = (p[:, 2] >= z) & (p[:, 2] < z1)
                yield p[m].astype(np.float32), zz[m]
            else:
                yield np.zeros((0, 3), np.float32), np.zeros(0, np.uint8)
            z = z1

    def manifest(self):
        return list(self._manifest)

    def with_water_seed(self, seed: int) -> "StandinScene":
        return StandinScene(self.footprint, self.z_extent, seed, self.density, self.solutes,
                            self.include_water, self.include_solutes, self.block_height,
                            self.library_size, self.exclusion)


@dataclass
class ArrayScene:
    """A scene from explicit arrays (tests, small boxes, cached lamellae)."""
    positions: np.ndarray
    numbers: np.ndarray
    footprint: float

    def __post_init__(self):
        p = np.asarray(self.positions)
        order = np.argsort(p[:, 2], kind="stable")
        self._p = np.ascontiguousarray(p[order]).astype(np.float32)
        self._p[:, 0] = np.mod(self._p[:, 0], self.footprint)
        self._p[:, 1] = np.mod(self._p[:, 1], self.footprint)
        self._Z = np.asarray(self.numbers)[order].astype(np.uint8)

    def iter_slabs(self, z_min, z_max, dz):
        z = z_min
        while z < z_max - 1e-9:
            z1 = min(z + dz, z_max)
            a, b = np.searchsorted(self._p[:, 2], [z, z1])
            yield self._p[a:b], self._Z[a:b]
            z = z1
