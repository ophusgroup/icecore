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
    lam = r["lamella"]
    return "\n".join([
        "- Error: image error power / shot noise power of one tilt (3 e/Å², <I_zlp> "
        f"{lam['zlp']:.3f} at 100 nm, from {lam['zlp_source']}); band means 16-25, 5.6-8.75, 2.4-3.75 Å",
        f"- Left: coarse-grained = benchmark rows (a) - (b), both continuum water ({lam['rows_ab']}); united atom = "
        f"{lam['hstudy']}; maps estimated as (1 - T)² × signal",
        "- Right: 20S alone in vacuum, scene orientation, 0.25 Å pixels, 2.5 Å slices, 3 µm underfocus at its "
        "centre; maps = exact potential blurred to half amplitude at 1/d",
        f"- Build: table = 20S alone, 1024² × {r['slices']} slices, M3 Max CPU, best of 5; all atoms {r['t_all']:.2f} s, "
        f"{r['deposit_ms']:.0f} ms of it spreading atoms, the rest FFTs; whole lamella: beads {r['pot_beads_s']:.0f} "
        f"against {r['pot_atoms_s']:.0f} s (L40S), united atoms {r['ms_slice_ua']:.1f} against {r['ms_slice_ex']:.1f} ms "
        "per slice (Mac GPU)",
        "- Bonding correction on every organic atom, 0.92 ± 0.04 at low q: assumed, no protein mean inner "
        "potential measured; ±9% in protein contrast",
    ])


def notes_stamp(st, tj):
    d = st["dirs"]
    r = st["px025_ratio_ribo"]["3A"]
    return "\n".join([
        "- Stamp: slab sum of the all-atom potential, exp(iσV - A/2), at the potential-weighted depth; free "
        "propagation between stamps",
        f"- Box: 20S and ribosome alone in vacuum, {st['n_orient_20S']} random beam directions each, isolated atoms, "
        f"3 µm underfocus at the centre; ribosome at {st['dx_ribo']:g} Å pixels, 3 Å band within {100 * (r - 1):.0f}% "
        "at 0.25 Å",
        f"- Worst direction, average of 10,000 at 3 Å: {st['Kmax_3A_N10000_20S']} stamps (20S), "
        f"{st['Kmax_3A_N10000_ribo']} (ribosome); bonding correction lowers these errors "
        f"{100 * (1 - st['bond_ratio_3A_max']):.0f} to {100 * (1 - st['bond_ratio_3A_min']):.0f}%, same counts (estimate)",
        f"- M3 Max CPU, 20S: make {st['make_s']:.2f} s per direction (all-atom potential + slab sums); place one "
        f"copy {st['copy1_ms']:.1f} ms per stamp (shift and add into a 4096² slice) against {st['atoms_deposit_ms']:.1f} "
        "ms to spread its atoms; FFTs shared by every molecule in a slice",
        f"- Beam directions per molecule, spaced d / radius, 20S (estimate): {d[20]:,.0f} at 20 Å, {d[7]:,.0f} at 7 Å, "
        f"{d[3]:,.0f} at 3 Å; make {st['make_set_h'][20] * 60:.0f} min, {st['make_set_h'][7] * 60:.0f} min, "
        f"{st['make_set_h'][3]:.1f} h",
    ])


if __name__ == "__main__":
    main()
