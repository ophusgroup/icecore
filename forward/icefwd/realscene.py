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

from .potential import WATER_H, WATER_O, WATER_UA, bonding_factor, water_codes

SCENE_DIR = Path(__file__).resolve().parents[2] / "scene"


CODE_FILES = ("cellscene.py", "water.py")


def _import_cellscene(root=None):
    """Import cellscene. With root, read scenes and templates from a snapshot
    (scripts/snapshot_scene.py) instead of the live scene data folder, and import the scene code
    frozen in <root>/code when it is there (the live ../scene code can change during a benchmark)."""
    code = Path(root) / "code" if root is not None else None
    where = code if code is not None and (code / "cellscene.py").exists() else SCENE_DIR
    if "cellscene" in sys.modules:
        have = Path(sys.modules["cellscene"].__file__).resolve().parent
        if have != where.resolve():
            raise RuntimeError(f"cellscene already imported from {have}, not {where}")
    if str(where) not in sys.path:
        sys.path.insert(0, str(where))
    import cellscene  # noqa: E402

    if root is not None:
        cellscene.DATA = Path(root)
    return cellscene


def code_fingerprint(cs) -> dict:
    d = Path(cs.__file__).resolve().parent
    return {"folder": str(d), **{f: hashlib.sha1((d / f).read_bytes()).hexdigest()[:12] for f in CODE_FILES}}


class RealScene:
    def __init__(self, name: str, water_seed: int, water_cache: bool = True, target: str = "proteasome_20S",
                 root=None):
        cs = _import_cellscene(root)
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
        return dict(scene=self.name, instances_sha1=h, instances_mtime=f.stat().st_mtime,
                    code=code_fingerprint(self.cs), water_cache=self.sc.water_cache_folder(self.water_seed).name)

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
        # water and solutes come as two streams over the same slabs, so that the water atoms get
        # their own species codes (WATER_O, WATER_H) and with them the water bonding correction
        top = np.nextafter(np.float32(z1), np.float32(-np.inf))
        wat = self.sc.iter_slabs(z0, z1, slab_A, solutes=False, water_seed=self.water_seed)
        sol = self.sc.iter_slabs(z0, z1, slab_A, water=False, water_seed=self.water_seed)
        for (a, _, pw, Zw), (b, _, ps, Zs) in zip(wat, sol):
            assert a == b
            pos = np.concatenate([ps, pw])
            Z = np.concatenate([Zs, water_codes(Zw)])
            # hydrogens of a cut water may sit up to 1 A outside the faces: clamp z into the lamella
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
        return pos, np.where(isO, WATER_O, WATER_H).astype(np.uint8)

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


