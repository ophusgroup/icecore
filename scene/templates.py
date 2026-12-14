"""Build hydrogenated atomic templates from downloaded PDB entries and the POPC bilayer.

Run (reads untrusted downloads, so use -I and pass the data folder):
    python -I templates.py ~/data/icecore/scene [name ...]

Each template is saved to <data>/templates/<name>.npz with
    pos   float32 (N, 3)  Angstrom, centred on the centre of mass
    Z     uint8   (N,)    atomic numbers (hydrogens included)
    kind  uint8   (N,)    0 protein, 1 nucleic acid, 2 lipid, 3 other (ligands, ions)
    meta  json string     name, source, mass_da, n_atoms, n_heavy, radius, extra vectors

Next to it, <name>_residues.npz holds the residue of every atom (for one bead per residue exports):
    res_index  int32 (N,)      residue (0 .. n_res-1) of each template atom, in template atom order
    res_name   str   (n_res,)  "ALA", "G", "DA", "MG", "GTP", ...
    res_chain  str   (n_res,)  chain id (mmCIF label_asym_id); later copies in an assembly are "A-2", "A-3", ...
    res_id     int32 (n_res,)  residue number from the file (mmCIF label_seq_id)
    res_kind   uint8 (n_res,)  same coding as kind

Regenerate only the residue files of existing templates (the templates themselves are only read):
    python -I templates.py ~/data/icecore/scene --residues [name ...]
"""
from __future__ import annotations

import gzip
import json
import sys
import time
from pathlib import Path

import numpy as np

KIND_PROTEIN, KIND_NA, KIND_LIPID, KIND_OTHER = 0, 1, 2, 3

_SYM = ["X", "H", "He", "Li", "Be", "B", "C", "N", "O", "F", "Ne", "Na", "Mg", "Al", "Si", "P", "S", "Cl", "Ar", "K", "Ca",
        "Sc", "Ti", "V", "Cr", "Mn", "Fe", "Co", "Ni", "Cu", "Zn", "Ga", "Ge", "As", "Se", "Br", "Kr", "Rb", "Sr", "Y", "Zr"]
ZNUM = {s.upper(): i for i, s in enumerate(_SYM)}
MASS = np.zeros(64)
MASS[[1, 6, 7, 8, 9, 11, 12, 15, 16, 17, 19, 20, 25, 26, 30, 34]] = [1.008, 12.011, 14.007, 15.999, 18.998, 22.990, 24.305, 30.974,
                                                                 32.06, 35.45, 39.098, 40.078, 54.938, 55.845, 65.38, 78.971]

# name: (pdb id, assembly id or None for the deposited model, relative copy number in the soluble pool)
SOLUBLE = {
    "ubiquitin": ("1UBQ", "1", 3.0),
    "thioredoxin": ("1ERT", "1", 2.0),
    "calmodulin": ("1CLL", "1", 2.0),
    "cyclophilin_A": ("2CPL", "1", 3.0),
    "tRNA": ("1EHZ", "1", 4.0),
    "TIM_dimer": ("1HTI", "1", 2.0),
    "eEF1A": ("1F60", "1", 3.0),
    "enolase_dimer": ("2PSN", "1", 2.0),
    "GAPDH_tetramer": ("1U8F", "1", 2.0),
    "aldolase_tetramer": ("1ALD", "1", 1.5),
    "LDH_tetramer": ("1I10", "1", 1.5),
    "HSP90_dimer": ("2CG9", "1", 1.5),
}
COMPLEX = {
    "proteasome_20S": ("5LE5", "1"),
    "proteasome_26S": ("5GJR", None),
    "nucleosome": ("1KX5", "1"),
    "tetranucleosome": ("1ZBB", "1"),
    "ribosome_80S": ("6QZP", None),
}


# ---------------------------------------------------------------------------------------------
def load_entry(data: Path, pdb_id: str, assembly: str | None):
    import biotite.structure.io.pdbx as pdbx

    with gzip.open(data / "pdb" / pdb_id / f"{pdb_id}.cif.gz", "rt") as f:
        cif = pdbx.CIFFile.read(f)
    kw = dict(model=1, include_bonds=True, extra_fields=["charge", "label_entity_id"])
    if assembly is None:
        atoms = pdbx.get_structure(cif, **kw)
    else:
        atoms = pdbx.get_assembly(cif, assembly_id=assembly, **kw)
    atoms = atoms[(atoms.res_name != "HOH") & (atoms.res_name != "DOD")]
    atoms = atoms[(atoms.element != "H") & (atoms.element != "D")]
    return atoms, cif


