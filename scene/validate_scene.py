"""Checks on a built scene, with numbers.

    python validate_scene.py NAME [--cache] [--depth 8000]

--cache reads and writes the on-disk water cache of the scene.  --depth is the thickness (A) of the lamella used
for the composition statistics (default: the whole 800 nm).  Writes figs/<NAME>_validation.json and .png.
"""
import json
import sys
import time
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numba as nb
import numpy as np
from scipy.spatial import cKDTree

from cellscene import AMU_A3_TO_G_CM3, MASS, MGML_TO_DA_A3, REG_VES, Scene

name = sys.argv[1]
depth = float(sys.argv[sys.argv.index("--depth") + 1]) if "--depth" in sys.argv else None
sc = Scene.load(name, water_cache="--cache" in sys.argv)
depth = sc.Lz if depth is None else depth
figs = Path(__file__).parent / "figs"
out = dict(scene=name, footprint_A=[sc.Lx, sc.Ly, sc.Lz])
t_start = time.time()


def say(*a):
    print(f"[{time.time() - t_start:6.0f}s]", *a, flush=True)


@nb.njit(cache=True)
def _pair_hist(pos, ids, n_macro, Lx, Ly, zlo, zhi, rmax, nbins):
    """Histogram of distances between heavy atoms of different instances (periodic x, y).

    Row 0: macromolecule-macromolecule, 1: macromolecule-lipid, 2: lipid-lipid.  Also the minimum per row.
    """
    ncx = max(3, int(Lx / rmax))
    ncy = max(3, int(Ly / rmax))
    ncz = max(1, int((zhi - zlo) / rmax))
    cx, cy, cz = Lx / ncx, Ly / ncy, (zhi - zlo) / ncz
    n = pos.shape[0]
    cid = np.empty(n, np.int64)
    counts = np.zeros(ncx * ncy * ncz + 1, np.int64)
    for j in range(n):
        ix = int(pos[j, 0] / cx) % ncx
        iy = int(pos[j, 1] / cy) % ncy
        iz = min(max(int((pos[j, 2] - zlo) / cz), 0), ncz - 1)
        cid[j] = (iz * ncy + iy) * ncx + ix
        counts[cid[j] + 1] += 1
    start = np.cumsum(counts)
    fill = start[:-1].copy()
    order = np.empty(n, np.int64)
    for j in range(n):
        order[fill[cid[j]]] = j
        fill[cid[j]] += 1
    hist = np.zeros((3, nbins), np.int64)
    dmin = np.full(3, 1e9)
    for i in range(n):
        ix = int(pos[i, 0] / cx) % ncx
        iy = int(pos[i, 1] / cy) % ncy
        iz = min(max(int((pos[i, 2] - zlo) / cz), 0), ncz - 1)
        li = ids[i] >= n_macro
        for dz in range(-1, 2):
            jz = iz + dz
            if jz < 0 or jz >= ncz:
                continue
            for dy in range(-1, 2):
                jy = (iy + dy) % ncy
                for dx in range(-1, 2):
                    jx = (ix + dx) % ncx
                    c = (jz * ncy + jy) * ncx + jx
                    for b in range(start[c], start[c + 1]):
                        j = order[b]
                        if j <= i or ids[j] == ids[i]:
                            continue
                        ex = pos[j, 0] - pos[i, 0]
                        ex -= Lx * np.round(ex / Lx)
                        ey = pos[j, 1] - pos[i, 1]
                        ey -= Ly * np.round(ey / Ly)
                        ez = pos[j, 2] - pos[i, 2]
                        d = np.sqrt(ex * ex + ey * ey + ez * ez)
                        if d < rmax:
                            k = int(li) + int(ids[j] >= n_macro)
                            hist[k, int(d / rmax * nbins)] += 1
                            if d < dmin[k]:
                                dmin[k] = d
    return hist, dmin


