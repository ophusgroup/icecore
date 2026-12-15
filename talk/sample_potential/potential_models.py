"""Atomic potential models against the benchmark's engine, for the slide "Sample: Bonding and Charged Residues".
The three ways to build the potential of neutral atoms are compared in projection_error.py.

    ~/data/icecore/forward/bin/py potential_models.py [--thick 1000 2000] [--device mps]

Scene: the benchmark cell (cell1000 snapshot 0c86c335, water seed 1), a 250 x 250 A crop centred on the
reference 20S proteasome, lamellae of 100 and 200 nm centred on the benchmark mid-plane (z = 4000 A);
1024^2 grid, 0.244 A pixels as in the benchmark, 2.5 A slices, 300 kV. Every variant runs the same
multislice with the band-limit and inelastic absorption terms (rung 5 of the benchmark) and is imaged
with the benchmark optics (3 um underfocus, Cs 2.7 mm, 10 mrad aperture). Each contrast image is
compared with the engine's: power of the difference in the 20, 7 and 3 A bands over the shot
noise power of one tilt, 1/(3 <I>), with <I> the mean zero-loss intensity of the engine's image.
Two slices of vacuum above and below the lamella hold the potential tails of the integrated variant;
every variant runs through them, so the exit planes match.

Variants (isolated neutral atoms, Kirkland factors, unless named):
  lookup     reference: icefwd SliceBuilder, a 2D projection by FFT and not a lookup table (the name is kept
             for the files already written), each atom's infinite projection in the slice that holds
             it (bonding none)
  integrate  each atom's 3D potential integrated over the part of every slice it reaches. In the mixed
             (q, z) form the Lorentzian terms a / (q^2 + b) fall as exp(-2 pi Q |z|), Q^2 = q^2 + b,
             and the Gaussian terms as exp(-pi^2 z^2 / d), so each slice integral is analytic. Atom
             heights to 0.25 A (10 sub-slices per slice); tails past two slices go to the second.
             Ions and metals stay in their own slice. Absorptive terms as the engine.
  rstable    real-space table: every atom on every pixel within 3 A, from a radial table of its
             projected potential (0.002 A steps), as real-space codes do (potential_cost.Direct),
             then band-limited as the lookup
  bonding    ICEFWD_BONDING=all, the benchmark setting (water and organic atoms 7.9% lower at q -> 0)
  q_bare     formal charges as point charges at the nuclei (Mott-Bethe, 0.023934 dq / s^2 A, s = q / 2):
             dv(q) = (e / 4 pi eps0) dq / (pi q^2), in the slice that holds the atom
  q_debye    the same, screened by counter-ions (Yukawa, Debye length 8 A, 150 mM):
             dv(q) = (e / 4 pi eps0) dq / (pi (q^2 + (2 pi lambda_D)^-2))
  q_born     the same with the water dielectric too (Born cavity): bare within a = 3 A of the charge (first
             hydration shell), eps_w = 80 and the Debye screening beyond it:
             dv(q) = (e / 4 pi eps0) dq / pi * [1 / (eps_w (q^2 + q_D^2)) + (1 - 1/eps_w) (1 - sinc(2 pi q a)) / q^2]
             (the neutral-atom water of the scene has no orientational polarization, so it cannot screen)
  pq_bare, pq_debye, pq_born   formal charges plus AMBER ff14SB backbone partial charges (N -0.4157,
             H +0.2719, C +0.5973, O -0.5679, CA and HA +0.1160 on CA)
q = 0 is left out of every charge term (a neutralising background; it only shifts the mean phase).
Formal charges at pH 7 come from the heavy-atom bonds in the crop (the templates carry neutral Lys and
protonated Asp and Glu, so hydrogens are not used): carboxylate O -1/2 (Asp, Glu, C termini), a terminal
N on a carbon with no other N or O +1 (Lys, N termini), the three N of a guanidinium with two terminal N
+1/3 each (Arg), quaternary N +1 (choline), non-bridging phosphate O -(k-1)/k for k such O on one P
(RNA, lipids, nucleotides). His stays neutral.
Ions in the scene stay neutral atoms.

Timing: the lookup, integration and real-space builders are timed per slice on --device (sync
after each); only their ratios are kept for the slide, scaled to the L40S lookup time elsewhere.
Writes potential_models.json in the slide folder and the contrast images to
~/data/icecore/talk/sample_potential/potential_models/.
"""
from __future__ import annotations