def entity_descriptions(cif) -> dict:
    ent = cif.block["entity"]
    return dict(zip(ent["id"].as_array(str), ent["pdbx_description"].as_array(str)))


def add_hydrogens(atoms):
    import hydride

    if "charge" not in atoms.get_annotation_categories():
        atoms.set_annotation("charge", np.zeros(len(atoms), int))
    out, _ = hydride.add_hydrogen(atoms)
    return out


def kinds_of(atoms) -> np.ndarray:
    import biotite.structure as struc

    k = np.full(len(atoms), KIND_OTHER, np.uint8)
    k[struc.filter_amino_acids(atoms)] = KIND_PROTEIN
    k[struc.filter_nucleotides(atoms)] = KIND_NA
    # modified residues inside polymer chains: inherit from the polymer type of non-hetero atoms
    k[(~atoms.hetero) & (k == KIND_OTHER)] = KIND_PROTEIN
    return k


def to_arrays(atoms):
    Z = np.array([ZNUM.get(e.upper(), 0) for e in atoms.element], np.uint8)
    if np.any(Z == 0):
        bad = np.unique(atoms.element[Z == 0])
        raise ValueError(f"unknown elements {bad}")
    return atoms.coord.astype(np.float64), Z, kinds_of(atoms)


def residue_table(heavy, full=None) -> dict:
    """Residue table (the arrays of <name>_residues.npz) of a hydrogen-free AtomArray.

    Residues are biotite's (chain, residue number, insertion code, assembly copy), the split hydride
    uses.  With full, the array add_hydrogens made from heavy, res_index covers its atoms: heavy atoms
    keep their order and every hydrogen takes the residue of the atom it is bonded to.
    """
    import biotite.structure as struc

    starts = struc.get_residue_starts(heavy)
    res_index = np.zeros(len(heavy), np.int32)
    res_index[starts[1:]] = 1
    res_index = np.cumsum(res_index, dtype=np.int32)
    chain = [str(c) for c in heavy.chain_id[starts]]
    if "sym_id" in heavy.get_annotation_categories():
        chain = [c if s == 0 else f"{c}-{s + 1}" for c, s in zip(chain, heavy.sym_id[starts])]
    if full is not None:
        is_h = full.element == "H"
        if int((~is_h).sum()) != len(heavy):
            raise ValueError("hydrogenated array does not hold the heavy atoms")
        idx = np.full(len(full), -1, np.int32)
        idx[~is_h] = res_index
        bonds = full.bonds.as_array()[:, :2]
        for i, j in ((0, 1), (1, 0)):
            m = is_h[bonds[:, i]] & ~is_h[bonds[:, j]]
            idx[bonds[m, i]] = idx[bonds[m, j]]
        if idx.min() < 0:
            raise ValueError("hydrogen without a bonded heavy atom")
        res_index = idx
    return dict(res_index=res_index, res_name=np.array(heavy.res_name[starts], str), res_chain=np.array(chain, str),
                res_id=heavy.res_id[starts].astype(np.int32), res_kind=kinds_of(heavy)[starts].astype(np.uint8))


def save_residues(data: Path, name: str, res: dict):
    np.savez(Path(data) / "templates" / f"{name}_residues.npz", res_index=res["res_index"].astype(np.int32),
             res_name=np.asarray(res["res_name"], str), res_chain=np.asarray(res["res_chain"], str),
             res_id=res["res_id"].astype(np.int32), res_kind=res["res_kind"].astype(np.uint8))


