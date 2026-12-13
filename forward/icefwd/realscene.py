"""Adapter from the scene session's cell model (../scene/cellscene.py) to the ladder's scene interface.

The ladder needs `iter_slabs(z0, z1, slab_A)` yielding (pos float32 (N, 3), Z uint8) and `manifest()`.
Nothing in the scene folder is modified; its module is imported read-only.

TargetOnlyScene keeps the reference target and replaces everything else by water: the same bulk water
(same generator, same seed) as the full scene, carved only around the target.  Full minus target-only
therefore cancels the water noise and leaves the rest of the cell (other solutes minus the water they
displace), which is how the rest-of-cell noise is measured.
"""
from __future__ import annotations

import hashlib
import math
import sys
from pathlib import Path

import numpy as np

SCENE_DIR = Path(__file__).resolve().parents[2] / "scene"


def _import_cellscene():
    if str(SCENE_DIR) not in sys.path:
        sys.path.insert(0, str(SCENE_DIR))
    import cellscene  # noqa: E402

    return cellscene


class RealScene:
    def __init__(self, name: str, water_seed: int, water_cache: bool = True, target: str = "proteasome_20S"):
        cs = _import_cellscene()
        self.cs = cs
        self.name = name
        self.sc = cs.Scene.load(name, water_cache=water_cache)
        self.water_seed = int(water_seed)
        self.footprint = float(self.sc.Lx)
        self.target_name = target
        man = self.sc.manifest()
        ref = [m for m in man if m["role"] == "reference"]
        pick = next((m for m in ref if m["type"] == target), ref[0] if ref else man[0])
        self.target_id = int(pick["id"])

    def scene_fingerprint(self) -> dict:
        f = self.cs.DATA / "scenes" / self.name / "instances.npz"
        h = hashlib.sha1(f.read_bytes()).hexdigest()[:12]
        return dict(scene=self.name, instances_sha1=h, instances_mtime=f.stat().st_mtime)

    def manifest(self):
        out = []
        for m in self.sc.manifest():
            m = dict(m)
            m["name"] = m["type"]
            m["center"] = m["t"]
            m["radius"] = float(self.sc.inst_radius[m["id"]])
            if m["id"] == self.target_id:
                m["target"] = True
            out.append(m)
        return out

    def iter_slabs(self, z0, z1, slab_A):
        top = np.nextafter(np.float32(z1), np.float32(-np.inf))
        for _, _, pos, Z in self.sc.iter_slabs(z0, z1, slab_A, water_seed=self.water_seed):
            # hydrogens of a cut water may sit up to 1 A outside the faces: clamp z into the lamella
            pos = pos.copy()
            pos[:, 2] = np.clip(pos[:, 2], np.float32(z0), top)
            yield pos, Z


class TargetOnlyScene(RealScene):
    """Reference target in bulk water: same water generator and seed, carved only around the target."""

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self._chunks = {}

    def _target_atoms(self, z_min, z_max, with_kind=False):
        out = self.sc.solute_atoms(z_min, z_max, with_kind=with_kind, lipids=False, with_ids=True)
        keep = out[-1] == self.target_id
        return tuple(a[keep] for a in out[:-1])

    def _water_chunk(self, ic):
        if ic in self._chunks:
            return self._chunks[ic]
        gen = self.sc.water_generator(self.water_seed)
        atoms = gen.chunk_atoms(ic)
        O = np.ascontiguousarray(atoms[0::3])
        keep = np.ones(len(O), np.bool_)
        if len(O):
            zlo, zhi = float(O[:, 2].min()) - 4.0, float(O[:, 2].max()) + 4.0
            sp, sZ, sk = self._target_atoms(zlo, zhi, with_kind=True)
            hv = sZ > 1
            if hv.any():
                rad = np.asarray(self.sc.cfg["carve_radius"], np.float32)[sk[hv]]
                self.cs._carve(O, np.ascontiguousarray(sp[hv]), rad, self.sc.Lx, self.sc.Ly, zlo, zhi, 3.0, keep)
        atoms = atoms.reshape(-1, 3, 3)[keep].reshape(-1, 3)
        if len(self._chunks) >= 3:
            self._chunks.pop(next(iter(self._chunks)))
        self._chunks[ic] = atoms
        return atoms

    def _water_atoms(self, z_min, z_max, lamella):
        # same assignment rule as cellscene.Scene.water_atoms
        gen = self.sc.water_generator(self.water_seed)
        lam0, lam1 = lamella
        top = np.nextafter(np.float32(lam1), np.float32(-np.inf))
        P = []
        for ic in gen.chunk_range(z_min - 1.1, z_max + 1.1):
            a = self._water_chunk(ic)
            if len(a) == 0:
                continue
            zO = a[0::3, 2]
            mol = (zO >= lam0) & (zO < lam1)
            zk = np.clip(a[:, 2], np.float32(lam0), top)
            m = np.repeat(mol, 3) & (zk >= z_min) & (zk < z_max)
            if m.any():
                idx = np.nonzero(m)[0]
                P.append((a[idx], (idx % 3 == 0)))
        if not P:
            return np.zeros((0, 3), np.float32), np.zeros(0, np.uint8)
        pos = np.concatenate([p for p, _ in P])
        isO = np.concatenate([o for _, o in P])
        return pos, np.where(isO, 8, 1).astype(np.uint8)

    def iter_slabs(self, z0, z1, slab_A):
        n = int(math.ceil((z1 - z0) / slab_A - 1e-9))
        edges = z0 + slab_A * np.arange(n + 1)
        edges[-1] = z1
        top = np.nextafter(np.float32(z1), np.float32(-np.inf))
        for k in range(n):
            a, b = edges[k], edges[k + 1]
            ps, Zs = self._target_atoms(a, b)
            pw, Zw = self._water_atoms(a, b, (z0, z1))
            pos = np.concatenate([ps, pw])
            Z = np.concatenate([Zs, Zw])
            # atoms of a cut water may sit up to 1 A outside the faces: clamp z into the lamella
            pos[:, 2] = np.clip(pos[:, 2], np.float32(z0), top)
            yield pos, Z