import argparse
import json
import math
import time

import numpy as np
import torch
from scipy.spatial import cKDTree
from scipy.special import erf

import common as C
import potential_cost as PC
from icefwd import metrics as M
from icefwd import physics as ph
from icefwd.optics import Optics
from icefwd.potential import (BONDING_PRESETS, WATER_CODES, Grid, InelasticModel, SliceBuilder,
                              _bspline_weights, sync, water_codes)
from icefwd.realscene import RealScene

SNAP = C.DATA / "forward" / "scene_snapshots" / "cell1000_0c86c335"
OUT = C.CACHE / "potential_models"
Z_MID = 4000.0
DZ = 2.5
PAD = 2                         # slices of vacuum on each side; also the reach of the integrated tails
SUB = 10                        # sub-slices per slice for the atom height
SPECIES = (1, 6, 7, 8, 11, 12, 15, 16, 17, 19, 20, 25, 26, 30, 110, 111)
INT_SPECIES = (1, 6, 7, 8, 15, 16, 110, 111)
COULOMB = 14.39964548           # e^2 / (4 pi eps0), V A
DEBYE = 8.0
EPS_W = 80.0
BORN_A = 3.0
AMBER_BB = dict(N=-0.4157, H=0.2719, C=0.5973, O=-0.5679, CA=0.0337 + 0.0823)
WAVES = ("lookup", "integrate", "rstable", "bonding", "q_bare", "q_debye", "q_born", "pq_bare", "pq_debye", "pq_born")


# ----------------------------------------------------------------------------- scene
def gather(F, half):
    cache = OUT / f"atoms_F{F:g}_t{2 * half:g}.npz"
    if cache.exists():
        d = np.load(cache)
        return {k: d[k] for k in d.files}
    sc = RealScene("cell1000", 1, root=SNAP)
    tgt = next(m for m in sc.manifest() if m.get("target"))
    cx, cy = float(tgt["center"][0]), float(tgt["center"][1])
    L = sc.footprint
    z0, z1 = Z_MID - half, Z_MID + half
    top = np.nextafter(np.float32(z1), np.float32(-np.inf))
    out = {}
    for name, kw in (("w", dict(solutes=False)), ("s", dict(water=False))):
        P, Zs = [], []
        for _, _, p, Z in sc.sc.iter_slabs(z0, z1, 50.0, water_seed=1, **kw):
            u = np.mod(p[:, 0].astype(np.float64) - (cx - F / 2), L)
            v = np.mod(p[:, 1].astype(np.float64) - (cy - F / 2), L)
            k = (u < F) & (v < F)
            q = p[k].copy()
            q[:, 0], q[:, 1] = u[k], v[k]
            P.append(q)
            Zs.append(Z[k])
        P = np.concatenate(P)
        P[:, 2] = np.clip(P[:, 2], np.float32(z0), top)
        out[f"pos_{name}"] = P
        out[f"Z_{name}"] = np.concatenate(Zs)
    out["center"] = np.array([cx, cy, Z_MID])
    OUT.mkdir(parents=True, exist_ok=True)
    np.savez(cache, **out)
    return out


def bonds(P, Z):
    """Covalent neighbours from distances: X-H < 1.25 A (no H-H), heavy pairs < 1.9 A (2.1 A with S)."""
    pairs = cKDTree(P).query_pairs(2.1, output_type="ndarray")
    i, j = pairs[:, 0], pairs[:, 1]
    d = np.linalg.norm(P[i].astype(np.float64) - P[j], axis=1)
    zi, zj = Z[i], Z[j]
    anyh = (zi == 1) | (zj == 1)
    ok = np.where(anyh, (d < 1.25) & ~((zi == 1) & (zj == 1)),
                  d < np.where((zi == 16) | (zj == 16), 2.1, 1.9))
    a = np.concatenate([i[ok], j[ok]])
    b = np.concatenate([j[ok], i[ok]])
    o = np.argsort(a, kind="stable")
    return a[o], b[o]