def save_template(data: Path, name: str, pos, Z, kind, source: str, extra: dict | None = None, centre=True,
                  residues: dict | None = None, capture: dict | None = None):
    """Save a template and, if given, its residue table.  With capture nothing is written: the arrays go into that dict."""
    m = MASS[Z]
    if np.any(m == 0):
        raise ValueError(f"missing mass for Z={np.unique(Z[m == 0])}")
    com = (pos * m[:, None]).sum(0) / m.sum()
    if centre:
        pos = pos - com
    meta = dict(name=name, source=source, mass_da=float(m.sum()), n_atoms=int(len(Z)), n_heavy=int((Z > 1).sum()),
                radius=float(np.sqrt((pos ** 2).sum(1)).max()), com_original=com.tolist())
    if extra:
        meta.update(extra)
    if capture is not None:
        capture[name] = dict(pos=pos.astype(np.float32), Z=Z, kind=kind.astype(np.uint8), residues=residues)
        return meta
    out = data / "templates"
    out.mkdir(exist_ok=True)
    np.savez(out / f"{name}.npz", pos=pos.astype(np.float32), Z=Z, kind=kind.astype(np.uint8), meta=json.dumps(meta))
    print(f"  saved {name:22s} atoms {len(Z):8d} heavy {meta['n_heavy']:8d} mass {meta['mass_da']/1e3:9.1f} kDa radius {meta['radius']:6.1f} A", flush=True)
    if residues is not None:
        save_residues(data, name, residues)
    return meta


def load_template(data: Path, name: str):
    d = np.load(Path(data) / "templates" / f"{name}.npz")
    return d["pos"], d["Z"], d["kind"], json.loads(str(d["meta"]))


# ---------------------------------------------------------------------------------------------
# rigid-body helpers
# ---------------------------------------------------------------------------------------------
def kabsch(P, Q):
    """Rotation R and translation t with Q ~ P @ R.T + t."""
    pc, qc = P.mean(0), Q.mean(0)
    H = (P - pc).T @ (Q - qc)
    U, S, Vt = np.linalg.svd(H)
    d = np.sign(np.linalg.det(Vt.T @ U.T))
    R = Vt.T @ np.diag([1, 1, d]) @ U.T
    return R, qc - R @ pc


def screw_of(R, t):
    """Axis direction u, point c on the axis, angle (rad), rise for x -> R x + t."""
    ang = np.arccos(np.clip((np.trace(R) - 1) / 2, -1, 1))
    w, v = np.linalg.eig(R)
    u = np.real(v[:, np.argmin(np.abs(w - 1))])
    u /= np.linalg.norm(u)
    # make the angle positive about u
    a = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a @ u < 0:
        u = -u
    rise = float(t @ u)
    tp = t - rise * u
    c = np.linalg.lstsq(np.eye(3) - R, tp, rcond=None)[0]
    c = c - (c @ u) * u
    return u, c, float(ang), rise


def rot_axis(u, ang):
    u = np.asarray(u, float) / np.linalg.norm(u)
    K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
    return np.eye(3) + np.sin(ang) * K + (1 - np.cos(ang)) * K @ K


def frame_to_z(u):
    """Rotation matrix M with M @ u = z."""
    u = u / np.linalg.norm(u)
    z = np.array([0.0, 0, 1])
    v = np.cross(u, z)
    s = np.linalg.norm(v)
    if s < 1e-9:
        return np.eye(3) if u[2] > 0 else np.diag([1.0, -1, -1])
    return rot_axis(v / s, np.arctan2(s, u @ z))


def _ca(atoms, chain):
    m = (atoms.chain_id == chain) & (atoms.atom_name == "CA") & (~atoms.hetero)
    return atoms.res_id[m], atoms.coord[m]


def chain_transform(atoms, c1, c2):
    r1, x1 = _ca(atoms, c1)
    r2, x2 = _ca(atoms, c2)
    common, i1, i2 = np.intersect1d(r1, r2, return_indices=True)
    return kabsch(x1[i1], x2[i2])


def with_ligands(atoms, chains, cutoff=4.5):
    """Atoms of the given polymer chains plus hetero residues within cutoff of them."""
    from scipy.spatial import cKDTree

    sel = np.isin(atoms.chain_id, chains) & (~atoms.hetero | np.isin(atoms.res_name, ["HIC"]))
    tree = cKDTree(atoms.coord[sel])
    het = np.where(~sel & atoms.hetero)[0]
    if len(het):
        d, _ = tree.query(atoms.coord[het])
        near = het[d < cutoff]
        # whole residues
        keys = set(zip(atoms.chain_id[near], atoms.res_id[near]))
        for i in het:
            if (atoms.chain_id[i], atoms.res_id[i]) in keys:
                sel[i] = True
    return atoms[sel]


