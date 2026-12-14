"""Collect every number the protein slides use, from the saved results, into numbers.json (with the notes).

    python slide_numbers.py

Reads $ICECORE_DATA/talk/protein/: box_*.npz and box_*_errors.npz (box_study.py, analyze_box.py --t 1000),
lamella_errors.npz (lamella_errors.py), stamp_summary.json (fig_stamp.py), timing_proteasome_20S.json
(timing_split.py), and forward/runs/h_cost/h_cost_t1000.json for the united-atom build time (clean whole-lamella
multislice timing, explicit H against united atoms, Mac GPU; it replaces the hydrogen-study 1.5x).
Errors are error power over the shot noise power of one tilt (3 e/A^2) in the deck's bands (CONVENTIONS.md);
the proposed pass line is 10%, and 10% / N for an error that is the same in every copy of an average of N.
"""
from __future__ import annotations

import json
import math

import numpy as np
from pathlib import Path

import common as C

REPS = ("ua", "beads", "map3", "map7", "map20")


def main():
    out = {}
    # ---------------------------------------------------------------- representations, 20S box
    box = np.load(C.OUT / "box_proteasome_20S_n1024_L256.npz")
    info = json.loads(str(box["info"]))
    E = np.load(C.OUT / "box_proteasome_20S_n1024_L256_errors.npz")
    T = C.Target("proteasome_20S", beads=False)
    ext = T.pos.max(0) - T.pos.min(0)
    vol = float(np.prod(ext))
    r = dict(all=info["counts"]["all"], ua=info["counts"]["ua"], beads=info["counts"]["beads"],
             vox20=round(vol / 10.0 ** 3, -2), vox7=round(vol / 3.5 ** 3, -3), vox3=round(vol / 1.5 ** 3, -4),
             bbox_A=ext.tolist(), mass_kDa=info["mass_kDa"], P_count=float(E["P_count"]),
             thick_A=info["z1"] - info["z0"], slices=info["n_slices"])
    for k in REPS:
        for b in C.BANDS:
            r[f"box{b}_{k}"] = float(E[f"band{b}_{k}"])
    for b in C.BANDS:
        r[f"box{b}_sig"] = C.band_mean(E["sig_img"], E["q"], b) / float(E["P_count"])
    # build times: united atoms from the hydrogen study (whole lamella, Mac GPU); the rest from timing_split.py
    hc = json.loads((C.DATA / "forward" / "runs" / "h_cost" / "h_cost_t1000.json").read_text())
    hrow = {h["mode"]: h for h in hc["rows"]}
    ex, un = hrow["explicit"], hrow["united atom"]
    ms = lambda h: 1e3 * sum(v for k, v in h["per_slice_s"].items() if k != "streaming")   # multislice per slice
    tj = json.loads((C.OUT / "timing_proteasome_20S.json").read_text())
    R, a = tj["reps"], tj["reps"]["all"]["full"]
    r.update(build_ua_lam=un["per_slice_s"]["potential"] / ex["per_slice_s"]["potential"],
             ms_slice_ex=ms(ex), ms_slice_ua=ms(un), atoms_slice_ex=ex["atoms_per_slice"],
             atoms_slice_ua=un["atoms_per_slice"], build_beads=R["beads"]["full"] / a,
             build_ua=R["ua"]["full"] / a, t_all=a, timing_threads=tj["threads"], fft_share_all=R["all"]["ffts"] / a,
             species_all=R["all"]["channels_per_slice"], species_beads=R["beads"]["channels_per_slice"],
             deposit_ms=1e3 * tj["stamps"]["atoms_deposit_s"], timing_load=tj["load_avg"])
    for d, m in tj["maps"].items():
        r[f"make_map{d}"], r[f"build_map{d}"] = m["make_s"] / a, m["build_s"] / a
    # ---------------------------------------------------------------- whole lamella, 100 nm
    L = np.load(C.OUT / "lamella_errors.npz")
    t = 1000
    Pc = float(L[f"Pcount_{t}"])
    lam = dict(P_count=Pc, zlp=float(L[f"zlp_{t}"]), rows_ab=str(L["rows_ab"]) if "rows_ab" in L.files else None)
    for k in REPS + ("sig",):
        for b in C.BANDS:
            key = f"band{b}_{k}_{t}"
            if key in L.files:
                lam[f"{b}_{k}"] = float(L[key]) / Pc
    lam["zlp_source"], lam["hstudy"] = str(L["zlp_source"]), str(L["hstudy"]) if "hstudy" in L.files else "hydrogen_study"
    r["lamella"] = lam
    # coarse-grained build time: whole benchmark lamella (25 to 800 nm), rows (a) and (b) on the L40S, clean
    # (forward cost.json, nothing else on the GPU); "potential" = macromolecules into the slices (water is continuum)
    if lam["rows_ab"]:
        ta, tb = lam["rows_ab"].split(" minus ")
        ca, cb = (json.loads((C.DATA / "forward" / "runs" / x / "cost.json").read_text())[0] for x in (ta, tb))
        r.update(build_beads_lam=ca["timings_s"]["potential"] / cb["timings_s"]["potential"],
                 pot_beads_s=ca["timings_s"]["potential"], pot_atoms_s=cb["timings_s"]["potential"],
                 n_beads_lam=int(ca["atoms"]), n_atoms_lam=int(cb["atoms"]))
        # HPC build estimates for the slides (v07: no laptop times on slides), from forward's HPC table
        # (forward/hpc_times.json, commit 9efa281): one L40S builds the lookup-table potential of the full 4096²
        # field at 29 ms per 2.5 A slice, with water and macromolecules as atoms (about 2.5e5 atoms per slice), and
        # bins atoms at 16 ns each. One 20S inside a lamella costs its atoms times (slice time / atoms per slice +
        # binning). Beads: the L40S ratio of rows (a) and (b). United atoms: the L40S macromolecule slice potentials
        # of hydrogen_study_mip. Maps: their ratio to all atoms from the CPU timing of the 20S alone. All estimates.
        H = json.loads((Path(__file__).resolve().parents[2] / "forward" / "hpc_times.json").read_text())
        ps, st5 = H["per_slice"], H["stages_200nm_rung5"]
        n_img = st5["binning_atoms_s"] / (1e-9 * ps["binning_ns_per_atom"])       # atoms in one 200 nm image
        hs = json.loads((C.DATA / "forward" / "runs" / "hydrogen_study_mip" / "summary.json").read_text())
        mm = hs["macromolecules_1000"]["potential_s"]
        l40 = dict(source="forward/hpc_times.json", slice_ms=ps["potential_ms_per_slice"],
                   bin_ns=ps["binning_ns_per_atom"], atoms_per_slice=n_img / 800, n_lam=4096, dx_lam=0.244140625,
                   ua_ratio=mm["ua"] / mm["ex"])
        l40["ns_per_atom"] = 1e6 * l40["slice_ms"] / l40["atoms_per_slice"] + l40["bin_ns"]
        t_all = 1e-6 * r["all"] * l40["ns_per_atom"]
        l40["build_ms"] = dict(all=t_all, ua=t_all * l40["ua_ratio"], beads=t_all * r["build_beads_lam"],
                               **{f"map{d}": t_all * r[f"build_map{d}"] for d in ("20", "7", "3")})
        r["l40s"] = l40
    out["rep"] = r
    # ---------------------------------------------------------------- stamps
    S = json.loads((C.OUT / "stamp_summary.json").read_text())
    ts = tj["stamps"]
    st = dict(atoms_20S=r["all"], slices_20S=r["slices"], t_20S_nm=S["20S"]["thickness_nm"],
              t_ribo_nm=S["ribosome"]["thickness_nm"], summary=S,
              make_s=r["t_all"] + ts["K1"]["make_s"] - ts["atoms_s"], copy1_ms=1e3 * ts["K1"]["copy_s"],
              copy_ms={K[1:]: 1e3 * v["copy_s"] for K, v in ts.items() if K.startswith("K")},
              atoms_deposit_ms=1e3 * ts["atoms_deposit_s"], atoms_potential_s=r["t_all"])   # one all-atom time for the deck: the table's
    for key, name in (("20S", "20S"), ("ribosome", "ribo")):
        for b in C.BANDS:
            st[f"one_{b}_{name}"] = S[key][f"band{b}"]["1"]
            for N in (1, 100, 10000):
                K = S[key][f"K_{b}_N{N}"]
                st[f"K_{b}_N{N}_{name}"] = K
                st[f"slab_{b}_N{N}_{name}"] = S[key]["thickness_nm"] / K if K else None
                o = S[key]["orient"][f"K_{b}_N{N}"]                 # over 200 beam directions
                st[f"Kmax_{b}_N{N}_{name}"], st[f"Kmed_{b}_N{N}_{name}"] = o["max"], o["median"]
        st[f"n_orient_{name}"] = S[key]["orient"]["n"]
        st[f"dx_{name}"] = S[key]["orient"]["dx"]
        b0 = json.loads((C.OUT / "isolated_atoms" / "stamp_summary.json").read_text())[key]
        st[f"bond_ratio_{name}"] = {b: [S[key][f"band{b}"][K] / b0[f"band{b}"][K] for K in S[key][f"band{b}"]]
                                    for b in C.BANDS}                  # bonding correction / isolated, scene orientation
        if "px025" in S[key]:                                       # same box at 0.25 A pixels, scene orientation
            st[f"px025_ratio_{name}"] = {b: max(S[key]["px025"][f"ratio{b}"].values()) for b in C.BANDS}
    st["bond_ratio_3A_max"] = max(max(st[f"bond_ratio_{n}"]["3A"]) for n in ("20S", "ribo"))
    st["bond_ratio_3A_min"] = min(min(st[f"bond_ratio_{n}"]["3A"]) for n in ("20S", "ribo"))
    st["dirs"] = {d: round(4 * math.pi / (d / 90.0) ** 2, -1 if d > 10 else -2 if d > 5 else -3) for d in (20, 7, 3)}
    st["make_set_h"] = {d: 4 * math.pi / (d / 90.0) ** 2 * st["make_s"] / 3600 for d in (20, 7, 3)}   # estimate
    # one L40S (estimate): a stamp set needs the all-atom potential of the box in every direction; the box slices
    # cost the lamella's L40S time per slice scaled by pixel count (1024² boxes against the 4096² lamella).
    # Directions: spacing d / radius over the sphere, radius = half the thickness along the beam.
    l40 = r["l40s"]
    rad = {"20S": 90.0, "ribo": 10 * st["t_ribo_nm"] / 2}
    box = {"20S": (info["n"], r["slices"]), "ribo": (1024, round(10 * st["t_ribo_nm"] / 2.5))}
    st["l40s"] = {}
    ribo_atoms = json.loads(str(np.load(C.OUT / "box_ribosome_80S_n1024_L512.npz")["info"]))["counts"]["all"]
    for name in ("20S", "ribo"):
        n, nz = box[name]
        n_at = r["all"] if name == "20S" else ribo_atoms
        per_dir = 1e-3 * l40["slice_ms"] * (n / l40["n_lam"]) ** 2 * nz + 1e-9 * l40["bin_ns"] * n_at
        dirs3 = 4 * math.pi * (rad[name] / 3.0) ** 2
        st["l40s"][name] = dict(per_dir_s=per_dir, dirs_3A=dirs3, set_3A_min=dirs3 * per_dir / 60, box_n=n, slices=nz)
    st["place_ratio"] = st["atoms_deposit_ms"] / st["copy1_ms"]      # spread atoms / place one stamp, CPU timing
    out["stamp"] = st
    out["notes_rep"] = notes_rep(r, tj)
    out["notes_stamp"] = notes_stamp(st, tj)
    (C.OUT / "numbers.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if not k.startswith("notes")}, indent=1)[:3000])
    print(out["notes_rep"])
    print()
    print(out["notes_stamp"])


def sig1(x):
    """One significant figure, for timing ratios from a shared CPU."""
    e = int(math.floor(math.log10(abs(x))))
    v = round(x, -e)
    e = int(math.floor(math.log10(abs(v))))          # 0.099 rounds to 0.1: one figure, not "0.10"
    return f"{v:.{max(0, -e)}f}"


def sci(x):
    e = int(math.floor(math.log10(x)))
    m = x / 10 ** e
    return f"{m:.0f}e{e}" if round(m, 1) != 1 else f"1e{e}"


def notes_rep(r, tj):
    l40 = r["l40s"]
    return "\n".join([
        "- Error: error power over the shot noise power of one tilt (3 e/Å²), averaged over each band",
        "- Left: 100 nm lamella with one protein model swapped; dashed points are estimates from the map blur",
        "- Right: one 20S proteasome alone; its error repeats in every copy, so an average of N needs 10% / N",
        f"- Build on one L40S (estimate, forward HPC table): {l40['slice_ms']:.0f} ms per slice of "
        f"{l40['atoms_per_slice'] / 1e5:.1f} × 10⁵ atoms plus {l40['bin_ns']:.0f} ns per atom binning, so "
        f"{l40['build_ms']['all']:.0f} ms per 20S proteasome; beads {r['build_beads_lam']:.1f}× from the L40S bead run",
        "- Protein bonding correction assumed (0.92 ± 0.04 at low q), about ±9% in protein contrast",
    ])


def notes_stamp(st, tj):
    g, b = st["l40s"]["20S"], st["l40s"]["ribo"]
    return "\n".join([
        "- Stamp: slab sum of the all-atom potential, placed at its potential-weighted depth, free propagation in between",
        f"- {st['n_orient_20S']} random beam directions per molecule, line = median, band = range; bonding lowers "
        f"these errors {100 * (1 - st['bond_ratio_3A_max']):.0f} to {100 * (1 - st['bond_ratio_3A_min']):.0f}%, same "
        "counts",
        f"- Worst direction at 3 Å: {max(st['Kmax_3A_N100_20S'], st['Kmax_3A_N100_ribo'])} stamps for averages of 100, "
        f"{st['Kmax_3A_N10000_20S']} (20S proteasome) and {st['Kmax_3A_N10000_ribo']} (ribosome) for 10,000",
        f"- Make on one L40S (estimate): {g['per_dir_s']:.1f} s per direction; 3 Å needs about {about(g['dirs_3A'])} "
        f"directions for the 20S proteasome ({g['set_3A_min']:.0f} min), {about(b['dirs_3A'])} for the ribosome "
        f"({b['set_3A_min'] / 60:.1f} h)",
        f"- Place: one stamp {st['place_ratio']:.0f}× faster than spreading the atoms it replaces (CPU timing); slice "
        "FFTs are shared by every molecule",
    ])


def about(x):
    """Two significant figures with separators."""
    e = int(math.floor(math.log10(abs(x))))
    return f"{round(x, 1 - e):,.0f}"


if __name__ == "__main__":
    main()