def charges(P, Z):
    """Formal charges at pH 7 and AMBER backbone partial charges, from the heavy-atom bond graph of the solutes
    (the templates carry neutral Lys and protonated Asp and Glu, so hydrogens are not used to find them)."""
    N = len(Z)
    a_all, b_all = bonds(P, Z)
    hv = (Z[b_all] > 1) & (Z[a_all] > 1)
    a, b = a_all[hv], b_all[hv]                         # heavy-heavy bonds
    cnt = lambda w: np.bincount(a, weights=w, minlength=N)  # noqa: E731  sum over heavy neighbours
    deg = np.bincount(a, minlength=N)
    first = np.full(N, -1)
    first[a[::-1]] = b[::-1]                           # one heavy neighbour of each atom
    tO = (Z == 8) & (deg == 1)                         # O with one heavy neighbour
    nTO = cnt(tO[b]).astype(int)
    nN = cnt(Z[b] == 7).astype(int)
    nO = cnt(Z[b] == 8).astype(int)
    tN = (Z == 7) & (deg == 1)
    nTN = cnt(tN[b]).astype(int)
    qf = np.zeros(N)
    counts = {}
    # carboxylates (Asp, Glu, C termini): C with two terminal O, -1/2 on each O
    carb = (Z == 6) & (nTO == 2)
    o = tO & (first >= 0) & carb[np.maximum(first, 0)]
    qf[o] -= 0.5
    counts["carboxylate"] = int(carb.sum())
    # amines (Lys, N termini): terminal N on a C with no other N and no O
    am = tN & (first >= 0) & (Z[np.maximum(first, 0)] == 6) & (nN[np.maximum(first, 0)] == 1) & \
        (nO[np.maximum(first, 0)] == 0)
    qf[am] += 1.0
    counts["amine"] = int(am.sum())
    # quaternary N (choline)
    quat = (Z == 7) & (deg == 4)
    qf[quat] += 1.0
    counts["quaternary N"] = int(quat.sum())
    # guanidinium (Arg): C with three N, two of them terminal; +1/3 on each N
    gu = (Z == 6) & (nN == 3) & (nTN >= 2)
    gN = gu[a] & (Z[b] == 7)
    np.add.at(qf, b[gN], 1.0 / 3.0)
    counts["guanidinium"] = int(gu.sum())
    # phosphates: k terminal O on a P share -(k-1)
    po = tO & (first >= 0) & (Z[np.maximum(first, 0)] == 15)
    k = nTO[first[po]]
    qf[np.where(po)[0]] -= (k - 1) / np.maximum(k, 1)
    counts["phosphate"] = int(((Z == 15) & (nTO >= 2)).sum())
    counts["net_formal"] = float(qf.sum())
    # backbone amides: carbonyl C (one terminal O, not a carboxylate) bonded to an N with two or three heavy
    # neighbours and no other carbonyl
    carbo = (Z == 6) & (nTO == 1)
    nCarb = cnt(carbo[b]).astype(int)
    sel = carbo[a] & (Z[b] == 7) & (deg[b] >= 2) & (nCarb[b] == 1)
    cC, nn = a[sel], b[sel]
    keep = np.bincount(cC, minlength=N)[cC] == 1
    cC, nn = cC[keep], nn[keep]
    qp = np.zeros(N)
    qp[cC] += AMBER_BB["C"]
    oo = np.where(tO & np.isin(first, cC))[0]
    qp[oo] += AMBER_BB["O"]
    isN = np.zeros(N, bool)
    isN[nn] = True
    isC = np.zeros(N, bool)
    isC[cC] = True
    ca = isN[a] & (Z[b] == 6) & ~isC[b]               # CA (and CD of Pro)
    nca = np.bincount(a[ca], minlength=N)
    np.add.at(qp, b[ca], AMBER_BB["CA"] / np.maximum(nca[a[ca]], 1))
    # N and its H (Pro has none: its N takes the H charge too, so each group stays neutral)
    hN = isN[a_all] & (Z[b_all] == 1)
    nHN = np.bincount(a_all[hN], minlength=N)
    one = hN & (nHN[a_all] == 1)
    qp[b_all[one]] += AMBER_BB["H"]
    qp[nn] += AMBER_BB["N"] + np.where(nHN[nn] == 1, 0.0, AMBER_BB["H"])
    counts["backbone amides"] = int(len(cC))
    counts["net_partial"] = float(qp.sum())
    return qf, qp, counts