# ------------------------------------------------------------------ A. slabs, seams in the stream, seeds
z0, z1 = sc.lamella(250.0)
pos, Z = sc.atoms(z0, z1, lamella=(z0, z1))
n_sol = len(sc.atoms(z0, z1, water=False)[1])
A = {}
for dz in (2.0, 3.7):
    n, bad_z, bad_xy = 0, 0, 0
    csum = np.zeros(3)
    for za, zb, p, zz in sc.iter_slabs(z0, z1, dz):
        n += len(zz)
        zc = np.clip(p[:, 2], z0, np.nextafter(np.float32(z1), np.float32(0)))
        bad_z += int(np.sum((zc < np.float32(za)) | (zc >= np.float32(zb)))) if zb < z1 else int(np.sum(zc < np.float32(za)))
        bad_xy += int(np.sum((p[:, 0] < 0) | (p[:, 0] >= sc.Lx) | (p[:, 1] < 0) | (p[:, 1] >= sc.Ly)))
        csum += p.sum(0, dtype=np.float64)
    A[f"dz_{dz}"] = dict(atoms_in_slabs=n, atoms_direct=int(len(Z)), atoms_outside_their_slab=bad_z, atoms_outside_cell_xy=bad_xy,
                         coordinate_sum_mismatch=float(np.abs(csum - pos.sum(0, dtype=np.float64)).max()))
n_w = sum(len(zz) for *_, zz in sc.iter_slabs(z0, z1, 25.0, solutes=False))
n_s = sum(len(zz) for *_, zz in sc.iter_slabs(z0, z1, 25.0, water=False))
A["solutes_only_plus_water_only_minus_both"] = int(n_s + n_w - len(Z))
A["hydrogens_outside_lamella_faces"] = int(np.sum((pos[:, 2] < z0) | (pos[:, 2] >= z1)))
A["max_distance_outside_faces_A"] = float(max(z0 - pos[:, 2].min(), pos[:, 2].max() - z1, 0.0))
# the same call twice gives the same atoms (bitwise)
sc2 = Scene.load(name)
ic = sc.water_generator().chunk_range(z0, z1, margin=0)[1]
A["water_chunk_bitwise_reproducible"] = bool(np.array_equal(sc.water_chunk(ic), sc2.water_chunk(ic)))
# another water seed: same solutes, different water
p1, Z1 = sc2.atoms(z0, z1, water_seed=1, lamella=(z0, z1))
A["water_seed_1"] = dict(solute_atoms_identical=bool(np.array_equal(p1[:n_sol], pos[:n_sol]) and np.array_equal(Z1[:n_sol], Z[:n_sol])),
                         water_atoms_seed0=int(len(Z) - n_sol), water_atoms_seed1=int(len(Z1) - n_sol))
out["stream"] = A
say("stream checks", json.dumps(A))

# ------------------------------------------------------------------ B. overlaps in the 25 nm lamella
sp, sZ, sk, sid = sc.solute_atoms(z0, z1, with_kind=True, with_ids=True)
hv = sZ > 1
rmax, nb_ = 4.0, 40
hist, dmin = _pair_hist(np.ascontiguousarray(sp[hv], np.float64), sid[hv], len(sc.inst_t), sc.Lx, sc.Ly, z0, z1, rmax, nb_)
edges = np.linspace(0, rmax, nb_ + 1)
B = dict(heavy_atoms=int(hv.sum()), macromolecule_instances=int(len(np.unique(sid[hv & (sid < len(sc.inst_t))]))), lipids=int(len(np.unique(sid[sid >= len(sc.inst_t)]))))
for k, lab in enumerate(("macromolecule_macromolecule", "macromolecule_lipid", "lipid_lipid")):
    B[lab] = dict(min_distance_A=float(dmin[k]), pairs_below_2A=int(hist[k, :20].sum()), pairs_below_2p5A=int(hist[k, :25].sum()),
                  pairs_below_3A=int(hist[k, :30].sum()), pairs_below_3p5A=int(hist[k, :35].sum()))