# ---------------------------------------------------------------------------------------------
# builders
# ---------------------------------------------------------------------------------------------
def build_simple(data, name, pdb_id, assembly, capture=None):
    heavy, cif = load_entry(data, pdb_id, assembly)
    atoms = add_hydrogens(heavy)
    pos, Z, kind = to_arrays(atoms)
    return save_template(data, name, pos, Z, kind, pdb_id, residues=residue_table(heavy, atoms), capture=capture)


def heavy_simple(data, name, pdb_id, assembly):
    """Hydrogen-free rebuild: {template: (atoms, positions in the saved frame before centring, centred)}."""
    atoms, cif = load_entry(data, pdb_id, assembly)
    return {name: (atoms, atoms.coord.astype(np.float64), True)}


def build_ribosome(data, capture=None):
    atoms, cif = load_entry(data, "6QZP", None)
    desc = entity_descriptions(cif)
    d = np.array([desc.get(e, "") for e in atoms.label_entity_id])
    dl = np.char.lower(d)
    is60 = np.char.find(dl, "60s") >= 0
    is60 |= (np.char.find(dl, "28s") >= 0) | (np.char.find(dl, "5.8s") >= 0) | (np.char.find(dl, "5s") >= 0)
    is40 = (np.char.find(dl, "40s") >= 0) | (np.char.find(dl, "18s") >= 0)
    # proteins that ring the polypeptide exit tunnel: uL23 (L23a), uL29 (L35), uL24 (L26), eL31 (L31)
    exit_mask = np.zeros(len(atoms), bool)
    for key in ("protein l23a", "protein l35", "protein l26", "protein l31"):
        m = np.array([s.endswith(key) or (key + " ") in s or s.endswith(key.replace("protein ", "")) and "l35a" not in s for s in dl])
        m &= np.char.find(dl, "l35a") < 0
        exit_mask |= m
    print("  ribosome: 60S atoms", int(is60.sum()), "40S atoms", int(is40.sum()), "exit-ring atoms", int(exit_mask.sum()),
          "exit entities", sorted(set(d[exit_mask])))
    c_all = atoms.coord.mean(0)
    c60 = atoms.coord[is60].mean(0)
    c40 = atoms.coord[is40].mean(0)
    cex = atoms.coord[exit_mask].mean(0) if exit_mask.any() else c60 + (c60 - c40)
    t0 = time.time()
    heavy = atoms
    atoms = add_hydrogens(heavy)
    print(f"  hydride on ribosome: {time.time() - t0:.0f} s")
    pos, Z, kind = to_arrays(atoms)
    m = MASS[Z]
    com = (pos * m[:, None]).sum(0) / m.sum()
    ex = (cex - com) / np.linalg.norm(cex - com)
    extra = dict(exit_dir=ex.tolist(), exit_dist=float(np.linalg.norm(cex - com)),
                 axis_40_60=((c60 - c40) / np.linalg.norm(c60 - c40)).tolist())
    return save_template(data, "ribosome_80S", pos, Z, kind, "6QZP", extra, residues=residue_table(heavy, atoms), capture=capture)