# ----------------------------------------------------------------------------- builders
def deposit_channels(g, xy, ch, n_ch, weights=None):
    """Cubic B-spline deposit of atoms into channels; returns (grids, present channel ids)."""
    n, dev = g.n, g.device
    present = np.unique(ch)
    remap = np.full(n_ch, -1, np.int64)
    remap[present] = np.arange(present.size)
    grids = torch.zeros(present.size * n * n, dtype=torch.float32, device=dev)
    offs = torch.arange(-1, 3, device=dev)
    c = torch.as_tensor(remap[ch], device=dev)
    u = torch.as_tensor(np.asarray(xy, np.float32) * np.float32(1.0 / g.dx), device=dev)
    i0 = torch.floor(u)
    w = _bspline_weights(u - i0)
    i0 = i0.to(torch.int64)
    ix = torch.remainder(i0[:, 0:1] + offs, n)
    iy = torch.remainder(i0[:, 1:2] + offs, n)
    flat = (c[:, None, None] * (n * n) + ix[:, :, None] * n + iy[:, None, :]).reshape(-1)
    vals = w[:, 0, :, None] * w[:, 1, None, :]
    if weights is not None:
        vals = vals * torch.as_tensor(np.asarray(weights, np.float32), device=dev)[:, None, None]
    grids.index_add_(0, flat, vals.reshape(-1))
    return grids.view(present.size, n, n), torch.as_tensor(present, device=dev)


def zsplit_kernels(g):
    """K[m, s * SUB + j]: spectrum in slice (atom slice + m) of species s at sub-height j."""
    q = g.q_half
    q2 = q * q
    norm = g.antialias(q) / (g.bspline_transfer_half() * g.dx * g.dx)
    pref = 2.0 * math.pi * ph.A0_E
    zc = (np.arange(SUB) + 0.5) * DZ / SUB
    K = np.zeros((2 * PAD + 1, len(INT_SPECIES) * SUB) + q.shape, np.float32)
    for si, code in enumerate(INT_SPECIES):
        p = ph.kirkland_table()[WATER_CODES.get(code, code)]
        for t in range(3):
            a, b, c, d = p[2 * t], p[2 * t + 1], p[6 + 2 * t], p[7 + 2 * t]
            Q = np.sqrt(q2 + b)
            Lq = a / (q2 + b)
            Gq = c * np.exp(-d * q2)
            FL = lambda z: 0.5 * np.sign(z) * (1.0 - np.exp(-2.0 * math.pi * Q * abs(z)))  # noqa: E731
            FG = lambda z: 0.5 * erf(math.pi * z / math.sqrt(d))                             # noqa: E731
            for mi, m in enumerate(range(-PAD, PAD + 1)):
                for j in range(SUB):
                    lo = m * DZ - zc[j]
                    hi = lo + DZ
                    fl = (0.5 if m == PAD else FL(hi)) - (-0.5 if m == -PAD else FL(lo))
                    fg = (0.5 if m == PAD else FG(hi)) - (-0.5 if m == -PAD else FG(lo))
                    K[mi, si * SUB + j] += (pref * norm * (Lq * fl + Gq * fg)).astype(np.float32)
    return K