class ContinuumWaterScene(RealScene):
    """Row (b): atomic solutes in continuum water.

    The water is a uniform density of water molecules (the scene's density) inside the solvent
    region, convolved with the orientation-averaged potential of one molecule,
    v_O(q) + 2 v_H(q) sinc(2 pi q r_OH). The solvent region is where the scene would allow a
    water oxygen: farther than the carve radius from every solute heavy atom and outside the
    hydrophobic cores of the membranes. It is rasterized on the simulation grid on sub-planes
    0.5 A apart and averaged over each slice. The band-limit absorptive term and the inelastic
    term use the same molecular density, with no correlation between molecules.
    """

    R_OH = 0.9572
    SUB_DZ = 0.5

    def __init__(self, *a, **k):
        k["water_cache"] = False
        super().__init__(*a, **k)
        self._heavy = None
        self._kern = None
        self._offs = None

    # -------------------------------------------------------------- kernels on the grid
    def _kernels(self, sb):
        if self._kern is not None and self._kern[0] is sb:
            return self._kern[1]
        import torch

        from . import physics as ph

        g = sb.grid
        q = g.q_half
        aa = g.antialias(q)
        sinc = np.sinc(2.0 * q * self.R_OH)            # numpy sinc(x) = sin(pi x)/(pi x)
        kv = (ph.projected_potential_ft(8, q) + 2.0 * ph.projected_potential_ft(1, q) * sinc) * aa
        kv = kv * bonding_factor(WATER_UA, q, sb.bonding)      # same low-q bonding correction as atomic water
        out = {"V": g.tensor(kv)}
        if sb.kernel_a is not None:
            q_cut = g.aa_cutoff - 0.5 * g.aa_taper
            ka = (ph.absorptive_form_factor(8, q_cut, sb.energy, q)
                  + 2.0 * ph.absorptive_form_factor(1, q_cut, sb.energy, q) * sinc) * aa
            out["A"] = g.tensor(ka)
        if sb.kernel_i is not None:
            m = sb.inelastic
            s = m.delocalisation_A
            ki = (m.cross_section(8) + 2.0 * m.cross_section(1)) * np.exp(-2.0 * math.pi ** 2 * s * s * q * q) * aa
            out["Ain"] = g.tensor(ki)
        self.n_w = float(ph.water_number_density(self.sc.cfg["water_density"]))
        self._kern = (sb, {k: v.to(torch.complex64) for k, v in out.items()})
        return self._kern[1]

    # -------------------------------------------------------------- solvent mask
    def _load_heavy(self, z0, z1):
        rmax = float(max(self.sc.cfg["carve_radius"]))
        p, Z, kind = self.sc.solute_atoms(z0 - rmax, z1 + rmax, with_kind=True)
        h = Z > 1
        rad = np.asarray(self.sc.cfg["carve_radius"], np.float32)[kind[h]]
        self._heavy = (p[h].astype(np.float32), rad)

    def _mask(self, zp, g):
        """Boolean (n, n): True where a water oxygen is not allowed on the plane z = zp."""
        import torch

        n, dx = g.n, g.dx
        dev = g.device
        cnt = torch.zeros(n * n, dtype=torch.float32, device=dev)
        p, rad = self._heavy
        dz = p[:, 2] - zp
        sel = np.abs(dz) < rad
        if sel.any():
            rho2 = torch.as_tensor(rad[sel] ** 2 - dz[sel] ** 2, device=dev)
            u = torch.as_tensor(p[sel, :2] / dx, device=dev)
            rpx = int(math.ceil(float(rad.max()) / dx)) + 1
            o = torch.arange(-rpx, rpx + 1, device=dev)
            i0 = torch.round(u).to(torch.int64)
            chunk = max(1, 4_000_000 // (2 * rpx + 1) ** 2)
            for a in range(0, len(u), chunk):
                ix = i0[a:a + chunk, 0:1] + o                     # (N, K)
                iy = i0[a:a + chunk, 1:2] + o
                ddx = (ix.to(torch.float32) - u[a:a + chunk, 0:1]) * dx
                ddy = (iy.to(torch.float32) - u[a:a + chunk, 1:2]) * dx
                d2 = ddx[:, :, None] ** 2 + ddy[:, None, :] ** 2   # (N, K, K)
                hit = (d2 < rho2[a:a + chunk, None, None]).to(torch.float32)
                flat = torch.remainder(ix, n)[:, :, None] * n + torch.remainder(iy, n)[:, None, :]
                cnt.index_add_(0, flat.reshape(-1), hit.reshape(-1))
        occ = (cnt > 0).view(n, n)
        # hydrophobic cores of the nuclear envelope and the vesicles (cellscene._core_mask)
        c = self.sc.cfg
        x = torch.arange(n, device=dev, dtype=torch.float32) * dx
        y = x
        Lx, Ly = self.sc.Lx, self.sc.Ly
        yn = y.cpu().numpy().astype(np.float64)
        X = torch.as_tensor(self.sc.ne_X(yn, zp), dtype=torch.float32, device=dev)
        Xy, Xz = self.sc.ne_grad(yn, zp)
        gg = torch.as_tensor(np.sqrt(1 + Xy ** 2 + Xz ** 2), dtype=torch.float32, device=dev)
        core = float(c["membrane_core"])
        for off in self.sc.ne_offsets:
            d = x[:, None] - (X[None, :] + off)
            d = torch.remainder(d + 0.5 * Lx, Lx) - 0.5 * Lx
            occ |= d.abs() / gg[None, :] < core
        for vx, vy, vz, R in np.asarray(self.sc.ves, np.float64).reshape(-1, 4):
            if abs(zp - vz) > R + core:
                continue
            ddx = torch.remainder(x - vx + 0.5 * Lx, Lx) - 0.5 * Lx
            ddy = torch.remainder(y - vy + 0.5 * Ly, Ly) - 0.5 * Ly
            r = torch.sqrt(ddx[:, None] ** 2 + ddy[None, :] ** 2 + (zp - vz) ** 2)
            occ |= (r - R).abs() < core
        return occ

    def continuum(self, z_lo, z_hi, sb):
        """Half-plane spectra of the continuum water in the slice [z_lo, z_hi)."""
        import torch

        g = sb.grid
        kern = self._kernels(sb)
        m = max(1, int(round((z_hi - z_lo) / self.SUB_DZ)))
        w = torch.zeros((g.n, g.n), dtype=torch.float32, device=g.device)
        for k in range(m):
            w += (~self._mask(z_lo + (k + 0.5) * (z_hi - z_lo) / m, g)).to(torch.float32)
        F = torch.fft.rfft2(w) * (self.n_w * (z_hi - z_lo) / m)
        self.last_water_fraction = float(w.mean()) / m
        return {k: F * v for k, v in kern.items()}

    def iter_slabs(self, z0, z1, slab_A):
        top = np.nextafter(np.float32(z1), np.float32(-np.inf))
        for a, b, pos, Z in self.sc.iter_slabs(z0, z1, slab_A, water=False):
            self._load_heavy(a, b)
            pos = pos.copy()
            pos[:, 2] = np.clip(pos[:, 2], np.float32(z0), top)
            yield pos, Z


STD_AA = {"ALA", "ARG", "ASN", "ASP", "CYS", "GLN", "GLU", "GLY", "HIS", "ILE", "LEU", "LYS", "MET", "PHE",
          "PRO", "SER", "THR", "TRP", "TYR", "VAL"}
STD_NT = {"A", "C", "G", "U", "DA", "DC", "DG", "DT"}
KIND_NAME = {0: "protein", 1: "nucleic", 2: "lipid", 3: "other"}
BEAD_BASE = 300


class BeadScene(ContinuumWaterScene):
    """Row (a): one bead per residue, nucleotide and lipid (cellscene.Scene.beads), in continuum water.

    Bead potential: every bead type carries the orientation-averaged potential of its own atoms
    (hydrogens included) about the bead centre, sum_j v_j(q) sinc(2 pi q r_j), averaged over all
    beads of that type in the scene. The 20 amino acids, the 8 standard nucleotides and POPC are
    types of their own; modified residues and other groups are pooled by kind. The band-limit and
    inelastic terms are built the same way.

    Water: as row (b), but the solvent region is computed from the beads alone, as spheres of
    radius c m^(1/3) (m the bead mass in Da) plus the membrane cores. The one constant c is
    fitted so that the solvent fraction of the whole lamella matches the atomic carve.
    """

    R_BIN = 0.02
    R_MAX = 40.0
    MARGIN = 12.0
    LIPID_BEADS = 7

    def __init__(self, *a, excl_c=None, **k):
        super().__init__(*a, **k)
        self.excl_c = excl_c
        self.fit_info = None
        self._build_profiles()

    # -------------------------------------------------------------- bead types
    @staticmethod
    def _group(name, kind):
        if name in STD_AA or name in STD_NT or name == "POPC":
            return name
        return f"other {KIND_NAME.get(int(kind), 'other')}"

    def _build_profiles(self):
        from . import potential as P

        s, cs = self.sc, self.cs
        edges = np.arange(0.0, self.R_MAX + self.R_BIN, self.R_BIN)
        nb = len(edges) - 1
        gid, H, nbead = {}, [], []

        def gi(g):
            if g not in gid:
                gid[g] = len(gid)
                H.append(np.zeros((100, nb)))
                nbead.append(0.0)
            return gid[g]

        counts = np.bincount(s.inst_type, minlength=len(s.types))
        for ti in np.nonzero(counts)[0]:
            tn, w = s.types[ti], float(counts[ti])
            tpl = s.template(tn)
            b = s.template_beads(tn)
            base, ncopy = tpl["meta"].get("base", tn), int(tpl["meta"].get("n_copies", 1))
            r = np.load(cs.DATA / "templates" / f"{base}_residues.npz")
            ri, nres = r["res_index"].astype(np.int64), len(r["res_name"])
            if ncopy > 1:
                ri = np.concatenate([ri + k * nres for k in range(ncopy)])
            d = np.linalg.norm(tpl["pos"].astype(np.float64) - b["pos"][ri], axis=1)
            gb = np.array([gi(self._group(str(nm), kd)) for nm, kd in zip(b["name"], b["kind"])])
            for g in np.unique(gb):
                nbead[g] += w * float((gb == g).sum())
            ga = gb[ri]
            ib = np.clip((d / self.R_BIN).astype(np.int64), 0, nb - 1)
            Z = tpl["Z"].astype(np.int64)
            for g in np.unique(ga):
                m = ga == g
                np.add.at(H[g], (Z[m], ib[m]), w)
        # lipids: LIPID_BEADS beads per POPC, each a group of neighbouring atoms (k-means on the heavy
        # atoms of the first conformer; each hydrogen joins its heavy atom), so that a lipid bead holds
        # about as many heavy atoms as an average residue. Averaged over the conformers in use.
        from scipy.cluster.vq import kmeans2

        lip = s.lip
        Zl = lip["Z"].astype(np.int64)
        wl = cs.MASS[lip["Z"]].astype(np.float64)
        pos = lip["pos"].astype(np.float64)
        hv = np.nonzero(Zl > 1)[0]
        _, lab_h = kmeans2(pos[0, hv], self.LIPID_BEADS, seed=0, minit="++", iter=50)
        lab = np.empty(len(Zl), np.int64)
        lab[hv] = lab_h
        hh = np.nonzero(Zl == 1)[0]
        d0 = np.linalg.norm(pos[0][hh][:, None, :] - pos[0][hv][None, :, :], axis=2)
        lab[hh] = lab_h[np.argmin(d0, axis=1)]
        K = self.LIPID_BEADS
        msum = np.array([wl[lab == j].sum() for j in range(K)])
        com = np.stack([(pos[:, lab == j] * wl[None, lab == j, None]).sum(1) / msum[j] for j in range(K)], 1)  # (C, K, 3)
        use = np.bincount(np.asarray(s.lipid_conf, np.int64), minlength=len(pos)).astype(np.float64)
        self.lipid_bead_heavy = [int(((lab == j) & (Zl > 1)).sum()) for j in range(K)]
        for j in range(K):
            g = gi(f"POPC {j + 1}")
            m = lab == j
            for c in np.nonzero(use)[0]:
                d = np.linalg.norm(pos[c, m] - com[c, j], axis=1)
                np.add.at(H[g], (Zl[m], np.clip((d / self.R_BIN).astype(np.int64), 0, nb - 1)), use[c])
            nbead[g] += use.sum()
        # all lipid beads of the scene, sorted by z
        R = s.lipid_rot.astype(np.float64)
        LP = np.einsum("nij,nkj->nki", R, com[np.asarray(s.lipid_conf, np.int64)]) + s.lipid_origin[:, None, :]
        LP = LP.reshape(-1, 3)
        LP[:, 0] %= s.Lx
        LP[:, 1] %= s.Ly
        o = np.argsort(LP[:, 2], kind="stable")
        self._lip_pos = LP[o].astype(np.float32)
        self._lip_j = np.tile(np.arange(K), len(R))[o]
        self._lip_mass = msum[self._lip_j].astype(np.float32)
        rc = 0.5 * (edges[1:] + edges[:-1])
        self.groups = sorted(gid, key=gid.get)
        self.code_of = {}
        self.bead_counts = {}
        for name in self.groups:
            k = gid[name]
            code = BEAD_BASE + k
            prof = {}
            for e in np.nonzero(H[k].sum(1))[0]:
                nz = np.nonzero(H[k][e])[0]
                prof[int(e)] = (rc[nz], H[k][e, nz] / nbead[k])
            P.PROFILES[code] = prof
            self.code_of[name] = code
            self.bead_counts[name] = nbead[k]
        self.extra_species = tuple(self.code_of.values())

    def _codes(self, B):
        names = B["names"]
        kinds = B["kind"]
        std = np.array([self.code_of.get(n, -1) if (n in STD_AA or n in STD_NT) else -1 for n in names], np.int64)
        c = std[B["name_id"].astype(np.int64)] if len(names) else np.zeros(0, np.int64)
        oth = np.array([self.code_of.get(f"other {KIND_NAME[k]}", -1) for k in range(4)], np.int64)
        c = np.where(c >= 0, c, oth[np.minimum(kinds.astype(np.int64), 3)])
        if (c < 0).any():
            raise ValueError("bead type without a profile")
        return c

    def beads(self, z0, z1):
        """All beads with z0 <= z < z1: (pos float32 (N, 3), code int64, mass float32)."""
        B = self.sc.beads(z0, z1, lipids=False)
        a, b = np.searchsorted(self._lip_pos[:, 2], [z0, z1])
        lc = np.array([self.code_of[f"POPC {j + 1}"] for j in range(self.LIPID_BEADS)], np.int64)
        pos = np.concatenate([B["pos"].astype(np.float32), self._lip_pos[a:b]])
        code = np.concatenate([self._codes(B), lc[self._lip_j[a:b]]])
        mass = np.concatenate([B["mass"].astype(np.float32), self._lip_mass[a:b]])
        return pos, code, mass

    # -------------------------------------------------------------- solvent mask from beads
    def _load_heavy(self, z0, z1):
        p, _, m = self.beads(z0 - self.MARGIN, z1 + self.MARGIN)
        self._beads_mask = (p, np.cbrt(m).astype(np.float32))

    def _mask(self, zp, g):
        if self.excl_c is None:
            self.fit_exclusion(g)
        p, m3 = self._beads_mask
        self._heavy = (p, (self.excl_c * m3).astype(np.float32))
        return super()._mask(zp, g)

    def fit_exclusion(self, g, n_planes=16, z0=None, z1=None):
        """Fit c so that the bead solvent fraction matches the atomic carve on n_planes planes."""
        import time

        t0 = time.time()
        z0 = 0.0 if z0 is None else z0
        z1 = float(self.sc.Lz) if z1 is None else z1
        zs = [float(z) for z in np.linspace(z0, z1, n_planes + 2)[1:-1]]
        atomic = []
        beads = []
        for zp in zs:
            ContinuumWaterScene._load_heavy(self, zp - 1.0, zp + 1.0)
            atomic.append(float((~ContinuumWaterScene._mask(self, zp, g)).float().mean()))
            p, _, m = self.beads(zp - self.MARGIN, zp + self.MARGIN)
            beads.append((p, np.cbrt(m).astype(np.float32)))
        target = float(np.mean(atomic))

        def frac(c):
            f = []
            for zp, (p, m3) in zip(zs, beads):
                self._heavy = (p, (c * m3).astype(np.float32))
                f.append(float((~ContinuumWaterScene._mask(self, zp, g)).float().mean()))
            return float(np.mean(f))

        lo, hi = 0.2, 1.5
        for _ in range(12):
            mid = 0.5 * (lo + hi)
            if frac(mid) > target:
                lo = mid
            else:
                hi = mid
        self.excl_c = 0.5 * (lo + hi)
        self.fit_info = dict(c=self.excl_c, water_fraction_atomic=target, water_fraction_beads=frac(self.excl_c),
                             planes=list(zs), seconds=time.time() - t0)
        return self.fit_info

    def iter_slabs(self, z0, z1, slab_A):
        n = int(math.ceil((z1 - z0) / slab_A - 1e-9))
        edges = z0 + slab_A * np.arange(n + 1)
        edges[-1] = z1
        for k in range(n):
            a, b = float(edges[k]), float(edges[k + 1])
            p, code, m = self.beads(a - self.MARGIN, b + self.MARGIN)
            self._beads_mask = (p, np.cbrt(m).astype(np.float32))
            sel = (p[:, 2] >= a) & (p[:, 2] < b)
            yield p[sel], code[sel]