def tubulin_dimer_heavy(data):
    """One alpha-beta dimer of 3JAR with its ligands, no hydrogens, and the lattice: (dimer, u, cpt, ang, rise, lon)."""
    atoms, cif = load_entry(data, "3JAR", None)
    desc = entity_descriptions(cif)
    d = np.array([desc.get(e, "") for e in atoms.label_entity_id])
    alpha = [c for c in dict.fromkeys(atoms.chain_id[np.char.find(d, "alpha") >= 0])]
    beta = [c for c in dict.fromkeys(atoms.chain_id[np.char.find(d, "beta") >= 0])]
    eb = [c for c in dict.fromkeys(atoms.chain_id[np.char.find(d, "EB") >= 0])]
    print("  tubulin chains alpha", alpha, "beta", beta, "EB", eb)
    atoms = atoms[~np.isin(atoms.chain_id, eb)]
    # lateral neighbour: alpha-alpha transform with a rotation near 360/13
    lat = None
    lon = None
    for c in alpha[1:]:
        R, t = chain_transform(atoms, alpha[0], c)
        u, cpt, ang, rise = screw_of(R, t)
        print(f"    {alpha[0]}->{c}: angle {np.degrees(ang):7.2f} rise {rise:7.2f} |t| {np.linalg.norm(t):6.2f}")
        if 20 < np.degrees(ang) < 35 and abs(rise) < 15 and lat is None:
            lat = (u, cpt, ang, rise)
        if np.degrees(ang) < 3 and 75 < np.linalg.norm(t) < 90 and lon is None:
            lon = t
    assert lat is not None, "no lateral neighbour found"
    u, cpt, ang, rise = lat
    # the partner beta: the beta chain closest to alpha[0] along the axis (same protofilament)
    ca0 = _ca(atoms, alpha[0])[1].mean(0)
    best = None
    for c in beta:
        cb = _ca(atoms, c)[1].mean(0)
        dv = cb - ca0
        perp = np.linalg.norm(dv - (dv @ u) * u)
        if perp < 12 and abs(dv @ u) < 50:
            if best is None or abs(dv @ u) < abs(best[1]):
                best = (c, float(dv @ u))
    print("    dimer:", alpha[0], best)
    dimer = with_ligands(atoms, [alpha[0], best[0]])
    return dimer, u, cpt, ang, rise, lon


def build_tubulin(data, capture=None):
    """Tubulin dimer template in a frame where the microtubule axis is +z through the origin.

    Not centred: positions are in the microtubule frame so the lattice can be generated by
    screw operations about z.  Also saves a free dimer template.
    """
    heavy, u, cpt, ang, rise, lon = tubulin_dimer_heavy(data)
    dimer = add_hydrogens(heavy)
    pos, Z, kind = to_arrays(dimer)
    M = frame_to_z(u)
    pos_mt = (pos - cpt) @ M.T
    rad = float(np.sqrt(pos_mt[:, 0] ** 2 + pos_mt[:, 1] ** 2).mean())
    dimer_rep = float(abs(lon @ u)) if lon is not None else 81.6
    extra = dict(lateral_angle_deg=float(np.degrees(ang)), lateral_rise=float(rise), dimer_repeat=dimer_rep, mean_radius=rad)
    print("    lattice:", extra)
    res = residue_table(heavy, dimer)
    save_template(data, "tubulin_dimer_mtframe", pos_mt, Z, kind, "3JAR", extra, centre=False, residues=res, capture=capture)
    save_template(data, "tubulin_dimer", pos, Z, kind, "3JAR", residues=res, capture=capture)


def heavy_tubulin(data):
    dimer, u, cpt, ang, rise, lon = tubulin_dimer_heavy(data)
    pos = dimer.coord.astype(np.float64)
    return {"tubulin_dimer_mtframe": (dimer, (pos - cpt) @ frame_to_z(u).T, False), "tubulin_dimer": (dimer, pos, True)}


def actin_protomer_heavy(data):
    """One protomer of 8A2T with its ligands, no hydrogens, and the filament screw: (prot, u, cpt, ang, rise)."""
    atoms, cif = load_entry(data, "8A2T", None)
    chains = [c for c in dict.fromkeys(atoms.chain_id[~atoms.hetero])]
    best = None
    for c in chains[1:]:
        R, t = chain_transform(atoms, chains[0], c)
        u, cpt, ang, rise = screw_of(R, t)
        print(f"    {chains[0]}->{c}: angle {np.degrees(ang):7.2f} rise {rise:7.2f}")
        if 20 < abs(rise) < 35 and (best is None):
            best = (u, cpt, ang, rise)
    u, cpt, ang, rise = best
    prot = with_ligands(atoms, [chains[0]])
    return prot, u, cpt, ang, rise