# water against solutes
wp = pos[n_sol:]
O = wp[Z[n_sol:] == 8].astype(np.float64)
tree = cKDTree(np.column_stack([sp[hv, 0] % sc.Lx, sp[hv, 1] % sc.Ly, sp[hv, 2] - z0 + 50.0]), boxsize=[sc.Lx, sc.Ly, 1e5])
Oq = np.column_stack([O[:, 0], O[:, 1], O[:, 2] - z0 + 50.0])
inner = (O[:, 2] > z0 + 5) & (O[:, 2] < z1 - 5)
d, j = tree.query(Oq[inner], k=1, workers=-1)
kk = sk[hv][j]
B["water_oxygen_to_solute_heavy_atom_min_A"] = {lab: float(d[kk == q].min()) for q, lab in ((0, "protein"), (1, "nucleic_acid"), (2, "lipid")) if np.any(kk == q)}
B["carve_radius_A"] = list(sc.cfg["carve_radius"][:3])
B["water_fraction_within_3p5A_of_solute"] = float(np.mean(d < 3.5))
out["overlaps_25nm_lamella"] = B
say("overlap checks", json.dumps(B))
del pos, Z, p1, Z1, sp, sZ, sk, sid, tree, Oq, O

# ------------------------------------------------------------------ C. composition by compartment
zlo, zhi = sc.lamella(depth)
nreg = REG_VES + len(sc.ves)
g = 8.0
gx, gy = (np.arange(int(sc.Lx / g)) + 0.5) * g, (np.arange(int(sc.Ly / g)) + 0.5) * g
vol = np.zeros(nreg)
for z in np.arange(zlo + g / 2, zhi, g):
    r = sc.region_of(gx[:, None], gy[None, :], z)
    vol += np.bincount(r.ravel(), minlength=nreg) * (sc.Lx / len(gx)) * (sc.Ly / len(gy)) * g
mass = np.zeros((nreg, 4))        # protein, nucleic acid, lipid, water
elem = np.zeros(64)
elem_w = np.zeros(64)
prof = []
gen = sc.water_generator()
zb = zlo
while zb < zhi:
    ze = min(zb + gen.chunk_dz, zhi)
    p, zz, kk = sc.solute_atoms(zb, ze, with_kind=True)
    r = sc.region_of(p[:, 0], p[:, 1], p[:, 2])
    np.add.at(mass, (r, np.minimum(kk, 2)), MASS[zz])
    elem += np.bincount(zz, minlength=64)
    ms = MASS[zz].sum()
    p, zz = sc.water_atoms(zb, ze, lamella=(zlo, zhi))
    Ow = p[zz == 8]
    r = sc.region_of(Ow[:, 0], Ow[:, 1], Ow[:, 2])
    mass[:, 3] += np.bincount(r, minlength=nreg) * 18.015
    elem_w += np.bincount(zz, minlength=64)
    prof.append((0.5 * (zb + ze), (ms + len(Ow) * 18.015) / (sc.Lx * sc.Ly * (ze - zb)) * AMU_A3_TO_G_CM3, ms / (ms + len(Ow) * 18.015)))
    zb = ze
    if len(prof) % 8 == 0:
        say(f"composition pass z = {zb:.0f}")
names = ["nucleus", "NE lumen", "cytoplasm"] + [f"vesicle {k}" for k in range(len(sc.ves))]
C = dict(depth_A=depth, compartments={})
for r in range(nreg):
    if vol[r] == 0:
        continue
    C["compartments"][names[r]] = dict(
        volume_fraction=float(vol[r] / vol.sum()), protein_mg_mL=float(mass[r, 0] / vol[r] / MGML_TO_DA_A3),
        nucleic_acid_mg_mL=float(mass[r, 1] / vol[r] / MGML_TO_DA_A3), lipid_mg_mL=float(mass[r, 2] / vol[r] / MGML_TO_DA_A3),
        water_g_cm3=float(mass[r, 3] / vol[r] * AMU_A3_TO_G_CM3), total_g_cm3=float(mass[r].sum() / vol[r] * AMU_A3_TO_G_CM3),
        solute_mass_fraction=float(mass[r, :3].sum() / mass[r].sum()))