def charge_kernel(g, debye, born=None):
    q = g.q_half
    q2 = q * q
    norm = g.antialias(q) / (g.bspline_transfer_half() * g.dx * g.dx)
    qd2 = 0.0 if debye is None else (2.0 * math.pi * debye) ** -2
    with np.errstate(divide="ignore", invalid="ignore"):
        if born is None:
            k = COULOMB / math.pi / (q2 + qd2) * norm
        else:
            ka = 2.0 * math.pi * q * born
            near = 1.0 - np.sinc(ka / math.pi)                    # 1 - sin(ka) / ka
            k = COULOMB / math.pi * (1.0 / (EPS_W * (q2 + qd2)) + (1.0 - 1.0 / EPS_W) * near / q2) * norm
    k[0, 0] = 0.0
    return g.tensor(k)


# ----------------------------------------------------------------------------- run
def run(atoms, qf_all, qp_all, t_A, n, F, dev):
    g = Grid(n, F, device=dev)
    inel = InelasticModel()
    none = BONDING_PRESETS["none"]
    sb = SliceBuilder(g, 300e3, SPECIES, True, inel, bonding=none)          # V, A, Ain
    sbV = SliceBuilder(g, 300e3, SPECIES, False, None, bonding=none)        # V only
    sbB = SliceBuilder(g, 300e3, SPECIES, False, None, bonding=BONDING_PRESETS["all"])
    # check: the integrated kernels sum to the lookup kernels
    K = zsplit_kernels(g)
    Ksum = K.reshape(2 * PAD + 1, len(INT_SPECIES), SUB, *K.shape[2:]).sum(0)
    ref = sbV.kernel_v.cpu().numpy()
    worst = max(float(np.abs(Ksum[s] - ref[SPECIES.index(c)][None]).max() / np.abs(ref[SPECIES.index(c)]).max())
                for s, c in enumerate(INT_SPECIES))
    print(f"kernel sum rule: worst relative difference {worst:.2e}", flush=True)
    K = torch.as_tensor(K, device=dev)
    Kq = {"bare": charge_kernel(g, None), "debye": charge_kernel(g, DEBYE), "born": charge_kernel(g, DEBYE, BORN_A)}
    PC.DEV = dev
    elems = (1, 6, 7, 8, 11, 12, 15, 16, 17, 19, 20, 25, 26, 30)
    rs = PC.Direct(n, F, species=elems, r_cut=3.0, table=True)
    aa_half = g.tensor(g.antialias(g.q_half))
    aa_full = sb.aa_full
    lam = ph.wavelength(300e3)
    prop = g.tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * DZ) * g.antialias(g.q_full), dtype=torch.complex64)
    sigma = sb.sigma

    half = t_A / 2.0
    z_top = Z_MID - half
    ns = int(round(t_A / DZ))
    # atoms of this lamella, with codes, charges and slice indices
    P = np.concatenate([atoms["pos_s"], atoms["pos_w"]])
    code = np.concatenate([atoms["Z_s"], water_codes(atoms["Z_w"])])
    qf = np.concatenate([qf_all, np.zeros(len(atoms["Z_w"]))])
    qp = np.concatenate([qp_all, np.zeros(len(atoms["Z_w"]))])
    inside = (P[:, 2] >= z_top) & (P[:, 2] < Z_MID + half)
    P, code, qf, qp = P[inside], code[inside], qf[inside], qp[inside]
    zr = P[:, 2].astype(np.float64) - z_top
    sl = np.clip(np.floor(zr / DZ).astype(np.int64), 0, ns - 1)
    sub = np.clip(np.floor((zr - sl * DZ) / (DZ / SUB)).astype(np.int64), 0, SUB - 1)
    order = np.argsort(sl, kind="stable")
    P, code, qf, qp, sl, sub = P[order], code[order], qf[order], qp[order], sl[order], sub[order]
    bounds = np.searchsorted(sl, np.arange(ns + 1))
    int_idx = np.full(1024, -1)
    for i, c in enumerate(INT_SPECIES):
        int_idx[c] = i
    print(f"{t_A / 10:g} nm: {len(code):,} atoms, {ns} slices + {2 * PAD} vacuum; formal charge in the lamella "
          f"{qf.sum():+.1f} e on {(qf != 0).sum():,} atoms", flush=True)

    nh = n // 2 + 1
    zero = lambda: torch.zeros((n, nh), dtype=torch.complex64, device=dev)  # noqa: E731
    acc = {}                     # integrated spectra still collecting tails, by slice
    queue = {}                   # the other spectra of a slice, waiting for its integrated one
    psi = {w: torch.ones((n, n), dtype=torch.complex64, device=dev) for w in WAVES}
    tm = {"lookup": 0.0, "integrate": 0.0, "rstable": 0.0}
    Vsum = {"lookup": zero(), "integrate": zero()}
    t0 = time.perf_counter()

    def timed(key, f):
        sync(dev)
        a = time.perf_counter()
        r = f()
        sync(dev)
        tm[key] += time.perf_counter() - a
        return r

    for s_atoms in range(-PAD, ns + 2 * PAD):
        if 0 <= s_atoms < ns:
            a, b = bounds[s_atoms], bounds[s_atoms + 1]
            xy, cz = P[a:b, :2], code[a:b]
            spec = timed("lookup", lambda: sb.spectra(xy, cz))
            ii = int_idx[cz]
            m_int = ii >= 0

            def integ():
                if not m_int.any():
                    return
                ch = ii[m_int] * SUB + sub[a:b][m_int]
                grids, present = deposit_channels(g, xy[m_int], ch, len(INT_SPECIES) * SUB)
                Fk = torch.fft.rfft2(grids)
                for mi, m in enumerate(range(-PAD, PAD + 1)):
                    tgt = s_atoms + m
                    if tgt not in acc:
                        acc[tgt] = zero()
                    Km = K[mi]
                    for c0 in range(0, present.numel(), 20):
                        acc[tgt] += (Fk[c0:c0 + 20] * Km[present[c0:c0 + 20]]).sum(0)
                if (~m_int).any():
                    acc[s_atoms] += sbV.spectra(xy[~m_int], cz[~m_int])["V"]
            timed("integrate", integ)
            el = np.where(cz == 110, 8, np.where(cz == 111, 1, cz))
            Vrs = timed("rstable", lambda: torch.fft.rfft2(rs.build(xy, el)) * aa_half)
            item = {"lookup": spec["V"], "rstable": Vrs, "bonding": sbB.spectra(xy, cz)["V"],
                    "mod": torch.exp(-0.5 * sb.real(spec["A"] + spec["Ain"]))}
            for key, qq in (("q", qf[a:b]), ("pq", qf[a:b] + qp[a:b])):
                nz = qq != 0
                if nz.any():
                    gr, _ = sb.deposit(xy[nz], np.full(int(nz.sum()), 6, np.uint8), weights=qq[nz])
                    Fq = torch.fft.rfft2(gr[0])
                else:
                    Fq = zero()
                for scr in ("bare", "debye", "born"):
                    item[f"{key}_{scr}"] = spec["V"] + Fq * Kq[scr]
            Vsum["lookup"] += spec["V"]
            queue[s_atoms] = item
        s = s_atoms - PAD                                  # this slice now has all its tails
        if s < -PAD:
            continue
        Vint = acc.pop(s, None)
        if Vint is None:
            Vint = zero()
        Vsum["integrate"] += Vint
        item = queue.pop(s, None)                          # None: a vacuum slice
        mod = None if item is None else item["mod"]
        Vs = {w: (None if item is None else item[w]) for w in WAVES if w != "integrate"}
        Vs["integrate"] = Vint                              # the tails reach the vacuum slices
        for w in WAVES:
            V = Vs[w]
            if V is None:
                t = torch.ones((n, n), dtype=torch.complex64, device=dev)
            else:
                phase = sb.real(V) * sigma
                t = torch.polar(mod if mod is not None else torch.ones_like(phase), phase)
            t = torch.fft.ifft2(torch.fft.fft2(t) * aa_full)
            psi[w] = torch.fft.ifft2(torch.fft.fft2(psi[w] * t) * prop)
        if (s + PAD) % 80 == 0:
            print(f"  slice {s + PAD}/{ns + 2 * PAD}  {time.perf_counter() - t0:6.0f} s", flush=True)
    dV = float((Vsum["integrate"] - Vsum["lookup"]).abs().max() / Vsum["lookup"].abs().max())
    print(f"sum over slices, integrated against lookup: max relative difference {dV:.2e}", flush=True)

    # images at the mid-plane, benchmark optics
    opt = Optics()
    dq = 1.0 / F
    H = torch.as_tensor(opt.transfer(g.q_full, dq), dtype=torch.complex64, device=dev)
    back = torch.as_tensor(np.exp(-1j * math.pi * lam * g.q_full ** 2 * (-(half + PAD * DZ))),
                           dtype=torch.complex64, device=dev)
    ims = {w: (torch.fft.ifft2(torch.fft.fft2(psi[w]) * back * H).abs() ** 2).cpu().numpy().astype(np.float64)
           for w in WAVES}
    return ims, dict(atoms=int(len(code)), slices=ns, timing_s=tm, sum_check=dV, kernel_check=worst,
                     formal_charge_e=float(qf.sum()), charged_atoms=int((qf != 0).sum()))