def build_actin(data, capture=None):
    heavy, u, cpt, ang, rise = actin_protomer_heavy(data)
    prot = add_hydrogens(heavy)
    pos, Z, kind = to_arrays(prot)
    M = frame_to_z(u)
    pos_f = (pos - cpt) @ M.T
    extra = dict(twist_deg=float(np.degrees(ang)), rise=float(rise))
    print("    actin helix:", extra)
    res = residue_table(heavy, prot)
    save_template(data, "actin_protomer_fframe", pos_f, Z, kind, "8A2T", extra, centre=False, residues=res, capture=capture)
    save_template(data, "G_actin", pos, Z, kind, "8A2T", residues=res, capture=capture)


def heavy_actin(data):
    prot, u, cpt, ang, rise = actin_protomer_heavy(data)
    pos = prot.coord.astype(np.float64)
    return {"actin_protomer_fframe": (prot, (pos - cpt) @ frame_to_z(u).T, False), "G_actin": (prot, pos, True)}


def build_lipids(data):
    """POPC conformer library from the Klauda-lab CHARMM36 bilayer (72 lipids, 303 K).

    Each conformer is stored with the bilayer mid-plane at z = 0, head group at +z, and its
    phosphorus atom on the z axis.  lipids.npz: pos (72, 134, 3), Z (134,), area_per_lipid.
    """
    path = data / "lipid" / "popc72" / "popc72-c36npt.pdb"
    names, resid, xyz = [], [], []
    box = None
    with open(path) as f:
        for line in f:
            if line.startswith("REMARK") and "A=B=" in line:
                box = float(line.split("A=B=")[1].split("A")[0])
            if line.startswith("ATOM") and line[17:21].strip() == "POPC":
                names.append(line[12:16].strip())
                resid.append(int(line[22:26]))
                xyz.append([float(line[30:38]), float(line[38:46]), float(line[46:54])])
    names = np.array(names)
    resid = np.array(resid)
    xyz = np.array(xyz)
    ids = np.unique(resid)
    n_at = int((resid == ids[0]).sum())
    nm0 = names[resid == ids[0]]
    Z = np.array([ZNUM[n[0]] for n in nm0], np.uint8)
    ip = int(np.where((nm0 == "P") | (nm0 == "P1"))[0][0])
    zmid = xyz[(names == "P") | (names == "P1")][:, 2].mean()
    confs = []
    for i in ids:
        x = xyz[resid == i].copy()
        assert np.all(names[resid == i] == nm0)
        # make the molecule whole across the periodic xy box
        x[:, :2] -= box * np.round((x[:, :2] - x[ip, :2]) / box)
        x[:, 2] -= zmid
        if x[ip, 2] < 0:      # lower leaflet: rotate 180 deg about x so the head points to +z
            x[:, 1] *= -1
            x[:, 2] *= -1
        x[:, :2] -= x[ip, :2]
        confs.append(x)
    confs = np.array(confs, np.float32)
    apl = 2 * box * box / len(ids)
    zP = float(np.mean(confs[:, ip, 2]))
    out = data / "templates"
    out.mkdir(exist_ok=True)
    meta = dict(name="POPC", source="Klauda lab popc72-c36npt.pdb (CHARMM36, 303 K)", n_conf=len(ids), n_atoms=n_at,
                area_per_lipid=apl, z_phosphate=zP, mass_da=float(MASS[Z].sum()), box=box)
    np.savez(out / "lipids_POPC.npz", pos=confs, Z=Z, meta=json.dumps(meta))
    print("  saved lipids_POPC", meta, flush=True)


# ---------------------------------------------------------------------------------------------
# residue files for templates that already exist
# ---------------------------------------------------------------------------------------------
JOB_TEMPLATES = {"tubulin": ("tubulin_dimer_mtframe", "tubulin_dimer"), "actin": ("actin_protomer_fframe", "G_actin")}


def _hydrogen_check(pos, Z, res_index):
    """For every hydrogen: distance to the nearest heavy atom of its own residue, and whether the nearest heavy atom of all is in it."""
    from scipy.spatial import cKDTree

    hv = Z > 1
    ph, rh = pos[hv].astype(np.float64), res_index[hv]
    pH, rH = pos[~hv].astype(np.float64), res_index[~hv]
    d, j = cKDTree(ph).query(pH, k=min(4, len(ph)))
    d, j = d.reshape(len(pH), -1), j.reshape(len(pH), -1)
    same = rh[j] == rH[:, None]
    own = np.where(same, d, np.inf).min(1)
    for i in np.where(~np.isfinite(own))[0]:        # none of the nearest few is in the residue: search all of it
        m = rh == rH[i]
        if m.any():
            own[i] = np.sqrt(((ph[m] - pH[i]) ** 2).sum(1)).min()
    return own, same[:, 0]