tot = mass.sum(0)
V = sc.Lx * sc.Ly * (zhi - zlo)
ea = elem + elem_w
C["overall"] = dict(density_g_cm3=float(tot.sum() / V * AMU_A3_TO_G_CM3), atoms=int(ea.sum()), atoms_per_A3=float(ea.sum() / V),
                    water_molecules=int(elem_w[8]), solute_mass_fraction=float(tot[:3].sum() / tot.sum()),
                    mass_fraction=dict(protein=float(tot[0] / tot.sum()), nucleic_acid=float(tot[1] / tot.sum()), lipid=float(tot[2] / tot.sum()), water=float(tot[3] / tot.sum())),
                    atom_fraction={s: float(ea[z] / ea.sum()) for z, s in ((1, "H"), (6, "C"), (7, "N"), (8, "O"), (15, "P"), (16, "S"))},
                    element_mass_fraction={s: float(ea[z] * MASS[z] / (ea * MASS).sum()) for z, s in ((1, "H"), (6, "C"), (7, "N"), (8, "O"), (15, "P"), (16, "S"))},
                    other_elements={str(z): int(ea[z]) for z in np.nonzero(ea)[0] if z not in (1, 6, 7, 8, 15, 16)})
prof = np.array(prof)
C["density_profile_g_cm3"] = dict(min=float(prof[:, 1].min()), max=float(prof[:, 1].max()), mean=float(prof[:, 1].mean()))
out["composition"] = C
out["water_generation_log"] = sc.log.get("water_chunks", [])[:4]
(figs / f"{name}_validation.json").write_text(json.dumps(out, indent=1))
say(json.dumps(C, indent=1))

# ------------------------------------------------------------------ figure
fig, ax = plt.subplots(1, 3, figsize=(17, 4.6))
ax[0].plot(prof[:, 0] / 10, prof[:, 1], "k-", label="total density")
ax[0].set_xlabel("z (nm)")
ax[0].set_ylabel("density (g/cm$^3$), 12.7 nm blocks")
a2 = ax[0].twinx()
a2.plot(prof[:, 0] / 10, prof[:, 2], color="tab:blue")
a2.set_ylabel("solute mass fraction", color="tab:blue")
ax[0].set_title(f"{name}: density along the beam direction")
lab = [n for n, v in zip(names, vol) if v > 0]
x = np.arange(len(lab))
bot = np.zeros(len(lab))
for k, (nm, col) in enumerate((("protein", "tab:orange"), ("nucleic acid", "tab:green"), ("lipid", "tab:purple"), ("water", "tab:blue"))):
    v = np.array([mass[r, k] / vol[r] * AMU_A3_TO_G_CM3 for r in range(nreg) if vol[r] > 0])
    ax[1].bar(x, v, bottom=bot, color=col, label=nm)
    bot += v
ax[1].set_xticks(x)
ax[1].set_xticklabels(lab, rotation=30, ha="right", fontsize=8)
ax[1].set_ylabel("mass density (g/cm$^3$)")
ax[1].legend(fontsize=8, ncol=4, loc="lower center")
ax[1].set_title("composition by compartment")
c = 0.5 * (edges[1:] + edges[:-1])
shell = 4 * np.pi * c ** 2 * (edges[1] - edges[0])
for k, (nm, col) in enumerate((("macromolecule - macromolecule", "tab:orange"), ("macromolecule - lipid", "tab:green"), ("lipid - lipid", "tab:purple"))):
    ax[2].step(c, hist[k] / max(hist[k].sum(), 1) / shell * shell[-1], where="mid", color=col, label=f"{nm} (min {dmin[k]:.2f} A)")
ax[2].set_xlabel("distance between heavy atoms of different instances (A)")
ax[2].set_ylabel("pairs per shell volume (normalised)")
ax[2].legend(fontsize=8)
ax[2].set_title("closest approach of neighbouring instances, 25 nm lamella")
fig.tight_layout()
fig.savefig(figs / f"{name}_validation.png", dpi=120)
say("done")