def metrics(ims, n, F):
    dx = F / n
    idx, qc, _ = M.ring_bins(n, dx, q_max=0.44)
    nb = len(qc)
    I = float(ims["lookup"].mean())
    shot = 1.0 / (C.DOSE * I)
    con = {w: ims[w] / ims[w].mean() - 1.0 for w in ims}

    def bands(c):
        p = M.radial_psd(c, dx, idx, nb)
        return {b: M.band_mean(p, qc, lo, hi) for b, (lo, hi) in M.BANDS.items()}
    out = dict(mean_I_lookup=I, shot_noise_power=shot,
               signal_over_shot={b: v / shot for b, v in bands(con["lookup"]).items()},
               mean_intensity_change_pct={w: 100.0 * (ims[w].mean() / I - 1.0) for w in ims if w != "lookup"},
               error_over_shot={w: {b: v / shot for b, v in bands(con[w] - con["lookup"]).items()}
                                for w in ims if w != "lookup"})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--thick", type=float, nargs="+", default=[1000.0, 2000.0])
    ap.add_argument("--device", default="mps")
    ap.add_argument("--crop", type=float, default=250.0)
    ap.add_argument("--n", type=int, default=1024)
    args = ap.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    t_all = time.time()
    atoms = gather(args.crop, max(args.thick) / 2)
    print(f"atoms: {len(atoms['Z_s']):,} solute, {len(atoms['Z_w']):,} water ({time.time() - t_all:.0f} s)", flush=True)
    qf, qp, counts = charges(atoms["pos_s"], atoms["Z_s"])
    print("charges:", counts, flush=True)
    res = dict(scene="cell1000 snapshot 0c86c335, water seed 1, crop centred on the 20S proteasome",
               crop_A=args.crop, n=args.n, pixel_A=args.crop / args.n, slice_A=DZ, sub_slices=SUB,
               vacuum_slices=PAD, debye_A=DEBYE, eps_water=EPS_W, born_radius_A=BORN_A, dose=C.DOSE, device=args.device, charge_counts=counts,
               bands=M.BANDS, rows=[])
    for t in sorted(args.thick):
        ims, info = run(atoms, qf, qp, t, args.n, args.crop, args.device)
        row = dict(thickness_nm=t / 10, **info, **metrics(ims, args.n, args.crop))
        res["rows"].append(row)
        np.savez_compressed(OUT / f"images_t{t:g}.npz", **ims)
        for w, e in row["error_over_shot"].items():
            print(f"{t / 10:g} nm {w:10s} " + "  ".join(f"{b} {v:.2e}" for b, v in e.items())
                  + f"   mean I {row['mean_intensity_change_pct'][w]:+.3f}%", flush=True)
        print("timing (s):", {k: round(v, 2) for k, v in info["timing_s"].items()}, flush=True)
        (C.SLIDES / "potential_models.json").write_text(json.dumps(res, indent=1))
    print(f"done in {time.time() - t_all:.0f} s")


if __name__ == "__main__":
    main()