def _table_problem(res, tpos, tZ, tkind, bond=1.5):
    """Why a residue table cannot belong to the template, or None."""
    idx, rk = res["res_index"], res["res_kind"]
    if len(idx) != len(tZ) or idx.min() != 0 or len(np.unique(idx)) != len(rk):
        return "residue index does not cover the template"
    if not np.array_equal(rk[idx], tkind):
        return f"kind of {int((rk[idx] != tkind).sum())} atoms differs from the kind of their residue"
    own = _hydrogen_check(tpos, tZ, idx)[0]
    if (own > bond).any():
        return f"{int((own > bond).sum())} hydrogens have no heavy atom of their residue within {bond} A"
    return None


def match_residues(data, name, heavy, pos, centre, tol=0.01):
    """Residue table of the existing template from a hydrogen-free rebuild, or (None, reason).

    The rebuilt heavy atoms must be the heavy atoms of the template (count, element order, coordinates
    within tol after the same centring).  hydride lists the hydrogens of a residue right after its heavy
    atoms, so a hydrogen takes the residue of the heavy atom before it; this is accepted only if every
    hydrogen then has a heavy atom of its residue within bonding distance.  (The nearest heavy atom
    alone is not safe: in models with clashes it can belong to a neighbouring residue.)
    """
    tpos, tZ, tkind, meta = load_template(data, name)
    hv = tZ > 1
    Zh = to_arrays(heavy)[1]
    if int(hv.sum()) != len(Zh):
        return None, f"{int(hv.sum())} heavy atoms in the template, {len(Zh)} rebuilt"
    if not np.array_equal(tZ[hv], Zh):
        return None, "element order of the heavy atoms differs"
    ref = pos - np.array(meta["com_original"]) if centre else pos
    err = float(np.abs(tpos[hv] - ref).max())
    if not err <= tol:
        return None, f"heavy-atom coordinates differ by up to {err:.3f} A"
    if not hv[0]:
        return None, "the template starts with a hydrogen"
    res = residue_table(heavy)
    res["res_index"] = res["res_index"][np.cumsum(hv) - 1]
    why = _table_problem(res, tpos, tZ, tkind)
    return (res, err) if why is None else (None, why)


def rebuilt_residues(data, name, cap, tol=0.01):
    """Residue table from a full in-memory rebuild (cap, filled by a builder), if it reproduces the template."""
    tpos, tZ, tkind, meta = load_template(data, name)
    c = cap.get(name)
    if c is None or c["residues"] is None:
        return None, "the builder did not make it"
    if len(c["Z"]) != len(tZ) or not np.array_equal(c["Z"], tZ):
        return None, "atoms of a full rebuild differ from the template"
    err = float(np.abs(c["pos"] - tpos).max())
    if not err <= tol:
        return None, f"coordinates of a full rebuild differ by up to {err:.3f} A"
    why = _table_problem(c["residues"], tpos, tZ, tkind, bond=np.inf)
    return (dict(c["residues"]), err) if why is None else (None, why)


