"""Calibrate the water carve distance so the water displaced by a solute matches its partial specific volume.

A bulk-water overlay removes every water whose oxygen is within d of a solute heavy atom, so the number of waters
displaced is n_water * V(d), with V(d) the volume within d of any heavy atom.  We pick d so V(d) = vbar * M:
protein vbar = 0.73 cm3/g, RNA 0.55, DNA 0.56, POPC 1256 A^3 per lipid (membrane core |z| < 12 A always excluded).
"""
import json
import numpy as np
from scipy.spatial import cKDTree
from pathlib import Path

DATA = Path(__import__("os").environ.get("ICECORE_DATA", "~/data/icecore")).expanduser() / "scene"
A3_PER_DA = 1e24 / 6.02214e23
ds = np.arange(1.6, 3.61, 0.1)


def excluded_volume(heavy, vox=0.6, pad=4.0):
    lo = heavy.min(0) - pad
    n = np.ceil((heavy.max(0) + pad - lo) / vox).astype(int)
    tree = cKDTree(heavy)
    vol = np.zeros(len(ds))
    for ix in range(n[0]):   # slab by slab to bound memory
        Y, Z = np.meshgrid(np.arange(n[1]), np.arange(n[2]), indexing="ij")
        pts = np.stack([np.full(Y.size, ix), Y.ravel(), Z.ravel()], 1) * vox + lo + vox / 2
        dist, _ = tree.query(pts, distance_upper_bound=pad)
        vol += (dist[None, :] < ds[:, None]).sum(1)
    return vol * vox ** 3


out = {}
for name, vbar in [("ubiquitin", 0.73), ("GAPDH_tetramer", 0.73), ("HSP90_dimer", 0.73), ("tRNA", 0.55)]:
    d = np.load(DATA / "templates" / f"{name}.npz")
    meta = json.loads(str(d["meta"]))
    heavy = d["pos"][d["Z"] > 1].astype(float)
    V = excluded_volume(heavy)
    target = vbar * A3_PER_DA * meta["mass_da"]
    dstar = float(np.interp(target, V, ds))
    out[name] = dstar
    print(f"{name:16s} M={meta['mass_da']/1e3:7.1f} kDa  target V={target:9.0f} A^3  d*={dstar:.2f} A   V(2.4)={np.interp(2.4, ds, V):.0f} V(2.8)={np.interp(2.8, ds, V):.0f}")

# nucleosome: DNA and protein separately with their own vbar, check a mixed target
d = np.load(DATA / "templates" / "nucleosome.npz")
Zt, kind, pos = d["Z"], d["kind"], d["pos"].astype(float)
import sys; sys.path.insert(0, str(Path(__file__).parent))
from templates import MASS
m_na = MASS[Zt][kind == 1].sum(); m_pr = MASS[Zt][kind != 1].sum()
V = excluded_volume(pos[(Zt > 1) & (kind == 1)])
out["DNA_in_nucleosome"] = float(np.interp(0.56 * A3_PER_DA * m_na, V, ds))
print(f"nucleosome DNA   M={m_na/1e3:7.1f} kDa  d*={out['DNA_in_nucleosome']:.2f} A (isolated DNA part)")

# POPC bilayer patch (periodic), core |z| < 12 A always excluded
lp = np.load(DATA / "templates" / "lipids_POPC.npz")
meta = json.loads(str(lp["meta"]))
box = meta["box"]
# rebuild the patch from the original file to keep the true lateral packing
names, xyz = [], []
zmid = None
for line in open(DATA / "lipid" / "popc72" / "popc72-c36npt.pdb"):
    if line.startswith("ATOM") and line[17:21].strip() == "POPC":
        names.append(line[12:16].strip()); xyz.append([float(line[30:38]), float(line[38:46]), float(line[46:54])])
names = np.array(names); xyz = np.array(xyz)
xyz[:, 2] -= xyz[names == "P1"][:, 2].mean()
heavy = xyz[np.array([n[0] != "H" for n in names])]
tiles = np.concatenate([heavy + np.array([i * box, j * box, 0]) for i in (-1, 0, 1) for j in (-1, 0, 1)])
tree = cKDTree(tiles)
vox = 0.6
g = np.arange(vox / 2, box, vox)
zs = np.arange(-34, 34, vox) + vox / 2
X, Y, Zg = np.meshgrid(g, g, zs, indexing="ij")
pts = np.stack([X.ravel(), Y.ravel(), Zg.ravel()], 1) - np.array([box / 2, box / 2, 0])
dist, _ = tree.query(pts, distance_upper_bound=4.0)
core = np.abs(pts[:, 2]) < 12.0
Vl = np.array([((dist < dd) | core).sum() for dd in ds]) * vox ** 3 * (box / (len(g) * vox)) ** 2 / 72
out["POPC"] = float(np.interp(1256.0, Vl, ds))
print(f"POPC bilayer     target 1256 A^3/lipid  d*={out['POPC']:.2f} A   V(2.4)={np.interp(2.4, ds, Vl):.0f} V(2.8)={np.interp(2.8, ds, Vl):.0f}")
json.dump(out, open(DATA / "templates" / "carve_calibration.json", "w"), indent=1)
