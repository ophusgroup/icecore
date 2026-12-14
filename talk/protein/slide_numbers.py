"""Collect every number the protein slides use, from the saved results, into numbers.json (with the notes).

    python slide_numbers.py

Reads $ICECORE_DATA/talk/protein/: box_*.npz and box_*_errors.npz (box_study.py, analyze_box.py --t 1000),
lamella_errors.npz (lamella_errors.py), stamp_summary.json (fig_stamp.py), and timing_proteasome_20S.json
(timing_split.py) for the build times if it exists. Writes numbers.json there.
N_max = counting noise of one tilt / error power: the number of particles we can average before an error
that repeats in every copy shows (deck CONVENTIONS.md).
"""
from __future__ import annotations

import json
import math

import numpy as np

import common as C


def band(y, q, name):
    return C.band_mean(y, q, name)


def main():
    out = {}
    # ---------------------------------------------------------------- representations, 20S box
    box = np.load(C.OUT / "box_proteasome_20S_n1024_L256.npz")
    info = json.loads(str(box["info"]))
    E = np.load(C.OUT / "box_proteasome_20S_n1024_L256_errors.npz")
    T = C.Target("proteasome_20S", beads=False)
    ext = T.pos.max(0) - T.pos.min(0)
    vol = float(np.prod(ext))
    tp = info["t_potential"]
    r = dict(all=info["counts"]["all"], ua=info["counts"]["ua"], beads=info["counts"]["beads"],
             vox20=round(vol / 10.0 ** 3, -2), vox8=round(vol / 4.0 ** 3, -3), vox4=round(vol / 2.0 ** 3, -4),
             bbox_A=ext.tolist(), mass_kDa=info["mass_kDa"], t_all=tp["all"], t_ua=tp["ua"], t_beads=tp["beads"],
             build_ua=tp["ua"] / tp["all"], build_beads=tp["beads"] / tp["all"], P_count=float(E["P_count"]),
             thick_A=info["z1"] - info["z0"], slices=info["n_slices"])
    for k in ("ua", "beads", "map4", "map8", "map20"):
        r[f"box20_{k}"] = float(E[f"band20A_{k}"])
        r[f"box4_{k}"] = float(E[f"band4A_{k}"])
        r[f"rel_{k}"] = {f"{d}A": float(np.interp(1 / d, E["q"], E[f"rel_{k}"])) for d in (20, 8, 4)}
    for k in ("ua", "beads", "map4", "map8", "map20"):
        r[f"nmax4_{k}"] = 1.0 / r[f"box4_{k}"]
    r["timing_source"] = "box_study.py t_potential (busy CPU)"
    tf = C.OUT / "timing_proteasome_20S.json"
    if tf.exists():                       # cleaner timing, with the FFT share (timing_split.py)
        R = json.loads(tf.read_text())["reps"]
        r.update(t_all=R["all"]["full"], t_ua=R["ua"]["full"], t_beads=R["beads"]["full"],
                 build_ua=R["ua"]["full"] / R["all"]["full"], build_beads=R["beads"]["full"] / R["all"]["full"],
                 fft_share_all=R["all"]["ffts"] / R["all"]["full"], deposits_ua=R["ua"]["deposits"],
                 species_all=R["all"]["channels_per_slice"], species_beads=R["beads"]["channels_per_slice"],
                 timing_source="timing_split.py, best of 2, CPU")
    # united atoms in the table: the deck's number, from the forward hydrogen study (proteins and RNA of the
    # whole cell1000 lamella, potential build on the Mac GPU, explicit and united atoms back to back)
    hs = json.loads((C.DATA / "forward" / "runs" / "hydrogen_study" / "summary.json").read_text())
    sp = [hs[f"macromolecules_{t}"]["speedup_potential"] for t in (250, 1000)]
    r.update(speedup_ua_field=sp, build_ua_field=1.0 / float(np.mean(sp)), build_ua_box=r["build_ua"])
    r["sig20_target"] = band(E["sig_img"], E["q"], "20A") / float(E["P_count"])
    r["sig4_target"] = band(E["sig_img"], E["q"], "4A") / float(E["P_count"])
    # ---------------------------------------------------------------- whole lamella, 100 nm
    L = np.load(C.OUT / "lamella_errors.npz")
    t = 1000
    Pc = float(L[f"Pcount_{t}"])
    qL = L["q"]
    lam = dict(P_count=Pc, zlp=float(L[f"zlp_{t}"]))
    lam["ua20"] = band(L[f"ua_{t}"], qL, "20A") / Pc
    lam["sig20"] = band(L[f"sig_{t}"], qL, "20A") / Pc
    for k in ("map4", "map8", "map20"):
        lam[f"{k}20"] = band(L[f"{k}_{t}"], qL, "20A") / Pc
    if f"beads_{t}" in L.files:
        lam["beads20"] = band(L[f"beads_{t}"], qL, "20A") / Pc
        lam["beads_source"] = "rows (a) minus (b), rung 5"
    else:
        rel = E["img_beads"] / E["sig_img"]
        lam["beads20"] = band(np.interp(qL, E["q"], rel) * L[f"sig_{t}"], qL, "20A") / Pc
        lam["beads_source"] = "estimate from the 20S box"
    r["lamella"] = lam
    out["rep"] = r
    # ---------------------------------------------------------------- stamps
    S = json.loads((C.OUT / "stamp_summary.json").read_text())
    st = dict(atoms_20S=r["all"], slices_20S=r["slices"], K_20S=S["20S"]["K_needed_4A"],
              K_ribo=S["ribosome"]["K_needed_4A"], t_20S_nm=S["20S"]["thickness_nm"],
              t_ribo_nm=S["ribosome"]["thickness_nm"],
              one20_20S=S["20S"]["band20A"]["1"], one20_ribo=S["ribosome"]["band20A"]["1"],
              one4_20S=S["20S"]["band4A"]["1"], one4_ribo=S["ribosome"]["band4A"]["1"])
    st["nmax4_one_20S"] = 1.0 / st["one4_20S"]
    st["nmax4_one_ribo"] = 1.0 / st["one4_ribo"]
    st["nmax4_K_20S"] = 1.0 / S["20S"]["band4A"][str(st["K_20S"])]
    st["nmax4_K_ribo"] = 1.0 / S["ribosome"]["band4A"][str(st["K_ribo"])]
    st["slab_20S_nm"] = st["t_20S_nm"] / st["K_20S"]
    st["slab_ribo_nm"] = st["t_ribo_nm"] / st["K_ribo"]
    lam_A = 0.019687
    st["dof4_nm"] = 16.0 / lam_A / 10
    rel1 = r["rel_stamp1"] if "rel_stamp1" in r else None
    Es = np.load(C.OUT / "box_proteasome_20S_n1024_L256_stamps_errors.npz")
    st["rel4_one_20S"] = float(np.interp(0.25, Es["q"], Es["rel_stamp1"]))
    st["rel4_at40"] = st["rel4_one_20S"] * (40 / st["t_20S_nm"]) ** 2
    st["rel4_at80"] = st["rel4_one_20S"] * (80 / st["t_20S_nm"]) ** 2
    st["dirs20"] = round(4 * math.pi / (20.0 / 90.0) ** 2, -1)
    st["dirs4"] = round(4 * math.pi / (4.0 / 90.0) ** 2, -2)
    out["stamp"] = st
    out["notes_rep"] = notes_rep(r)
    out["notes_stamp"] = notes_stamp(st, r)
    (C.OUT / "numbers.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if not k.startswith("notes")}, indent=1))
    print(out["notes_rep"])
    print()
    print(out["notes_stamp"])


def about(x):
    """Two significant figures, with thousands separators: 4189 -> '4,200', 116.5 -> '120'."""
    e = int(math.floor(math.log10(abs(x))))
    return f"{round(x, 1 - e):,.0f}"


def sci(x):
    e = int(math.floor(math.log10(x)))
    m = x / 10 ** e
    return f"{m:.0f} × 10^{e}" if round(m, 1) != 1 else f"10^{e}"


def notes_rep(r):
    lam = r["lamella"]
    beads_note = ("comes from benchmark rows (a) and (b)" if "rows" in lam["beads_source"]
                  else "is an estimate until benchmark row (a) finishes")
    return (
        "This slide asks how much detail the macromolecules need, and at which resolution. We compare residue "
        "beads, a density map at a stated resolution, and united atoms against all atoms with explicit hydrogens. "
        "The y axis is the error power of the image over the counting noise of one tilt, at 3 e/Å² through a "
        "100 nm lamella. This is the adequacy test from the noise slide. The images use 3 µm underfocus, measured "
        "at the mid-plane of the lamella on the left and at the center of the molecule on the right.\n\n"
        "The left panel is the whole field of a 100 nm lamella, which is what matters for one tomogram near 20 Å. "
        "The united-atom curve comes from our hydrogen study (proteins and RNA, without water). The map curves are "
        "estimates: an ideal map at resolution d multiplies the potential by its blur, so its error is (1 - T)² "
        f"times the signal. The bead curve {beads_note}. In the 20 Å band (16 to 25 Å), united atoms sit at "
        f"{sci(lam['ua20'])} of the noise, beads at {sci(lam['beads20'])}, and a 20 Å map at "
        f"{lam['map2020']:.1f}. All of them are adequate for one tomogram.\n\n"
        "The right panel is one 20S proteasome in its window, which is what matters for subtomogram averaging. "
        "This error repeats in every copy, so averaging does not remove it. We read it as N_max, the counting "
        "noise of one tilt over the error power, which is the number of particles we can average before the "
        f"error shows; the right axis gives it. In the 4 Å band (3.2 to 5 Å), N_max is about {about(r['nmax4_beads'])} "
        f"for beads, {about(r['nmax4_map4'])} for a 4 Å map and {about(r['nmax4_ua'])} for united atoms. A 4 Å "
        "average of more than a few thousand particles needs the full atomic model, hydrogens included.\n\n"
        f"The table gives the cost and the input of each option for the 20S ({r['mass_kDa']:.0f} kDa). Build times "
        "are relative to all atoms with hydrogens. United atoms build the potential of the proteins and RNA in the "
        f"whole lamella about {1 / r['build_ua_field']:.1f} times faster, from our "
        "hydrogen study at 25 and 100 nm. We timed beads only for the 20S alone, in a 256 Å box on one CPU. There "
        f"the Fourier transforms take {100 * r['fft_share_all']:.0f}% of the time, one per element or bead type in "
        f"each slice. Beads have {r['all'] / r['beads']:.0f} times fewer scatterers than atoms, but on average "
        f"{r['species_beads']:.0f} bead types per slice instead of {r['species_all']:.0f} elements, so they take "
        f"{r['build_beads']:.1f} times longer. In the same box united atoms save only "
        f"{100 * (1 - r['build_ua_box']):.0f}%, because the transforms do not change. A map at 20 Å has about {r['vox20']:,.0f} voxels, while a map at 4 Å has about "
        f"{r['vox4']:,.0f}, more than five times the number of atoms. A map from cryoEM also needs an absolute "
        "scale in volts, which the map itself does not give.\n\n"
        "Limits: the 20S sits alone in vacuum, in its scene orientation, on 0.25 Å pixels with 2.5 Å slices. "
        "The maps are ideal maps, the exact potential blurred so that the amplitude halves at the stated "
        "resolution. Our reference uses neutral, isolated atoms, "
        "with no bonding or charge, and these change the potential at low resolution as well.")


def notes_stamp(st, r):
    return (
        "The idea here is to skip atoms and potentials for the macromolecules. Each molecule becomes a "
        "precomputed complex transmission, a stamp, that we multiply into the wave at the depth of the "
        f"molecule. The 20S proteasome is {st['atoms_20S']:,} atoms and {st['slices_20S']} slices of 2.5 Å; "
        "as a stamp it is one complex image.\n\n"
        "We tested how thin a stamp has to be. We took the 20S and a ribosome from the scene, in their scene "
        "orientations, alone in a small box, and compared stamps with full multislice through the same molecule. "
        "A molecule of thickness t is split into K slabs of thickness t/K, and each slab becomes one transmission "
        f"at its potential-weighted depth. Along the beam the 20S is {st['t_20S_nm']:.0f} nm thick and the "
        f"ribosome {st['t_ribo_nm']:.0f} nm. The y axis is the same as on the protein slide: error power in the "
        "molecule's window over the counting noise of one tilt, and N_max on the right axis, with images at 3 µm underfocus measured at the "
        "center of the molecule.\n\n"
        f"At 20 Å one stamp is far below every threshold, {sci(st['one20_20S'])} of the noise for the 20S and "
        f"{sci(st['one20_ribo'])} for the ribosome. Near 4 Å one stamp gives N_max of about "
        f"{about(st['nmax4_one_20S'])} for the 20S and {about(st['nmax4_one_ribo'])} for the ribosome. To keep "
        f"N_max above 10^4, a stamp can be at most about {st['slab_20S_nm']:.0f} nm thick for the 20S and about "
        f"{st['slab_ribo_nm']:.0f} nm for the ribosome, so the 20S needs {st['K_20S']} stamps "
        f"(N_max {about(st['nmax4_K_20S'])}) and the ribosome {st['K_ribo']} (N_max {about(st['nmax4_K_ribo'])}). The larger "
        "molecule needs thinner stamps because its signal, and therefore its error, is larger.\n\n"
        f"The usual depth of field, d²/λ, is {st['dof4_nm']:.0f} nm at 4 Å and 300 kV. One stamp of the 20S "
        f"already has an error of {100 * st['rel4_one_20S']:.1f}% of its signal power at 4 Å. Scaling this as the "
        f"square of the thickness, a 40 nm stamp would be near {100 * st['rel4_at40']:.0f}% and an 80 nm stamp "
        f"near {100 * st['rel4_at80']:.0f}% (rough estimates). The depth of field is the right scale for one "
        "image, but averaging needs stamps several times thinner.\n\n"
        "The stamp leaves several problems open. A rotation about the beam only rotates the stamp, but every "
        "beam direction needs its own stamp, or a 3D potential that we rotate and project for every copy. "
        "If neighboring directions are spaced by the resolution over the radius, the 20S needs roughly "
        f"{st['dirs20']:,.0f} directions at 20 Å and {st['dirs4']:,.0f} at 4 Å (estimate). Flexible molecules have "
        "no single stamp. The hydration shell belongs to the water question. We have not trained anything: "
        "a learned surrogate would predict these stamps from a coarse description of each molecule, and this "
        "test sets how accurate it has to be.")


if __name__ == "__main__":
    main()