def write_residues(data, jobs, want):
    """(Re)generate <name>_residues.npz for existing templates.  The template files are only read."""
    rows, failed = [], []
    for job, (build, heavy_fn) in jobs.items():
        names = JOB_TEMPLATES.get(job, (job,))
        names = [n for n in names if not want or job in want or n in want]
        if heavy_fn is None or not names:
            continue
        print(f"[{job}]", flush=True)
        missing = [n for n in names if not (data / "templates" / f"{n}.npz").exists()]
        failed += [(n, "no template file") for n in missing]
        names = [n for n in names if n not in missing]
        if not names:
            continue
        try:
            models = heavy_fn()
        except Exception as e:
            failed += [(n, f"heavy-atom rebuild failed: {e}") for n in names]
            continue
        cap = None
        for name in names:
            heavy, pos, centre = models[name]
            res, err = match_residues(data, name, heavy, pos, centre)
            how = "heavy"
            if res is None:
                print(f"  {name}: {err}; rebuilding with hydrogens in memory", flush=True)
                try:
                    if cap is None:
                        cap = {}
                        build(cap)
                    res, err2 = rebuilt_residues(data, name, cap)
                except Exception as e:
                    res, err2 = None, f"full rebuild failed: {e}"
                if res is None:
                    failed.append((name, f"{err}; {err2}"))
                    continue
                err, how = err2, "rebuild"
            tpos, tZ, tkind, meta = load_template(data, name)
            idx, rk = res["res_index"], res["res_kind"]
            own, near = _hydrogen_check(tpos, tZ, idx)
            save_residues(data, name, res)
            rows.append((name, len(tZ), int((tZ > 1).sum()), len(rk), int((rk == KIND_PROTEIN).sum()), int((rk == KIND_NA).sum()),
                         int((rk == KIND_OTHER).sum()), err, float(own.max()) if len(own) else 0.0, int((own > 1.5).sum()),
                         int((~near).sum()), "yes" if np.all(np.diff(idx) >= 0) else "no", how))
    print(f"\n{'template':22s} {'atoms':>7s} {'heavy':>7s} {'res':>6s} {'prot':>6s} {'NA':>5s} {'other':>5s} {'max dxyz':>9s} {'max dH':>6s} "
          f"{'H>1.5':>5s} {'Hclash':>6s} {'contig':>6s} {'from':>7s}")
    for r in rows:
        print(f"{r[0]:22s} {r[1]:7d} {r[2]:7d} {r[3]:6d} {r[4]:6d} {r[5]:5d} {r[6]:5d} {r[7]:9.1e} {r[8]:6.3f} {r[9]:5d} {r[10]:6d} {r[11]:>6s} {r[12]:>7s}")
    print("max dxyz: largest coordinate difference to the rebuild (A); max dH, H>1.5: hydrogen to the nearest heavy atom of its residue (A);\n"
          "Hclash: hydrogens whose nearest heavy atom of all is in another residue; contig: atoms of each residue are contiguous")
    for name, why in failed:
        print(f"  FAILED {name}: {why}", flush=True)
    return not failed


def main():
    data = Path(sys.argv[1]).expanduser()
    want = sys.argv[2:]
    residues_only = "--residues" in want
    want = [w for w in want if w != "--residues"]
    jobs = {}       # name: (builder, hydrogen-free rebuild for --residues)
    for name, (pid, asm, _) in SOLUBLE.items():
        jobs[name] = (lambda capture=None, n=name, p=pid, a=asm: build_simple(data, n, p, a, capture),
                      lambda n=name, p=pid, a=asm: heavy_simple(data, n, p, a))
    for name, (pid, asm) in COMPLEX.items():
        if name != "ribosome_80S":
            jobs[name] = (lambda capture=None, n=name, p=pid, a=asm: build_simple(data, n, p, a, capture),
                          lambda n=name, p=pid, a=asm: heavy_simple(data, n, p, a))
    jobs["lipids"] = (lambda: build_lipids(data), None)
    jobs["tubulin"] = (lambda capture=None: build_tubulin(data, capture), lambda: heavy_tubulin(data))
    jobs["actin"] = (lambda capture=None: build_actin(data, capture), lambda: heavy_actin(data))
    jobs["ribosome_80S"] = (lambda capture=None: build_ribosome(data, capture), lambda: heavy_simple(data, "ribosome_80S", "6QZP", None))
    if residues_only:
        sys.exit(0 if write_residues(data, jobs, want) else 1)
    for name, (fn, _) in jobs.items():
        if want and name not in want:
            continue
        t0 = time.time()
        print(f"[{name}]", flush=True)
        try:
            fn()
        except Exception as e:  # keep going; report at the end
            import traceback
            traceback.print_exc()
            print(f"  FAILED {name}: {e}", flush=True)
        print(f"  ({time.time() - t0:.1f} s)", flush=True)


if __name__ == "__main__":
    main()
