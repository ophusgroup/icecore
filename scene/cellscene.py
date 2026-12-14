"""Seeded atomic model of an 800 nm slab of cell (nuclear envelope, chromatin, cytoplasm, vitreous water).

See README.md.  Units Angstrom; z is the beam direction (0 .. Lz); x and y are periodic.

    from cellscene import Scene
    sc = Scene.load("cell1000")                      # built once with: python build_scene.py cell1000 1000
    z0, z1 = sc.lamella(1000.0)                      # 100 nm lamella centred on the mid-plane
    for za, zb, pos, Z in sc.iter_slabs(z0, z1, dz=2.0):
        ...                                          # pos float32 (N, 3), Z uint8 (N,)
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import time
from pathlib import Path

os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.expanduser(os.environ.get("ICECORE_DATA", "~/data/icecore")), "scene", "numba_cache"))

import numba as nb
import numpy as np
from scipy.spatial import cKDTree

DATA = Path(os.environ.get("ICECORE_DATA", "~/data/icecore")).expanduser() / "scene"
AMU_A3_TO_G_CM3 = 1.66053907
MASS = np.zeros(64)
MASS[[1, 6, 7, 8, 9, 11, 12, 15, 16, 17, 19, 20, 25, 26, 30, 34]] = [1.008, 12.011, 14.007, 15.999, 18.998, 22.990, 24.305, 30.974,
                                                                 32.06, 35.45, 39.098, 40.078, 54.938, 55.845, 65.38, 78.971]
MGML_TO_DA_A3 = 6.02214e-4   # 1 mg/mL = 6.022e-4 Da / A^3

REG_NUC, REG_LUMEN, REG_CYTO, REG_VES = 0, 1, 2, 3   # vesicle k has region id 3 + k

SOLUBLE_WEIGHTS = {  # relative copy numbers of the small soluble pool
    "ubiquitin": 3.0, "thioredoxin": 2.0, "calmodulin": 2.0, "cyclophilin_A": 3.0, "tRNA": 4.0, "TIM_dimer": 2.0,
    "eEF1A": 3.0, "enolase_dimer": 2.0, "GAPDH_tetramer": 2.0, "aldolase_tetramer": 1.5, "LDH_tetramer": 1.5,
    "HSP90_dimer": 1.5, "G_actin": 3.0, "tubulin_dimer": 1.5,
}


def default_config(Lx: float = 2000.0, Ly: float | None = None, seed: int = 0) -> dict:
    """Scene parameters.  Standard footprints: 2000 A (large images), 1000 A (benchmark), 500 A (prototype).

    Objects on the mid-plane (z = Lz/2), so that every nested lamella contains them: one vesicle, the reference
    ribosome, 20S proteasome and nucleosome, and for footprints of 1800 A or more the middle of the microtubule.
    """
    Ly = Lx if Ly is None else Ly
    f = Lx / 2000.0
    if Lx >= 1800:
        geo = dict(
            ne_x0=0.42 * Lx, ne_sag=0.20 * Lx, ne_lumen=300.0,
            # (x/Lx, y/Ly, z, outer diameter); the first one sits on the mid-plane
            vesicles=[(0.675, 0.30, 4000.0, 500.0), (0.80, 0.74, 2300.0, 700.0), (0.74, 0.55, 6300.0, 420.0), (0.80, 0.10, 800.0, 560.0)],
            # one finite microtubule: its middle is at (x, y, z); azimuth is measured in the lamella plane from +y,
            # tilt is out of the plane (towards +z), and it bends on a circle of radius bend_radius
            microtubule=dict(x=0.8625, y=0.50, z=4000.0, length=0.975 * Ly, tilt_deg=18.0, azimuth_deg=-8.0, bend_radius=6000.0, bend_roll_deg=145.0),
            references=[("ribosome_80S", 0.64, 0.75), ("proteasome_20S", 0.665, 0.54), ("nucleosome", 0.16, 0.50)],
        )
    else:
        geo = dict(
            ne_x0=0.33 * Lx, ne_sag=0.10 * Lx, ne_lumen=200.0 if Lx >= 900 else 100.0,
            vesicles=[(0.74, 0.27, 4000.0, 0.44 * Lx), (0.74, 0.70, 2300.0, 0.42 * Lx), (0.74, 0.30, 6300.0, 0.40 * Lx)],
            microtubule=dict(x=0.76, y=0.50, z=3350.0, length=0.975 * Ly, tilt_deg=15.0, azimuth_deg=6.0, bend_radius=6000.0, bend_roll_deg=145.0),
            references=[("ribosome_80S", 0.74, 0.76), ("proteasome_20S", 0.60, 0.52), ("nucleosome", 0.09, 0.50)],
        )
    cfg = dict(
        Lx=float(Lx), Ly=float(Ly), Lz=8000.0, seed=int(seed),
        # --- water (see water.py) ---
        water_density=0.94, water_seed=int(seed), water_steps=20, water_sigma_thermal=0.05,
        # water is removed within these distances (A) of solute heavy atoms: protein, nucleic acid, lipid, other
        # (calibrated so the displaced water matches the partial specific volumes, see calibrate_carve.py)
        carve_radius=[2.15, 1.95, 2.15, 2.15], membrane_core=12.0,
        # --- concentrations ---
        conc_cytoplasm_mgml=250.0,        # all macromolecules in the cytoplasm
        conc_nucleus_protein_mgml=100.0,  # soluble protein in the nucleoplasm
        conc_chromatin_mgml=120.0,        # nucleosomes + DNA in the nucleoplasm
        conc_lumen_mgml=80.0,             # perinuclear space and vesicle interiors (small proteins only)
        ribosome_per_um3=5000.0,          # free ribosomes in the cytoplasm
        bound_ribosome_per_um2=350.0,     # on the outer nuclear membrane
        proteasome26_per_um3=400.0,
        proteasome20_per_um3=400.0,
        # --- nuclear envelope: lumen-centre surface x = X(y, z); ne_sag = how far it recedes at z = 0 and z = Lz ---
        ne_wave_y=40.0 * f, ne_wave_z=30.0, ne_wave_z_period=3000.0,
        # --- filaments ---
        n_actin=int(round(10 * f * f)) + 2, actin_protomers=[54, 36, 27],
        # --- numerics ---
        occ_voxel=3.5, membrane_halfwidth=27.0, lipid_area=65.16, lipid_pivot=12.0, bilayer_half=20.0,
        zpad=220.0,
    )
    cfg.update(geo)
    return cfg


# =============================================================================================
# numba kernels
# =============================================================================================
@nb.njit(cache=True)
def _collides(grid, pts, R, t, inv, z0):
    nx, ny, nz = grid.shape
    for i in range(pts.shape[0]):
        x = R[0, 0] * pts[i, 0] + R[0, 1] * pts[i, 1] + R[0, 2] * pts[i, 2] + t[0]
        y = R[1, 0] * pts[i, 0] + R[1, 1] * pts[i, 1] + R[1, 2] * pts[i, 2] + t[1]
        z = R[2, 0] * pts[i, 0] + R[2, 1] * pts[i, 1] + R[2, 2] * pts[i, 2] + t[2]
        iz = int(math.floor((z - z0) * inv[2]))
        if iz < 0 or iz >= nz:
            continue
        ix = int(math.floor(x * inv[0])) % nx
        iy = int(math.floor(y * inv[1])) % ny
        if grid[ix, iy, iz] != 0:
            return True
    return False


@nb.njit(cache=True)
def _stamp(grid, pts, R, t, inv, z0):
    nx, ny, nz = grid.shape
    for i in range(pts.shape[0]):
        x = R[0, 0] * pts[i, 0] + R[0, 1] * pts[i, 1] + R[0, 2] * pts[i, 2] + t[0]
        y = R[1, 0] * pts[i, 0] + R[1, 1] * pts[i, 1] + R[1, 2] * pts[i, 2] + t[1]
        z = R[2, 0] * pts[i, 0] + R[2, 1] * pts[i, 1] + R[2, 2] * pts[i, 2] + t[2]
        iz = int(math.floor((z - z0) * inv[2]))
        ix = int(math.floor(x * inv[0]))
        iy = int(math.floor(y * inv[1]))
        for dz in range(-1, 2):
            jz = iz + dz
            if jz < 0 or jz >= nz:
                continue
            for dx in range(-1, 2):
                jx = (ix + dx) % nx
                for dy in range(-1, 2):
                    grid[jx, (iy + dy) % ny, jz] = 1


@nb.njit(cache=True)
def _rand_rot():
    u1 = np.random.random()
    u2 = np.random.random() * 2 * math.pi
    u3 = np.random.random() * 2 * math.pi
    a = math.sqrt(1 - u1)
    b = math.sqrt(u1)
    qx = a * math.sin(u2)
    qy = a * math.cos(u2)
    qz = b * math.sin(u3)
    qw = b * math.cos(u3)
    R = np.empty((3, 3))
    R[0, 0] = 1 - 2 * (qy * qy + qz * qz)
    R[0, 1] = 2 * (qx * qy - qz * qw)
    R[0, 2] = 2 * (qx * qz + qy * qw)
    R[1, 0] = 2 * (qx * qy + qz * qw)
    R[1, 1] = 1 - 2 * (qx * qx + qz * qz)
    R[1, 2] = 2 * (qy * qz - qx * qw)
    R[2, 0] = 2 * (qx * qz - qy * qw)
    R[2, 1] = 2 * (qy * qz + qx * qw)
    R[2, 2] = 1 - 2 * (qx * qx + qy * qy)
    return R


@nb.njit(cache=True)
def _rsa(grid, pts, inv, z0, Lx, Ly, zlo, zhi, rgrid, rinv, rz0, allowed, n_target, max_trials, seed, out_R, out_t, out_reg):
    """Random sequential insertion of one template; returns the number placed."""
    np.random.seed(seed)
    n = 0
    rnx, rny, rnz = rgrid.shape
    t = np.empty(3)
    for trial in range(max_trials):
        if n >= n_target:
            break
        t[0] = np.random.random() * Lx
        t[1] = np.random.random() * Ly
        t[2] = zlo + np.random.random() * (zhi - zlo)
        rx = int(t[0] * rinv[0]) % rnx
        ry = int(t[1] * rinv[1]) % rny
        rz = min(max(int((t[2] - rz0) * rinv[2]), 0), rnz - 1)
        reg = rgrid[rx, ry, rz]
        if not allowed[reg]:
            continue
        R = _rand_rot()
        if _collides(grid, pts, R, t, inv, z0):
            continue
        _stamp(grid, pts, R, t, inv, z0)
        out_R[n] = R
        out_t[n] = t
        out_reg[n] = reg
        n += 1
    return n


@nb.njit(parallel=True, cache=True)
def _lipid_atoms(conf, cid, origin, rot, sel, Lx, Ly, out):
    na = conf.shape[1]
    for a in nb.prange(sel.shape[0]):
        i = sel[a]
        c = cid[i]
        for k in range(na):
            px = conf[c, k, 0]
            py = conf[c, k, 1]
            pz = conf[c, k, 2]
            out[a * na + k, 0] = (rot[i, 0, 0] * px + rot[i, 0, 1] * py + rot[i, 0, 2] * pz + origin[i, 0]) % Lx
            out[a * na + k, 1] = (rot[i, 1, 0] * px + rot[i, 1, 1] * py + rot[i, 1, 2] * pz + origin[i, 1]) % Ly
            out[a * na + k, 2] = rot[i, 2, 0] * px + rot[i, 2, 1] * py + rot[i, 2, 2] * pz + origin[i, 2]


@nb.njit(cache=True)
def _accum2d(img, u, v, w, inv_u, inv_v, u0, v0, wrap_u, wrap_v):
    nu, nv = img.shape
    for i in range(u.shape[0]):
        a = int(math.floor((u[i] - u0) * inv_u))
        b = int(math.floor((v[i] - v0) * inv_v))
        if wrap_u:
            a %= nu
        elif a < 0 or a >= nu:
            continue
        if wrap_v:
            b %= nv
        elif b < 0 or b >= nv:
            continue
        img[a, b] += w[i]


@nb.njit(parallel=True, cache=True)
def _carve(O, sol, rad, Lx, Ly, zlo, zhi, cell, keep):
    """keep[i] = False for every water oxygen within rad[j] of solute heavy atom j (periodic x, y)."""
    ncx = max(3, int(Lx / cell))
    ncy = max(3, int(Ly / cell))
    ncz = max(1, int((zhi - zlo) / cell))
    cx = Lx / ncx
    cy = Ly / ncy
    cz = (zhi - zlo) / ncz
    m = sol.shape[0]
    cid = np.empty(m, np.int64)
    counts = np.zeros(ncx * ncy * ncz + 1, np.int64)
    for j in range(m):
        ix = int(sol[j, 0] / cx) % ncx
        iy = int(sol[j, 1] / cy) % ncy
        iz = min(max(int((sol[j, 2] - zlo) / cz), 0), ncz - 1)
        c = (iz * ncy + iy) * ncx + ix
        cid[j] = c
        counts[c + 1] += 1
    start = np.cumsum(counts)
    fill = start[:-1].copy()
    order = np.empty(m, np.int64)
    for j in range(m):
        order[fill[cid[j]]] = j
        fill[cid[j]] += 1
    hx = 0.5 * Lx
    hy = 0.5 * Ly
    for i in nb.prange(O.shape[0]):
        x = O[i, 0]
        y = O[i, 1]
        z = O[i, 2]
        ix = int(x / cx) % ncx
        iy = int(y / cy) % ncy
        iz = int((z - zlo) / cz)
        hit = False
        for dz in range(-1, 2):
            jz = iz + dz
            if jz < 0 or jz >= ncz or hit:
                continue
            for dy in range(-1, 2):
                jy = (iy + dy) % ncy
                if hit:
                    break
                for dx in range(-1, 2):
                    jx = (ix + dx) % ncx
                    c = (jz * ncy + jy) * ncx + jx
                    for b in range(start[c], start[c + 1]):
                        j = order[b]
                        ex = sol[j, 0] - x
                        if ex > hx:
                            ex -= Lx
                        elif ex < -hx:
                            ex += Lx
                        ey = sol[j, 1] - y
                        if ey > hy:
                            ey -= Ly
                        elif ey < -hy:
                            ey += Ly
                        ez = sol[j, 2] - z
                        if ex * ex + ey * ey + ez * ez < rad[j] * rad[j]:
                            hit = True
                            break
                    if hit:
                        break
        if hit:
            keep[i] = False


@nb.njit(parallel=True, cache=True)
def _core_mask(O, Lx, Ly, x0, zc, R, wy, wz, wzp, off_lo, off_hi, ves, core, keep):
    """keep[i] = False for water oxygens inside the hydrophobic core of any membrane."""
    tp = 2 * math.pi
    for i in nb.prange(O.shape[0]):
        if not keep[i]:
            continue
        x = O[i, 0]
        y = O[i, 1]
        z = O[i, 2]
        X = x0 - (z - zc) ** 2 / (2 * R) + wy * math.cos(tp * y / Ly + 0.7) + wz * math.sin(tp * z / wzp + 1.3)
        Xy = -wy * tp / Ly * math.sin(tp * y / Ly + 0.7)
        Xz = -(z - zc) / R + wz * tp / wzp * math.cos(tp * z / wzp + 1.3)
        g = math.sqrt(1 + Xy * Xy + Xz * Xz)
        for off in (off_lo, off_hi):
            dx = x - (X + off)
            dx = (dx + 0.5 * Lx) % Lx - 0.5 * Lx
            if abs(dx) / g < core:
                keep[i] = False
        for k in range(ves.shape[0]):
            dx = (x - ves[k, 0] + 0.5 * Lx) % Lx - 0.5 * Lx
            dy = (y - ves[k, 1] + 0.5 * Ly) % Ly - 0.5 * Ly
            dz = z - ves[k, 2]
            if abs(math.sqrt(dx * dx + dy * dy + dz * dz) - ves[k, 3]) < core:
                keep[i] = False


def _attached_h(pos, Z):
    """Number of hydrogens attached to each atom (0 for the hydrogens): every H belongs to its nearest heavy atom."""
    nh = np.zeros(len(Z), np.uint8)
    h = Z == 1
    if h.any() and (~h).any():
        hv = np.nonzero(~h)[0]
        _, j = cKDTree(pos[hv]).query(pos[h])
        np.add.at(nh, hv[j], 1)
    return nh


# =============================================================================================
# geometry helpers
# =============================================================================================
def _rot_from_axis(u, ang):
    u = np.asarray(u, float) / np.linalg.norm(u)
    K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
    return np.eye(3) + math.sin(ang) * K + (1 - math.cos(ang)) * K @ K


def _rot_a_to_b(a, b):
    a = np.asarray(a, float) / np.linalg.norm(a)
    b = np.asarray(b, float) / np.linalg.norm(b)
    v = np.cross(a, b)
    s = np.linalg.norm(v)
    c = a @ b
    if s < 1e-9:
        if c > 0:
            return np.eye(3)
        p = np.cross(a, [1.0, 0, 0])
        if np.linalg.norm(p) < 1e-6:
            p = np.cross(a, [0, 1.0, 0])
        return _rot_from_axis(p, math.pi)
    return _rot_from_axis(v / s, math.atan2(s, c))


def _tangent_frames(n, rng):
    """For unit normals n (N,3): rotation matrices with columns (e1, e2, n), random azimuth."""
    N = len(n)
    ref = np.where(np.abs(n[:, [2]]) < 0.9, np.array([[0, 0, 1.0]]), np.array([[1.0, 0, 0]]))
    e1 = np.cross(ref, n)
    e1 /= np.linalg.norm(e1, axis=1, keepdims=True)
    e2 = np.cross(n, e1)
    a = rng.uniform(0, 2 * np.pi, N)[:, None]
    f1 = np.cos(a) * e1 + np.sin(a) * e2
    f2 = np.cross(n, f1)
    return np.stack([f1, f2, n], axis=2)


def _relax2d(p, box, r0, iters=10):
    """Push apart points closer than r0 on a periodic 2D box (blue-noise-like arrangement)."""
    p = p % box
    for _ in range(iters):
        tree = cKDTree(p, boxsize=box)
        pairs = tree.query_pairs(r0, output_type="ndarray")
        if len(pairs) == 0:
            break
        d = p[pairs[:, 1]] - p[pairs[:, 0]]
        d -= box * np.round(d / box)
        r = np.linalg.norm(d, axis=1) + 1e-9
        push = (0.5 * 0.6 * (r0 - r) / r)[:, None] * d
        np.add.at(p, pairs[:, 1], push)
        np.add.at(p, pairs[:, 0], -push)
        p %= box
    return p


def _relax_sphere(u, r0_ang, iters=10):
    for _ in range(iters):
        tree = cKDTree(u)
        pairs = tree.query_pairs(r0_ang, output_type="ndarray")
        if len(pairs) == 0:
            break
        d = u[pairs[:, 1]] - u[pairs[:, 0]]
        r = np.linalg.norm(d, axis=1) + 1e-12
        push = (0.5 * 0.6 * (r0_ang - r) / r)[:, None] * d
        np.add.at(u, pairs[:, 1], push)
        np.add.at(u, pairs[:, 0], -push)
        u /= np.linalg.norm(u, axis=1, keepdims=True)
    return u


# =============================================================================================
class Scene:
    def __init__(self, cfg: dict, name: str):
        self.cfg = cfg
        self.name = name
        self.Lx, self.Ly, self.Lz = cfg["Lx"], cfg["Ly"], cfg["Lz"]
        self.templates = {}
        self.lip = None
        self._load_lipid_library()
        self.types: list[str] = []
        self.inst_type = np.zeros(0, np.int32)
        self.inst_R = np.zeros((0, 3, 3), np.float32)
        self.inst_t = np.zeros((0, 3), np.float64)
        self.inst_region = np.zeros(0, np.int16)
        self.inst_role: list[str] = []
        self.lipid_origin = np.zeros((0, 3), np.float32)
        self.lipid_rot = np.zeros((0, 3, 3), np.float32)
        self.lipid_conf = np.zeros(0, np.uint8)
        self.lipid_membrane = np.zeros(0, np.int16)
        self.membranes: list[dict] = []
        self.log: dict = {}
        self._water = None
        self._wchunks = {}
        self._scene_hash = None
        self.water_cache = False   # set True to keep carved water chunks on disk (about 27 GB per seed at 2000 A)
        # nuclear-envelope radius of curvature from the sag
        self.ne_R = (0.5 * self.Lz) ** 2 / (2.0 * cfg["ne_sag"])
        self.ves = [(fx * self.Lx, fy * self.Ly, z, 0.5 * d - cfg["bilayer_half"]) for fx, fy, z, d in cfg["vesicles"]]

    # ------------------------------------------------------------------ templates
    def template(self, name: str):
        if name not in self.templates:
            d = np.load(DATA / "templates" / f"{name}.npz")
            meta = json.loads(str(d["meta"]))
            pos = d["pos"].astype(np.float32)
            Z = d["Z"]
            self.templates[name] = dict(pos=pos, Z=Z, kind=d["kind"], meta=meta, heavy=np.ascontiguousarray(pos[Z > 1].astype(np.float64)))
        return self.templates[name]

    def template_nh(self, name: str):
        """Attached hydrogens per atom of a template (uint8, 0 for the hydrogens themselves)."""
        tpl = self.template(name)
        if "nh" not in tpl:
            tpl["nh"] = _attached_h(tpl["pos"], tpl["Z"])
        return tpl["nh"]

    def template_beads(self, name: str):
        """One bead per residue of a template: centre of mass in the template frame, residue name, kind, mass."""
        tpl = self.template(name)
        if "beads" not in tpl:
            base, ncopy = tpl["meta"].get("base", name), int(tpl["meta"].get("n_copies", 1))
            f = DATA / "templates" / f"{base}_residues.npz"
            if not f.exists():
                raise FileNotFoundError(f"{f} is missing; make it with: python -I templates.py {DATA} --residues {base}")
            r = np.load(f)
            ri, nres = r["res_index"].astype(np.int64), len(r["res_name"])
            if ncopy > 1:
                ri = np.concatenate([ri + k * nres for k in range(ncopy)])
            assert len(ri) == len(tpl["Z"]), f"residue table of {base} does not match the template"
            n = nres * ncopy
            w = MASS[tpl["Z"]]
            msum = np.bincount(ri, weights=w, minlength=n)
            com = np.stack([np.bincount(ri, weights=w * tpl["pos"][:, a], minlength=n) / np.maximum(msum, 1e-9) for a in range(3)], 1)
            tpl["beads"] = dict(pos=com, name=np.tile(r["res_name"], ncopy), kind=np.tile(r["res_kind"], ncopy).astype(np.uint8),
                                mass=msum.astype(np.float32), n_heavy=np.bincount(ri, weights=tpl["Z"] > 1, minlength=n).astype(np.int32))
        return tpl["beads"]

    def add_template(self, name, pos, Z, kind, meta):
        pos = np.asarray(pos, np.float32)
        meta = dict(meta)
        meta.update(name=name, mass_da=float(MASS[Z].sum()), n_atoms=int(len(Z)), radius=float(np.sqrt((pos.astype(np.float64) ** 2).sum(1)).max()))
        self.templates[name] = dict(pos=pos, Z=Z, kind=kind, meta=meta, heavy=np.ascontiguousarray(pos[Z > 1].astype(np.float64)))
        return self.templates[name]

    def _load_lipid_library(self):
        d = np.load(DATA / "templates" / "lipids_POPC.npz")
        self.lip = dict(pos=d["pos"].astype(np.float32), Z=d["Z"], meta=json.loads(str(d["meta"])))
        self.lip["nh"] = _attached_h(self.lip["pos"][0], self.lip["Z"])

    # ------------------------------------------------------------------ nuclear envelope
    def ne_X(self, y, z):
        c = self.cfg
        zc = 0.5 * self.Lz
        return (c["ne_x0"] - (z - zc) ** 2 / (2 * self.ne_R) + c["ne_wave_y"] * np.cos(2 * np.pi * y / self.Ly + 0.7)
                + c["ne_wave_z"] * np.sin(2 * np.pi * z / c["ne_wave_z_period"] + 1.3))

    def ne_grad(self, y, z):
        c = self.cfg
        zc = 0.5 * self.Lz
        Xy = -c["ne_wave_y"] * 2 * np.pi / self.Ly * np.sin(2 * np.pi * y / self.Ly + 0.7)
        Xz = -(z - zc) / self.ne_R + c["ne_wave_z"] * 2 * np.pi / c["ne_wave_z_period"] * np.cos(2 * np.pi * z / c["ne_wave_z_period"] + 1.3)
        return Xy, Xz

    @property
    def ne_offsets(self):
        h = 0.5 * self.cfg["ne_lumen"] + self.cfg["bilayer_half"]
        return (-h, +h)   # inner nuclear membrane, outer nuclear membrane (bilayer mid-surfaces, offset along x)

    def region_of(self, x, y, z):
        """Compartment id of points (membranes themselves are handled by the occupancy grid)."""
        x = np.asarray(x) % self.Lx
        X = self.ne_X(y, z)
        lo, hi = self.ne_offsets
        reg = np.where(x < X + lo, REG_NUC, np.where(x < X + hi, REG_LUMEN, REG_CYTO)).astype(np.uint8)
        for k, (vx, vy, vz, vr) in enumerate(self.ves):
            dx = (x - vx + 0.5 * self.Lx) % self.Lx - 0.5 * self.Lx
            dy = (y - vy + 0.5 * self.Ly) % self.Ly - 0.5 * self.Ly
            reg = np.where(dx * dx + dy * dy + (z - vz) ** 2 < vr * vr, REG_VES + k, reg)
        return reg

    def membrane_distance(self, x, y, z):
        """Smallest distance (A) from points to any bilayer mid-surface (approximate for the sheets)."""
        x = np.asarray(x) % self.Lx
        X = self.ne_X(y, z)
        Xy, Xz = self.ne_grad(y, z)
        g = np.sqrt(1 + Xy ** 2 + Xz ** 2)
        d = np.full(np.broadcast(x, y, z).shape, 1e9)
        for off in self.ne_offsets:
            dx = x - (X + off)
            dx = (dx + 0.5 * self.Lx) % self.Lx - 0.5 * self.Lx
            d = np.minimum(d, np.abs(dx) / g)
        for vx, vy, vz, vr in self.ves:
            dx = (x - vx + 0.5 * self.Lx) % self.Lx - 0.5 * self.Lx
            dy = (y - vy + 0.5 * self.Ly) % self.Ly - 0.5 * self.Ly
            d = np.minimum(d, np.abs(np.sqrt(dx * dx + dy * dy + (z - vz) ** 2) - vr))
        return d

    # ------------------------------------------------------------------ grids
    def _make_grids(self):
        c = self.cfg
        v = c["occ_voxel"]
        nx = int(round(self.Lx / v))
        ny = int(round(self.Ly / v))
        self.z0 = -c["zpad"]
        nz = int(math.ceil((self.Lz + 2 * c["zpad"]) / v))
        self.vox = np.array([self.Lx / nx, self.Ly / ny, v])
        self.inv = 1.0 / self.vox
        self.grid = np.zeros((nx, ny, nz), np.uint8)
        xs = (np.arange(nx) + 0.5) * self.vox[0]
        ys = (np.arange(ny) + 0.5) * self.vox[1]
        X2, Y2 = np.meshgrid(xs, ys, indexing="ij")
        hw = c["membrane_halfwidth"]
        for iz in range(nz):
            z = self.z0 + (iz + 0.5) * v
            self.grid[:, :, iz] = self.membrane_distance(X2, Y2, z) < hw
        # coarse region grid
        rv = 16.0
        rnx = int(round(self.Lx / rv))
        rny = int(round(self.Ly / rv))
        rnz = int(math.ceil((self.Lz + 2 * c["zpad"]) / rv))
        self.rvox = np.array([self.Lx / rnx, self.Ly / rny, rv])
        xs = (np.arange(rnx) + 0.5) * self.rvox[0]
        ys = (np.arange(rny) + 0.5) * self.rvox[1]
        zs = self.z0 + (np.arange(rnz) + 0.5) * rv
        X3, Y3, Z3 = np.meshgrid(xs, ys, zs, indexing="ij")
        self.rgrid = self.region_of(X3, Y3, Z3).astype(np.uint8)
        vol = np.bincount(self.rgrid.ravel(), minlength=REG_VES + len(self.ves)) * float(np.prod(self.rvox))
        self.region_volume = vol   # A^3, includes the z padding and the membranes' own volume
        # volume inside the slab only, for reporting
        inside = (zs > 0) & (zs < self.Lz)
        self.region_volume_slab = np.bincount(self.rgrid[:, :, inside].ravel(), minlength=REG_VES + len(self.ves)) * float(np.prod(self.rvox))

    # ------------------------------------------------------------------ instances
    def _type_id(self, name):
        if name not in self.types:
            self.types.append(name)
        return self.types.index(name)

    def _append(self, name, R, t, region, role):
        R = np.asarray(R, np.float32).reshape(-1, 3, 3)
        t = np.asarray(t, np.float64).reshape(-1, 3)
        n = len(t)
        self.inst_type = np.concatenate([self.inst_type, np.full(n, self._type_id(name), np.int32)])
        self.inst_R = np.concatenate([self.inst_R, R])
        self.inst_t = np.concatenate([self.inst_t, t])
        self.inst_region = np.concatenate([self.inst_region, np.broadcast_to(np.asarray(region, np.int16), (n,))])
        self.inst_role += [role] * n

    def place_fixed(self, name, R, t, role, check=True):
        tpl = self.template(name)
        R = np.asarray(R, np.float64)
        t = np.asarray(t, np.float64)
        if check and _collides(self.grid, tpl["heavy"], R, t, self.inv, self.z0):
            return False
        _stamp(self.grid, tpl["heavy"], R, t, self.inv, self.z0)
        self._append(name, R, t, int(self.region_of(t[0], t[1], t[2])), role)
        return True

    def place_random(self, name, n_target, regions, seed, role="random", zrange=None, max_trials=None):
        if n_target <= 0:
            return 0
        tpl = self.template(name)
        allowed = np.zeros(256, np.bool_)
        allowed[list(regions)] = True
        out_R = np.empty((n_target, 3, 3))
        out_t = np.empty((n_target, 3))
        out_reg = np.empty(n_target, np.int16)
        rad = min(tpl["meta"]["radius"], self.cfg["zpad"] - 20.0)
        zlo, zhi = zrange if zrange is not None else (-rad, self.Lz + rad)
        max_trials = max_trials or 400 * n_target + 20000
        n = _rsa(self.grid, tpl["heavy"], self.inv, self.z0, self.Lx, self.Ly, zlo, zhi, self.rgrid, 1.0 / self.rvox, self.z0,
                 allowed, n_target, max_trials, seed, out_R, out_t, out_reg)
        self._append(name, out_R[:n], out_t[:n], out_reg[:n], role)
        return n

    # ------------------------------------------------------------------ membranes
    def _add_lipids(self, origin, normal, membrane_id, rng):
        nconf = self.lip["pos"].shape[0]
        rot = _tangent_frames(normal, rng).astype(np.float32)
        self.lipid_origin = np.concatenate([self.lipid_origin, origin.astype(np.float32)])
        self.lipid_rot = np.concatenate([self.lipid_rot, rot])
        self.lipid_conf = np.concatenate([self.lipid_conf, rng.integers(0, nconf, len(origin)).astype(np.uint8)])
        self.lipid_membrane = np.concatenate([self.lipid_membrane, np.full(len(origin), membrane_id, np.int16)])

    def build_membranes(self, rng):
        c = self.cfg
        A = c["lipid_area"]
        a_hex = math.sqrt(2 * A / math.sqrt(3))
        zpad = c["zpad"]
        # ---- nuclear envelope sheets: parametrised by (y, s), s = arc length along z
        zz = np.linspace(-zpad, self.Lz + zpad, 4001)
        yy = np.linspace(0, self.Ly, 65)[:-1]
        Xy, Xz = self.ne_grad(yy[None, :], zz[:, None])
        g = np.sqrt(1 + Xy ** 2 + Xz ** 2).mean(1)
        s_of_z = np.concatenate([[0], np.cumsum(0.5 * (g[1:] + g[:-1]) * np.diff(zz))])
        Ls = s_of_z[-1]
        for off, label in zip(self.ne_offsets, ("inner_nuclear_membrane", "outer_nuclear_membrane")):
            mid = len(self.membranes)
            n_tot = 0
            for sign in (+1, -1):
                ncol = int(round(self.Ly / a_hex))
                nrow = int(round(Ls / (a_hex * math.sqrt(3) / 2)))
                iy, isr = np.meshgrid(np.arange(ncol), np.arange(nrow), indexing="ij")
                p = np.stack([(iy + 0.5 * (isr % 2)) * self.Ly / ncol, (isr + 0.5) * Ls / nrow], axis=-1).reshape(-1, 2)
                p += rng.normal(0, 2.5, p.shape)
                p = _relax2d(p, np.array([self.Ly, Ls]), 7.6, iters=12)
                y = p[:, 0]
                z = np.interp(p[:, 1], s_of_z, zz)
                X = self.ne_X(y, z) + off
                gy, gz = self.ne_grad(y, z)
                n = np.stack([np.ones_like(y), -gy, -gz], axis=1)
                n /= np.linalg.norm(n, axis=1, keepdims=True)
                origin = np.stack([X, y, z], axis=1)
                self._add_lipids(origin, sign * n, mid, rng)
                n_tot += len(origin)
            self.membranes.append(dict(id=mid, kind="sheet", name=label, x_offset=off, n_lipids=n_tot,
                                       surface="x = ne_X(y, z) + x_offset"))
        # ---- vesicles
        d = c["lipid_pivot"]
        for k, (vx, vy, vz, vr) in enumerate(self.ves):
            mid = len(self.membranes)
            n_tot = 0
            for sign in (+1, -1):
                N = int(round(4 * np.pi * (vr + sign * d) ** 2 / A))
                i = np.arange(N) + 0.5
                phi = np.pi * (1 + 5 ** 0.5) * i
                ct = 1 - 2 * i / N
                st = np.sqrt(1 - ct * ct)
                u = np.stack([st * np.cos(phi), st * np.sin(phi), ct], axis=1)
                u += rng.normal(0, 2.5 / vr, u.shape)
                u /= np.linalg.norm(u, axis=1, keepdims=True)
                u = _relax_sphere(u, 7.6 / (vr + sign * d), iters=12)
                Rr = _rot_from_axis(rng.normal(size=3), rng.uniform(0, 2 * np.pi))
                u = u @ Rr.T
                origin = np.array([vx, vy, vz]) + vr * u
                self._add_lipids(origin, sign * u, mid, rng)
                n_tot += N
            self.membranes.append(dict(id=mid, kind="vesicle", name=f"vesicle_{k}", centre=[vx, vy, vz], radius_mid=vr,
                                       outer_diameter=2 * (vr + c["bilayer_half"]), n_lipids=n_tot))

    # ------------------------------------------------------------------ filaments
    def build_microtubule(self):
        """Place one finite, tilted and gently bent microtubule as individual tubulin dimers.

        13 protofilaments, 3-start lattice with a seam (3JAR).  The centre line is a circular arc; every dimer is
        a rigid instance of the template tubulin_dimer with role "microtubule".  Returns a status string.
        """
        c = self.cfg
        m = c["microtubule"]
        d = np.load(DATA / "templates" / "tubulin_dimer_mtframe.npz")
        meta = json.loads(str(d["meta"]))
        a_mt = d["pos"].astype(np.float64)
        tpl = self.template("tubulin_dimer")
        a_c = tpl["pos"].astype(np.float64)
        # rigid transform from the centred template to the microtubule frame (axis = z through the origin)
        ca, cb = a_c.mean(0), a_mt.mean(0)
        U, _, Vt = np.linalg.svd((a_c - ca).T @ (a_mt - cb))
        Q = Vt.T @ np.diag([1.0, 1.0, np.sign(np.linalg.det(Vt.T @ U.T))]) @ U.T
        q0 = cb - Q @ ca
        assert np.abs(a_c @ Q.T + q0 - a_mt).max() < 0.05
        q0[2] -= a_mt[:, 2].mean()
        r_wall = float(np.sqrt(a_mt[:, 0] ** 2 + a_mt[:, 1] ** 2).mean())
        kap = 1.0 / m["bend_radius"] if m.get("bend_radius") else 0.0
        rep = meta["dimer_repeat"] * (1.0 + 1.25 * r_wall * kap)     # stretched so the inside of the bend keeps its spacing
        length = min(m["length"], (self.Ly - 40.0) / math.cos(math.radians(m["tilt_deg"])))
        n_dim = max(2, int(length / rep))
        th = math.copysign(2 * math.pi / 13, meta["lateral_angle_deg"])
        rise = math.copysign(1.5 * rep / 13, meta["lateral_rise"])
        s_all = np.array([p * rise + k * rep for p in range(13) for k in range(n_dim)])
        p_all = np.array([p for p in range(13) for k in range(n_dim)])
        s_all -= 0.5 * (s_all.min() + s_all.max())
        Rd = np.empty((len(s_all), 3, 3))
        td = np.empty((len(s_all), 3))
        for i, (p, sv) in enumerate(zip(p_all, s_all)):
            Rb = _rot_from_axis([0, 1, 0], kap * sv)                 # bend: rotation about local y
            Rl = Rb @ _rot_from_axis([0, 0, 1], p * th)
            cl = np.array([(1 - math.cos(kap * sv)) / kap, 0.0, math.sin(kap * sv) / kap]) if kap else np.array([0.0, 0.0, sv])
            Rd[i] = Rl @ Q
            td[i] = Rl @ q0 + cl

        def frame(az, tilt, roll):
            dv = np.array([math.sin(az) * math.cos(tilt), math.cos(az) * math.cos(tilt), math.sin(tilt)])
            u = np.array([math.cos(az), -math.sin(az), 0.0])
            e1 = math.cos(roll) * u + math.sin(roll) * np.cross(dv, u)
            return np.column_stack([e1, np.cross(dv, e1), dv])

        az0, tilt, roll0 = (math.radians(m[k]) for k in ("azimuth_deg", "tilt_deg", "bend_roll_deg"))
        tries = [(dx, az, roll) for az in (az0, 0.5 * az0, 0.0) for roll in (roll0, roll0 + math.pi)
                 for dx in [0.0] + [sg * 15.0 * k for k in range(1, 11) for sg in (1, -1)]]
        for dx, az, roll in tries:
            G = frame(az, tilt, roll)
            R = G @ Rd
            t = td @ G.T + np.array([m["x"] * self.Lx + dx, m["y"] * self.Ly, m["z"]])
            if np.any(self.region_of(t[:, 0], t[:, 1], t[:, 2]) != REG_CYTO):
                continue
            if any(_collides(self.grid, tpl["heavy"], R[i], t[i], self.inv, self.z0) for i in range(len(t))):
                continue
            for i in range(len(t)):
                _stamp(self.grid, tpl["heavy"], R[i], t[i], self.inv, self.z0)
            self._append("tubulin_dimer", R, t, np.full(len(t), REG_CYTO, np.int16), "microtubule")
            self.log["microtubule"] = dict(dimers=int(len(t)), dimers_per_protofilament=int(n_dim), length=float(n_dim * rep), dimer_repeat=float(rep),
                                           azimuth_deg=math.degrees(az), tilt_deg=math.degrees(tilt), bend_radius=m.get("bend_radius"),
                                           middle=[m["x"] * self.Lx + dx, m["y"] * self.Ly, m["z"]])
            return f"{len(t)} dimers, {n_dim * rep / 10:.0f} nm long, x shift {dx:.0f} A, azimuth {math.degrees(az):.0f} deg, tilt {math.degrees(tilt):.0f} deg"
        return "NOT PLACED (no room)"

    def build_actin(self, n_prot):
        d = np.load(DATA / "templates" / "actin_protomer_fframe.npz")
        meta = json.loads(str(d["meta"]))
        pos = d["pos"].astype(np.float64)
        Z, kind = d["Z"], d["kind"]
        out = np.empty((n_prot, len(pos), 3), np.float32)
        for k in range(n_prot):
            out[k] = pos @ _rot_from_axis([0, 0, 1], k * math.radians(meta["twist_deg"])).T + np.array([0, 0, k * meta["rise"]])
        out = out.reshape(-1, 3)
        out -= out.mean(0)
        name = f"actin_filament_{n_prot}"
        self.add_template(name, out, np.tile(Z, n_prot), np.tile(kind, n_prot),
                          dict(source="8A2T helix", n_protomers=n_prot, base="actin_protomer_fframe", n_copies=n_prot))
        return name

    # ------------------------------------------------------------------ build
    @classmethod
    def build(cls, cfg: dict, name: str, verbose=True, save=True):
        t_start = time.time()
        sc = cls(cfg, name)
        c = cfg
        rng = np.random.default_rng(c["seed"])
        say = (lambda *a: print(f"[{time.time() - t_start:6.1f}s]", *a, flush=True)) if verbose else (lambda *a: None)
        sc._make_grids()
        say("grids", sc.grid.shape, "region volumes (um^3):", np.round(sc.region_volume_slab / 1e12, 5))
        sc.build_membranes(rng)
        say("membranes:", [(m["name"], m["n_lipids"]) for m in sc.membranes])
        zc = 0.5 * sc.Lz
        Lx, Ly = sc.Lx, sc.Ly

        # ---- reference targets on the mid-plane
        for typ, fx, fy in c["references"]:
            R = _rot_from_axis(rng.normal(size=3), rng.uniform(0, 2 * np.pi))
            want = REG_NUC if typ == "nucleosome" else REG_CYTO
            ok = False
            for k in range(400):   # nominal position first, then a growing search on the mid-plane
                rad = 0.0 if k == 0 else 20.0 + 1.5 * k
                ang = rng.uniform(0, 2 * np.pi)
                t = np.array([fx * Lx + rad * math.cos(ang), fy * Ly + rad * math.sin(ang), zc])
                if int(sc.region_of(t[0], t[1], t[2])) != want:
                    continue
                ok = sc.place_fixed(typ, R, t, "reference")
                if ok:
                    break
            say("reference", typ, f"placed at {np.round(t, 1).tolist()}" if ok else "COLLISION")

        # ---- microtubule (finite, tilted, bent)
        say("microtubule:", sc.build_microtubule())

        # ---- actin filaments
        n_act = 0
        for i in range(c["n_actin"]):
            nm = sc.build_actin(c["actin_protomers"][i % len(c["actin_protomers"])])
            tpl = sc.template(nm)
            for attempt in range(300):
                # direction within 35 degrees of the lamella plane
                az = rng.uniform(0, 2 * np.pi)
                el = math.radians(rng.uniform(-35, 35))
                dirv = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
                R = _rot_a_to_b([0, 0, 1], dirv) @ _rot_from_axis([0, 0, 1], rng.uniform(0, 2 * np.pi))
                t = np.array([rng.uniform(0, Lx), rng.uniform(0, Ly), rng.uniform(300, sc.Lz - 300)])
                if int(sc.region_of(t[0], t[1], t[2])) != REG_CYTO:
                    continue
                if sc.place_fixed(nm, R, t, "actin"):
                    n_act += 1
                    break
        say("actin filaments", n_act)

        # ---- membrane-bound ribosomes on the outer nuclear membrane
        rib = sc.template("ribosome_80S")
        ex = np.array(rib["meta"]["exit_dir"])
        area = Ly * (sc.Lz + 2 * 150.0)
        n_bound = int(round(c["bound_ribosome_per_um2"] * area / 1e8))
        nb_ok = 0
        for i in range(n_bound * 30):
            if nb_ok >= n_bound:
                break
            y = rng.uniform(0, Ly)
            z = rng.uniform(-150, sc.Lz + 150)
            gy, gz = sc.ne_grad(y, z)
            n = np.array([1.0, -gy, -gz])
            n /= np.linalg.norm(n)
            p0 = np.array([sc.ne_X(y, z) + sc.ne_offsets[1], y, z])
            R = _rot_a_to_b(ex, -n)
            R = _rot_from_axis(n, rng.uniform(0, 2 * np.pi)) @ R
            placed = False
            prev = None
            for gap in np.arange(260.0, 60.0, -4.0):
                t = p0 + n * gap
                if _collides(sc.grid, rib["heavy"], R, t, sc.inv, sc.z0):
                    break
                prev = t
            if prev is not None and np.linalg.norm(prev - p0) < 200.0:
                placed = sc.place_fixed("ribosome_80S", R, prev, "membrane_bound")
            nb_ok += placed
        say("membrane-bound ribosomes", nb_ok, "of", n_bound)

        # ---- large complexes, random
        seed = c["seed"] * 1000 + 17
        V_cyto = sc.region_volume[REG_CYTO]
        V_nuc = sc.region_volume[REG_NUC]
        counts = {}
        counts["ribosome_80S"] = sc.place_random("ribosome_80S", int(round(c["ribosome_per_um3"] * V_cyto / 1e12)), [REG_CYTO], seed + 1, "free")
        counts["proteasome_26S"] = sc.place_random("proteasome_26S", int(round(c["proteasome26_per_um3"] * V_cyto / 1e12)), [REG_CYTO], seed + 2)
        counts["proteasome_20S"] = sc.place_random("proteasome_20S", int(round(c["proteasome20_per_um3"] * V_cyto / 1e12)), [REG_CYTO], seed + 3)
        say("large complexes", counts)

        # ---- chromatin
        m_tet = sc.template("tetranucleosome")["meta"]["mass_da"]
        m_nuc = sc.template("nucleosome")["meta"]["mass_da"]
        M_chrom = c["conc_chromatin_mgml"] * MGML_TO_DA_A3 * V_nuc
        n_tet = int(round(0.8 * M_chrom / m_tet))
        n_mono = int(round(0.2 * M_chrom / m_nuc))
        counts["tetranucleosome"] = sc.place_random("tetranucleosome", n_tet, [REG_NUC], seed + 4, "chromatin")
        counts["nucleosome"] = sc.place_random("nucleosome", n_mono, [REG_NUC], seed + 5, "chromatin")
        say("chromatin", {k: counts[k] for k in ("tetranucleosome", "nucleosome")}, "targets", n_tet, n_mono)

        # ---- soluble pool, largest first
        names = sorted(SOLUBLE_WEIGHTS, key=lambda k: -sc.template(k)["meta"]["mass_da"])
        wm = sum(SOLUBLE_WEIGHTS[k] * sc.template(k)["meta"]["mass_da"] for k in names)

        def mass_in(regions):
            m = 0.0
            for ti, tn in enumerate(sc.types):
                sel = (sc.inst_type == ti) & np.isin(sc.inst_region, regions)
                m += sel.sum() * sc.template(tn)["meta"]["mass_da"]
            return m

        ves_regs = [REG_VES + k for k in range(len(sc.ves))]
        pools = [("cytoplasm", [REG_CYTO], c["conc_cytoplasm_mgml"], None),
                 ("nucleus", [REG_NUC], c["conc_nucleus_protein_mgml"] + c["conc_chromatin_mgml"], None),
                 ("lumen", [REG_LUMEN] + ves_regs, c["conc_lumen_mgml"], 60e3)]
        for pname, regs, conc, mmax in pools:
            V = sum(sc.region_volume[r] for r in regs)
            M_need = conc * MGML_TO_DA_A3 * V - mass_in(regs)
            use = [k for k in names if mmax is None or sc.template(k)["meta"]["mass_da"] < mmax]
            if pname != "cytoplasm":
                use = [k for k in use if k != "tRNA"]
            wm_p = sum(SOLUBLE_WEIGHTS[k] * sc.template(k)["meta"]["mass_da"] for k in use)
            got = {}
            for j, k in enumerate(use):
                n_t = int(round(SOLUBLE_WEIGHTS[k] * M_need / wm_p))
                got[k] = (sc.place_random(k, n_t, regs, seed + 100 + 37 * j + 1000 * len(pname), "soluble"), n_t)
            say(f"soluble pool {pname}: need {M_need / 1e6:.0f} MDa;", {k: f"{a}/{b}" for k, (a, b) in got.items()})

        sc.log["build_seconds"] = time.time() - t_start
        sc._index()
        if save:
            sc.save()
        say("done:", len(sc.inst_t), "instances,", len(sc.lipid_origin), "lipids")
        return sc

    # ------------------------------------------------------------------ persistence
    @property
    def folder(self):
        return DATA / "scenes" / self.name

    def save(self):
        f = self.folder
        f.mkdir(parents=True, exist_ok=True)
        np.savez(f / "instances.npz", inst_type=self.inst_type, inst_R=self.inst_R, inst_t=self.inst_t, inst_region=self.inst_region,
                 inst_role=np.array(self.inst_role), lipid_origin=self.lipid_origin, lipid_rot=self.lipid_rot,
                 lipid_conf=self.lipid_conf, lipid_membrane=self.lipid_membrane)
        built = {k: v for k, v in self.templates.items() if k.startswith("actin_filament_")}
        for k, v in built.items():
            np.savez(f / f"template_{k}.npz", pos=v["pos"], Z=v["Z"], kind=v["kind"], meta=json.dumps(v["meta"]))
        man = dict(name=self.name, config=self.cfg, types=self.types, membranes=self.membranes, log=self.log,
                   built_templates=list(built), n_instances=int(len(self.inst_t)), n_lipids=int(len(self.lipid_origin)),
                   template_meta={k: self.template(k)["meta"] for k in self.types},
                   conventions="Angstrom; atom = R @ template_atom + t; x,y periodic; z beam direction; lipids in instances.npz")
        (f / "manifest.json").write_text(json.dumps(man, indent=1))

    @classmethod
    def load(cls, name: str, water_cache: bool = False):
        """Load a built scene.  water_cache=True keeps carved water chunks on disk in the scene folder."""
        f = DATA / "scenes" / name
        man = json.loads((f / "manifest.json").read_text())
        sc = cls(man["config"], name)
        d = np.load(f / "instances.npz")
        sc.types = man["types"]
        sc.membranes = man["membranes"]
        sc.log = man.get("log", {})
        sc.inst_type, sc.inst_R, sc.inst_t, sc.inst_region = d["inst_type"], d["inst_R"], d["inst_t"], d["inst_region"]
        sc.inst_role = list(d["inst_role"])
        sc.lipid_origin, sc.lipid_rot, sc.lipid_conf, sc.lipid_membrane = d["lipid_origin"], d["lipid_rot"], d["lipid_conf"], d["lipid_membrane"]
        for k in man["built_templates"]:
            t = np.load(f / f"template_{k}.npz")
            sc.templates[k] = dict(pos=t["pos"], Z=t["Z"], kind=t["kind"], meta=json.loads(str(t["meta"])), heavy=None)
        sc._index()
        sc.water_cache = bool(water_cache)
        return sc

    def manifest(self):
        """Ground truth: one dict per macromolecular instance (lipids are in the arrays lipid_*)."""
        return [dict(id=i, type=self.types[self.inst_type[i]], t=self.inst_t[i].tolist(), R=self.inst_R[i].tolist(),
                     region=int(self.inst_region[i]), role=self.inst_role[i]) for i in range(len(self.inst_t))]

    def instances_of(self, type=None, role=None):
        """Manifest ids of the instances with this template type and/or role ("reference", "bound", "random", ...)."""
        m = np.ones(len(self.inst_t), bool)
        if type is not None:
            m &= self.inst_type == self.types.index(type)
        if role is not None:
            m &= np.array([r == role for r in self.inst_role], bool)
        return np.nonzero(m)[0]

    def lamella(self, thickness):
        """(z_min, z_max) of the lamella of this thickness centred on the mid-plane."""
        return 0.5 * self.Lz - 0.5 * thickness, 0.5 * self.Lz + 0.5 * thickness

    # ------------------------------------------------------------------ atoms
    def _index(self):
        self.inst_radius = np.array([self.template(self.types[t])["meta"]["radius"] for t in self.inst_type]) if len(self.inst_type) else np.zeros(0)

    def solute_atoms(self, z_min, z_max, with_kind=False, lipids=True, macromolecules=True, with_ids=False, instances=None, with_nh=False):
        """All solute atoms with z in [z_min, z_max): positions float32 (wrapped in x, y) and Z uint8.

        with_kind adds the atom class (0 protein, 1 nucleic acid, 2 lipid, 3 other); with_ids adds the owning
        instance (index into the manifest; lipids are numbered after the macromolecules).
        instances restricts the macromolecules to these manifest ids.  with_nh adds the number of attached hydrogens.
        The extra arrays come after (pos, Z) in the order kind, ids, nh.
        """
        P, ZZ, KK, II, NH = [], [], [], [], []
        if macromolecules and len(self.inst_t):
            sel = np.where((self.inst_t[:, 2] + self.inst_radius >= z_min) & (self.inst_t[:, 2] - self.inst_radius < z_max))[0]
            if instances is not None:
                sel = np.intersect1d(sel, np.asarray(instances, np.int64))
            for i in sel:
                tpl = self.template(self.types[self.inst_type[i]])
                p = tpl["pos"] @ self.inst_R[i].T
                z = p[:, 2] + np.float32(self.inst_t[i, 2])
                m = (z >= z_min) & (z < z_max)
                if not m.any():
                    continue
                q = np.empty((int(m.sum()), 3), np.float32)
                q[:, 0] = (p[m, 0] + self.inst_t[i, 0]) % self.Lx
                q[:, 1] = (p[m, 1] + self.inst_t[i, 1]) % self.Ly
                q[:, 2] = z[m]
                P.append(q)
                ZZ.append(tpl["Z"][m])
                if with_kind:
                    KK.append(tpl["kind"][m])
                if with_ids:
                    II.append(np.full(int(m.sum()), i, np.int64))
                if with_nh:
                    NH.append(self.template_nh(self.types[self.inst_type[i]])[m])
        if lipids and len(self.lipid_origin):
            sel = np.where((self.lipid_origin[:, 2] > z_min - 32) & (self.lipid_origin[:, 2] < z_max + 32))[0]
            if len(sel):
                na = self.lip["pos"].shape[1]
                out = np.empty((len(sel) * na, 3), np.float32)
                _lipid_atoms(self.lip["pos"], self.lipid_conf, self.lipid_origin, self.lipid_rot, sel, self.Lx, self.Ly, out)
                Zl = np.tile(self.lip["Z"], len(sel))
                m = (out[:, 2] >= z_min) & (out[:, 2] < z_max)
                P.append(out[m])
                ZZ.append(Zl[m])
                if with_kind:
                    KK.append(np.full(int(m.sum()), 2, np.uint8))
                if with_ids:
                    II.append((len(self.inst_t) + np.repeat(sel, na))[m])
                if with_nh:
                    NH.append(np.tile(self.lip["nh"], len(sel))[m])
        if not P:
            out = (np.zeros((0, 3), np.float32), np.zeros(0, np.uint8))
            if with_kind:
                out += (np.zeros(0, np.uint8),)
            if with_ids:
                out += (np.zeros(0, np.int64),)
            if with_nh:
                out += (np.zeros(0, np.uint8),)
            return out
        out = (np.concatenate(P), np.concatenate(ZZ))
        if with_kind:
            out += (np.concatenate(KK),)
        if with_ids:
            out += (np.concatenate(II),)
        if with_nh:
            out += (np.concatenate(NH),)
        return out

    # ------------------------------------------------------------------ coarse-grained model
    def beads(self, z_min=None, z_max=None, lipids=True, macromolecules=True):
        """Coarse-grained model: one bead per residue, nucleotide and lipid, made from the same instances as the atoms.

        Returns a dict of arrays, one entry per bead:
          pos       float32 (N, 3)  centre of mass (hydrogens included), wrapped in x and y
          name_id   uint16          index into the returned list "names" (residue names such as ALA, G, DA, POPC)
          kind      uint8           0 protein, 1 nucleic acid, 2 lipid, 3 other
          mass      float32         Da
          n_heavy   int32           number of non-hydrogen atoms
          instance  int64           manifest id of the owner (lipids are numbered after the macromolecules)
        Beads are selected whole, by the z of their centre: z_min <= z < z_max (default: everything).
        """
        z_min = -np.inf if z_min is None else z_min
        z_max = np.inf if z_max is None else z_max
        names, name_of = [], {}
        P, NM, KK, MM, HV, II = [], [], [], [], [], []
        if macromolecules and len(self.inst_t):
            lut = {}
            sel = np.where((self.inst_t[:, 2] + self.inst_radius >= z_min) & (self.inst_t[:, 2] - self.inst_radius < z_max))[0]
            for i in sel:
                tn = self.types[self.inst_type[i]]
                b = self.template_beads(tn)
                if tn not in lut:
                    lut[tn] = np.array([name_of.setdefault(str(x), len(name_of)) for x in b["name"]], np.uint16)
                p = b["pos"] @ self.inst_R[i].astype(np.float64).T + self.inst_t[i]
                m = (p[:, 2] >= z_min) & (p[:, 2] < z_max)
                if not m.any():
                    continue
                P.append(p[m])
                NM.append(lut[tn][m])
                KK.append(b["kind"][m])
                MM.append(b["mass"][m])
                HV.append(b["n_heavy"][m])
                II.append(np.full(int(m.sum()), i, np.int64))
        if lipids and len(self.lipid_origin):
            w = MASS[self.lip["Z"]]
            com = (self.lip["pos"].astype(np.float64) * w[None, :, None]).sum(1) / w.sum()
            p = np.einsum("nij,nj->ni", self.lipid_rot.astype(np.float64), com[self.lipid_conf]) + self.lipid_origin
            m = (p[:, 2] >= z_min) & (p[:, 2] < z_max)
            k = int(m.sum())
            P.append(p[m])
            NM.append(np.full(k, name_of.setdefault("POPC", len(name_of)), np.uint16))
            KK.append(np.full(k, 2, np.uint8))
            MM.append(np.full(k, w.sum(), np.float32))
            HV.append(np.full(k, int((self.lip["Z"] > 1).sum()), np.int32))
            II.append(len(self.inst_t) + np.nonzero(m)[0])
        names = [None] * len(name_of)
        for k, v in name_of.items():
            names[v] = k
        if not P:
            return dict(pos=np.zeros((0, 3), np.float32), name_id=np.zeros(0, np.uint16), kind=np.zeros(0, np.uint8), mass=np.zeros(0, np.float32),
                        n_heavy=np.zeros(0, np.int32), instance=np.zeros(0, np.int64), names=names)
        pos = np.concatenate(P)
        pos[:, 0] %= self.Lx
        pos[:, 1] %= self.Ly
        return dict(pos=pos.astype(np.float32), name_id=np.concatenate(NM), kind=np.concatenate(KK), mass=np.concatenate(MM),
                    n_heavy=np.concatenate(HV), instance=np.concatenate(II), names=names)

    # ------------------------------------------------------------------ quick-look projections
    def project(self, z_min, z_max, pixel=2.0, axis="z", slab=None, chunk=127.0, weight="mass", water=False, solutes=True):
        """Projected mass (Da per pixel) of atoms with z in [z_min, z_max).

        axis 'z': image (x, y).  axis 'y': side view (x, z) of atoms with y in slab=(y0, y1).
        """
        nx = int(round(self.Lx / pixel))
        if axis == "z":
            img = np.zeros((nx, int(round(self.Ly / pixel))))
        else:
            img = np.zeros((nx, int(math.ceil((z_max - z_min) / pixel))))
        z = z_min
        while z < z_max:
            z1 = min(z + chunk, z_max)
            pos, Z = self.atoms(z, z1, solutes=solutes, water=water, lamella=(z_min, z_max))
            w = MASS[Z] if weight == "mass" else Z.astype(np.float64)
            if axis == "z":
                _accum2d(img, pos[:, 0], pos[:, 1], w, nx / self.Lx, img.shape[1] / self.Ly, 0.0, 0.0, True, True)
            else:
                if slab is not None:
                    m = (pos[:, 1] >= slab[0]) & (pos[:, 1] < slab[1])
                    pos, w = pos[m], w[m]
                _accum2d(img, pos[:, 0], pos[:, 2], w, nx / self.Lx, 1.0 / pixel, 0.0, z_min, True, False)
            z = z1
        return img

    # ------------------------------------------------------------------ water
    def water_generator(self, seed=None):
        from water import WaterGenerator

        c = self.cfg
        seed = c["water_seed"] if seed is None else int(seed)
        if self._water is None or self._water.seed != seed:
            self._water = WaterGenerator(self.Lx, self.Ly, density=c["water_density"], seed=seed, n_steps=c["water_steps"],
                                         sigma_thermal=c["water_sigma_thermal"], sw_sigma=c.get("water_sw_sigma"))
            self._wchunks = {}
        return self._water

    def water_cache_folder(self, seed=None):
        """Folder of the on-disk water cache for this seed; its name carries a hash of the water settings and the solutes."""
        g = self.water_generator(seed)
        if self._scene_hash is None:
            h = hashlib.sha1()
            for a in (self.inst_type, self.inst_R, self.inst_t, self.lipid_origin, self.lipid_rot, self.lipid_conf):
                h.update(np.ascontiguousarray(a).tobytes())
            self._scene_hash = h.hexdigest()
        c = self.cfg
        key = [self._scene_hash, g.density, g.n_steps, g.sigma_thermal, g.sw_sigma, g.sw_lambda, g.r3cut, g.dt, g.dmax, g.r_oh, g.hoh,
               g.chunk_cells, g.halo_cells, g.jitter_order, g.row_shift, g.skin, list(c["carve_radius"]), c["membrane_core"]]
        tag = hashlib.sha1(json.dumps(key).encode()).hexdigest()[:8]
        return self.folder / f"water_seed{g.seed}_{tag}"

    def water_chunk(self, ic, seed=None):
        """Carved water of generator chunk ic: float32 (3M, 3), rows ordered O, H, H per molecule."""
        gen = self.water_generator(seed)
        if ic in self._wchunks:
            return self._wchunks[ic]
        f = None
        if self.water_cache:
            d = self.water_cache_folder(seed)
            d.mkdir(parents=True, exist_ok=True)
            f = d / f"chunk_{ic:+05d}.npy"
        if f is not None and f.exists():
            atoms = np.load(f)
        else:
            t0 = time.time()
            atoms = gen.chunk_atoms(ic)
            t1 = time.time()
            O = np.ascontiguousarray(atoms[0::3])
            keep = np.ones(len(O), np.bool_)
            zlo, zhi = float(O[:, 2].min()) - 4.0, float(O[:, 2].max()) + 4.0
            c = self.cfg
            sp, sZ, sk = self.solute_atoms(zlo, zhi, with_kind=True)
            hv = sZ > 1
            if hv.any():
                rad = np.asarray(c["carve_radius"], np.float32)[sk[hv]]
                _carve(O, np.ascontiguousarray(sp[hv]), rad, self.Lx, self.Ly, zlo, zhi, 3.0, keep)
            ves = np.array(self.ves, np.float64).reshape(-1, 4)
            lo, hi = self.ne_offsets
            _core_mask(O, self.Lx, self.Ly, c["ne_x0"], 0.5 * self.Lz, self.ne_R, c["ne_wave_y"], c["ne_wave_z"],
                       c["ne_wave_z_period"], lo, hi, ves, c["membrane_core"], keep)
            n_all = len(O)
            atoms = atoms.reshape(-1, 3, 3)[keep].reshape(-1, 3)
            self.log.setdefault("water_chunks", []).append(dict(ic=int(ic), molecules_bulk=int(n_all), molecules_kept=int(keep.sum()),
                                                                seconds_generate=t1 - t0, seconds_carve=time.time() - t1))
            if f is not None:
                np.save(f, atoms)
        if len(self._wchunks) >= 3:
            self._wchunks.pop(next(iter(self._wchunks)))
        self._wchunks[ic] = atoms
        return atoms

    def water_atoms(self, z_min, z_max, seed=None, lamella=None, hydrogens=True):
        """Water atoms assigned to [z_min, z_max).

        A molecule belongs to the lamella if its oxygen has lamella[0] <= z < lamella[1] (default: the range
        itself).  Each atom is assigned to a slab by its own z, clamped into the lamella, so the hydrogens of a
        cut water stay with their oxygen and may lie up to 1 A outside the lamella faces.
        """
        gen = self.water_generator(seed)
        lam0, lam1 = (z_min, z_max) if lamella is None else lamella
        top = np.nextafter(np.float32(lam1), np.float32(-np.inf))
        P = []
        for ic in gen.chunk_range(z_min - 1.1, z_max + 1.1):
            a = self.water_chunk(ic, seed)
            if len(a) == 0:
                continue
            zO = a[0::3, 2]
            mol = (zO >= lam0) & (zO < lam1)
            zk = np.clip(a[:, 2], np.float32(lam0), top)
            m = np.repeat(mol, 3) & (zk >= z_min) & (zk < z_max)
            if not hydrogens:
                m[1::3] = False
                m[2::3] = False
            if m.any():
                idx = np.nonzero(m)[0]
                P.append((a[idx], (idx % 3 == 0)))
        if not P:
            return np.zeros((0, 3), np.float32), np.zeros(0, np.uint8)
        pos = np.concatenate([p for p, _ in P])
        isO = np.concatenate([o for _, o in P])
        return pos, np.where(isO, 8, 1).astype(np.uint8)

    # ------------------------------------------------------------------ the interface used by forward models
    def atoms(self, z_min, z_max, solutes=True, water=True, water_seed=None, lamella=None,
              lipids=True, macromolecules=True, instances=None, hydrogens=True, attached_h=False):
        """All atoms assigned to [z_min, z_max): (pos float32 (N, 3) wrapped in x and y, Z uint8 (N,)).

        With attached_h=True a third array is returned: the number of hydrogens attached to each atom (uint8).
        """
        P, ZZ, NH = [], [], []
        if solutes:
            r = self.solute_atoms(z_min, z_max, lipids=lipids, macromolecules=macromolecules, instances=instances, with_nh=attached_h)
            keep = slice(None) if hydrogens else r[1] > 1
            P.append(r[0][keep])
            ZZ.append(r[1][keep])
            if attached_h:
                NH.append(r[2][keep])
        if water:
            p, Z = self.water_atoms(z_min, z_max, water_seed, lamella, hydrogens)
            P.append(p)
            ZZ.append(Z)
            if attached_h:
                NH.append(np.where(Z == 8, 2, 0).astype(np.uint8))
        if not P:
            e = (np.zeros((0, 3), np.float32), np.zeros(0, np.uint8))
            return e + (np.zeros(0, np.uint8),) if attached_h else e
        pos = np.concatenate(P)
        for a, L in ((0, self.Lx), (1, self.Ly)):      # float32 rounding can land exactly on L
            col = pos[:, a]
            col[(col >= np.float32(L)) | (col < 0)] = 0.0
        out = (pos, np.concatenate(ZZ))
        return out + (np.concatenate(NH),) if attached_h else out

    def iter_slabs(self, z_min, z_max, dz, solutes=True, water=True, water_seed=None,
                   lipids=True, macromolecules=True, instances=None, hydrogens=True, attached_h=False):
        """Yield (z0, z1, pos, Z) for consecutive slabs of thickness dz covering the lamella [z_min, z_max).

        pos is float32 (N, 3) in Angstrom, wrapped into [0, Lx) x [0, Ly); Z is uint8 atomic numbers.
        Solutes are cut atom by atom at the lamella faces, waters by their oxygen position, so the hydrogens of a
        water at a face can lie up to 1 A outside it; they are given to the first or last slab.

        solutes=False gives the water only and water=False the solutes only.  lipids, macromolecules and
        instances (manifest ids) select a subset of the solutes; the water is always carved by the full scene.
        water_seed changes the water (and only the water); the solutes and the carved volume stay fixed.

        United-atom streams: hydrogens=False leaves out every explicit hydrogen (the heavy atoms do not move), and
        attached_h=True yields a fifth item, the number of hydrogens attached to each atom (uint8; 2 for a water
        oxygen, 0 for a hydrogen).
        """
        n = int(math.ceil((z_max - z_min) / dz - 1e-9))
        edges = z_min + dz * np.arange(n + 1)
        edges[-1] = z_max
        block = self.water_generator(water_seed).chunk_dz if water else 128.0
        per = max(1, int(round(block / dz)))
        top = np.nextafter(np.float32(z_max), np.float32(-np.inf))
        for s0 in range(0, n, per):
            s1 = min(s0 + per, n)
            arr = self.atoms(edges[s0], edges[s1], solutes, water, water_seed, (z_min, z_max), lipids, macromolecules, instances,
                             hydrogens, attached_h)
            zk = np.clip(arr[0][:, 2], np.float32(z_min), top)
            order = np.argsort(zk, kind="stable")
            arr = tuple(a[order] for a in arr)
            cut = np.searchsorted(zk[order], edges[s0:s1 + 1].astype(np.float32))
            cut[0], cut[-1] = 0, len(zk)
            for k in range(s1 - s0):
                yield (float(edges[s0 + k]), float(edges[s0 + k + 1])) + tuple(a[cut[k]:cut[k + 1]] for a in arr)
