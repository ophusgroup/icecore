"""Numbers for the synthesis slides (Tradeoffs grid and take-home messages), from saved runs.

    ~/data/icecore/env/scene/bin/python grid_numbers.py [--rowc TAG] [--rowb TAG] [--rowa TAG] [--cost TAG]

Every cell of the grid is scored against rung 5 of row (c), our best model, exactly as
forward/scripts/grid.py does: full-field power spectrum of (contrast image of the cell minus contrast
image of the reference), averaged over the band near 20 A (16-25 A) and near 4 A (3.2-5 A), over the
counting noise of one tilt, 1/(3 e/A^2 <I_zlp>). N_max = noise / error.

- 20 A, one tomogram: t_max = thickest lamella with N_max >= 1 (log interpolation, as grid.py).
- 4 A, averaging: N_max at 200 nm of the SYSTEMATIC error only (the part that repeats in every copy).
  Row (c): the whole error is systematic (same water in cell and reference).
  Row (b), rung 5: the water session's split (talk/water/continuum_error.py, `band_4A_sys` with two seeds, else `band_4A_sys1`).
  Row (b), rung 4: rung-5 split combined with the rung 4 vs 5 error of row (c) (estimate).
  Rows (a), (b), rungs 1-3: the total error includes random solvent texture, so total N_max is a lower bound.
- Cost: physics per image from cost_table.json (rung k / rung 5 at the thickest lamella whose times scale linearly, atoms in memory);
  sample per row from the run summaries (wall time of the whole pass, same machine only).

Writes grid_numbers.json next to this script. Each value carries a provenance tag:
'standin' (256 A stand-in scene), 'seed1' (one water seed), 'estimate', 'pending' or '' (final).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = Path("~/data/icecore").expanduser()
RUNS = DATA / "forward" / "runs"

spec = importlib.util.spec_from_file_location("metrics", REPO / "forward" / "icefwd" / "metrics.py")
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

DOSE = 3.0
T_STATED = 2000.0       # A, the thickness at which N_max near 4 A is quoted (200 nm)


def t_max(tnm, nmax):
    """Thickest lamella with N_max >= 1 (log-log interpolation), flag '>' if it passes at the thickest."""
    r = -np.log(np.asarray(nmax, float))
    lt = np.log(np.asarray(tnm, float))
    if r[0] >= 0:
        return float(tnm[0]), "<"
    for i in range(len(r) - 1):
        if r[i] < 0 <= r[i + 1]:
            return float(np.exp(lt[i] + (lt[i + 1] - lt[i]) * (-r[i]) / (r[i + 1] - r[i]))), ""
    return float(tnm[-1]), ">"


def seeds_of(tag):
    return sorted(p.name for p in (RUNS / tag).glob("seed*") if (p / "summary.json").exists())


def summary(tag):
    s = sorted((RUNS / tag).glob("seed*/summary.json"))
    return json.loads(s[0].read_text()) if s else None


def band_errors(row_tag, ref_tag, th, idx, qc, nb, dx, rungs):
    ref = {t: np.load(RUNS / ref_tag / "images" / f"r5_t{int(t)}.npy") for t in th}
    out = {}
    for r in rungs:
        files = [RUNS / row_tag / "images" / f"r{r}_t{int(t)}.npy" for t in th]
        if not all(f.exists() for f in files):
            continue
        e = {b: [] for b in M.BANDS}
        for t, f in zip(th, files):
            p = M.radial_psd(np.load(f) - ref[t], dx, idx, nb)
            for b, (lo, hi) in M.BANDS.items():
                e[b].append(M.band_mean(p, qc, lo, hi))
        out[r] = e
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--rowc", default="cell1000s_rowc", help="row (c) tag; rung 5 of its first seed is the reference")
    ap.add_argument("--rowb", default="cell1000s_rowb")
    ap.add_argument("--rowa", default="cell1000m_rowa")
    ap.add_argument("--cost", default="standin_F256_px0.25_dz2.5", help="tag holding cost_table.json")
    ap.add_argument("--out", default=str(HERE / "grid_numbers.json"))
    a = ap.parse_args()

    A = np.load(RUNS / a.rowc / "analysis.npz")
    th = [float(t) for t in A["thicknesses"]]
    tnm = [t / 10 for t in th]
    k200 = th.index(T_STATED)
    shot = np.array([1.0 / (DOSE * float(A[f"mean_I5_{int(t)}"])) for t in th])
    s0 = summary(a.rowc)
    n, dx = s0["n"], s0["dx"]
    idx, qc, _ = M.ring_bins(n, dx, nbins=240, q_max=0.36)
    nb = len(qc)
    rowc_seeds = seeds_of(a.rowc)
    seed_tag = "" if len(rowc_seeds) > 1 else "seed1"

    G = dict(made=datetime.now().isoformat(timespec="minutes"), rowc=a.rowc, rowb=a.rowb, rowa=a.rowa,
             cost_tag=a.cost, dose=DOSE, t_stated_nm=T_STATED / 10, thicknesses_nm=tnm,
             shot_psd=shot.tolist(), mean_I_zlp=[float(A[f"mean_I5_{int(t)}"]) for t in th],
             rowc_seeds=rowc_seeds, cells={}, rows={}, columns={})

    rows = {"c": a.rowc, "b": a.rowb, "a": a.rowa}
    errs = {}
    for row, tag in rows.items():
        if not (RUNS / tag / "images").exists():
            G["rows"][row] = dict(tag=tag, status="pending")
            continue
        errs[row] = band_errors(tag, a.rowc, th, idx, qc, nb, dx, [1, 2, 3, 4, 5])
        G["rows"][row] = dict(tag=tag, status="done", seeds=seeds_of(tag))

    # water session: systematic part of continuum water (row b rung 5 vs row c rung 5)
    W = None
    wf = DATA / "talk" / "water" / "continuum_error.npz"
    if wf.exists():
        W = np.load(wf, allow_pickle=True)
        w_rowc = str(W["rowc"]) if "rowc" in W.files else "cell1000s_rowc"
        w_seed2 = bool(W["have_seed2"]) if "have_seed2" in W.files else False
        # two seeds: Sys = PSD(c_b - mean seed) - S/2 (unbiased); one seed: |1 - H|^2 PSD(c_b)
        w_key = "sys" if (w_seed2 and f"band_4A_sys_{int(T_STATED)}" in W.files) else "sys1"

    for row, E in errs.items():
        for r, e in E.items():
            key = f"{row}{r}"
            if row == "c" and r == 5:
                G["cells"][key] = dict(reference=True)
                continue
            n20 = (shot / np.maximum(e["20A"], 1e-30)).tolist()
            n4 = (shot / np.maximum(e["4A"], 1e-30)).tolist()
            tm, flag = t_max(tnm, n20)
            cell = dict(nmax20=n20, nmax4_total=n4, t_max20_nm=tm, t_max20_flag=flag,
                        nmax20_min=float(min(n20)))
            prov = [seed_tag] if seed_tag else []
            if row == "c":
                cell.update(nmax4=n4[k200], nmax4_kind="systematic, full field")
            elif row == "b" and r == 5 and W is not None:
                sys4 = float(W[f"band_4A_{w_key}_{int(T_STATED)}"])
                cell.update(nmax4=float(shot[k200] / sys4), nmax4_kind="systematic part (water session split)",
                            nmax4_source=f"talk/water continuum_error.npz (rowc {w_rowc}, {w_key}, seed 2 {'yes' if w_seed2 else 'no'})")
                if not w_seed2 and "seed1" not in prov:
                    prov.append("seed1")
            elif row == "b" and r == 4 and W is not None and "c" in errs:
                sys4 = float(W[f"band_4A_{w_key}_{int(T_STATED)}"])
                c4 = errs["c"][4]["4A"][k200]
                cell.update(nmax4=float(shot[k200] / (sys4 + c4)), nmax4_kind="estimate: rung-5 split plus rung 4 vs 5",
                            nmax4_source="talk/water continuum_error.npz + row c rung 4")
                if not w_seed2 and "seed1" not in prov:
                    prov.append("seed1")
                prov.append("estimate")
            else:
                cell.update(nmax4=n4[k200], nmax4_kind="lower bound: total error includes random solvent texture",
                            nmax4_bound=">=")
            cell["prov"] = prov
            G["cells"][key] = cell

    # row (a): protein session's 20S estimate when the benchmark row is not there
    pn = DATA / "talk" / "protein" / "numbers.json"
    if pn.exists():
        P = json.loads(pn.read_text())["rep"]
        G["protein_20S"] = dict(
            source="talk/protein numbers.json (20S alone in vacuum, 100 nm counting noise)",
            nmax4_beads=1.0 / P["box4_beads"], nmax4_ua=1.0 / P["box4_ua"], nmax4_map4=1.0 / P["box4_map4"],
            nmax20_beads_lamella=P["lamella"]["P_count"] / P["lamella"]["beads20"],
            build_beads=P["build_beads"], build_ua=P["build_ua"])

    # ---------------------------------------------------------------- costs
    cf = RUNS / a.cost / "cost_table.json"
    if cf.exists():
        C = json.loads(cf.read_text())
        trows = sorted(C["rows"], key=lambda r: r["thickness_nm"])
        # thickest lamella whose times still scale linearly from the one below (within 15% per rung);
        # a time far above linear is memory pressure on a shared GPU, not the cost of the physics
        big, outliers = trows[0], []
        for lo, hi in zip(trows, trows[1:]):
            f = hi["thickness_nm"] / lo["thickness_nm"]
            bad = [r for r in range(1, 6) if hi[f"rung{r}_s"] > 1.15 * f * lo[f"rung{r}_s"]]
            if bad:
                outliers.append(dict(thickness_nm=hi["thickness_nm"], rungs=bad,
                                     over_linear=[hi[f"rung{r}_s"] / (f * lo[f"rung{r}_s"]) for r in bad]))
                break
            big = hi
        rel = {r: big[f"rung{r}_s"] / big["rung5_s"] for r in range(1, 6)}
        G["columns"] = {str(r): dict(cost_rel=rel[r], cost_s=big[f"rung{r}_s"]) for r in range(1, 6)}
        G["cost_note"] = dict(tag=a.cost, n=C["n"], pixel=C["pixel"], footprint=C["footprint"], device=C["device"],
                              thickness_nm=big["thickness_nm"], outliers=outliers,
                              prov="standin" if "standin" in a.cost else "")
    sm = {}
    # row (c) runs on each machine, so every row's pass cost has a same-machine reference
    for tag in ("cell1000s_rowc", "cell1000m_rowc"):
        s = summary(tag)
        if s is not None and tag != a.rowc:
            tmg = s["timings_s"]
            sm["c_" + tag.replace("cell1000", "")[:1]] = dict(
                tag=tag, wall_s=s["wall_s"], streaming_s=s["wall_s"] - sum(tmg.values()),
                potential_s=tmg.get("potential", 0) + tmg.get("scene_bin", 0), continuum_s=0.0,
                multislice_s=tmg.get("transmission", 0) + tmg.get("multislice", 0), atoms=float(s["atoms"]),
                slices=int(round(max(s["thicknesses"]) / s["slice_A"])))
    for row, tag in rows.items():
        s = summary(tag)
        if s is None:
            continue
        tmg = s["timings_s"]
        sm[row] = dict(tag=tag, wall_s=s["wall_s"], streaming_s=s["wall_s"] - sum(tmg.values()),
                       potential_s=tmg.get("potential", 0) + tmg.get("scene_bin", 0),
                       continuum_s=tmg.get("continuum", 0),
                       multislice_s=tmg.get("transmission", 0) + tmg.get("multislice", 0),
                       atoms=float(s["atoms"]), device=s.get("device", ""),
                       slices=int(round(max(s["thicknesses"]) / s["slice_A"])))
    G["row_cost"] = sm
    # relative pass cost, only between runs made on the same machine (tag letter s = this Mac, m = L40S)
    def machine(tag):
        return tag.replace("cell1000", "")[:1]
    crefs = [k for k in sm if k == "c" or k.startswith("c_")]
    for row in [r for r in sm if r in ("a", "b", "c")]:
        same = [k for k in crefs if machine(sm[k]["tag"]) == machine(sm[row]["tag"])]
        if same:
            sm[row]["rel_to_c"] = sm[row]["wall_s"] / sm[same[0]]["wall_s"]
            sm[row]["rel_ref"] = sm[same[0]]["tag"]
    # row c on the Mac is the timing reference for the take-home on sample cost
    c = sm.get("c")
    if "c_s" in sm:
        cs = sm["c_s"]
        G["sample_cost_mac"] = dict(water_over_physics=cs["streaming_s"] / (cs["potential_s"] + cs["multislice_s"]),
                                    water_over_potential=cs["streaming_s"] / cs["potential_s"],
                                    multislice_share=cs["multislice_s"] / cs["wall_s"], tag=cs["tag"])
    if c:
        G["sample_cost"] = dict(water_over_potential=c["streaming_s"] / c["potential_s"],
                                water_over_physics=c["streaming_s"] / (c["potential_s"] + c["multislice_s"]),
                                multislice_share=c["multislice_s"] / c["wall_s"],
                                per_slice_s=dict(streaming=c["streaming_s"] / c["slices"],
                                                 potential=c["potential_s"] / c["slices"],
                                                 multislice=c["multislice_s"] / c["slices"]),
                                tag=c["tag"])

    # ---------------------------------------------------------------- motion (closed form)
    df = REPO / "talk" / "motion" / "differ.json"
    cm = REPO / "talk" / "motion" / "cost_model.json"
    if df.exists():
        D = json.loads(df.read_text())
        mot = dict(thickness_nm=D["thickness_A"] / 10, frames=D["frames"],
                   damage20=D["bands"]["20A"]["GG_amplitude_first_tilt"],
                   damage4=D["bands"]["4A"]["GG_amplitude_first_tilt"],
                   water20=D["bands"]["20A"]["water_R"]["0.37"], water4=D["bands"]["4A"]["water_R"]["0.37"],
                   tilt_half4_mrad=D["bands"]["4A"]["tilt_for_half_amplitude_at_face_mrad"],
                   prov="estimate")
        if cm.exists():
            K = json.loads(cm.read_text())["minutes"]
            mot["frames_cost"] = K["One tilt in 10 frames"] / K["One static image"]
        mres = sorted((DATA / "talk" / "motion" / "mallard").glob("motion_*"))
        mot["benchmark_runs"] = [p.name for p in mres]
        G["motion"] = mot

    # ---------------------------------------------------------------- coarse pixels with add-back
    # Scored against the zero-loss counting noise of one tilt, as the grid is (the sample potential piece's
    # summary, Talks/2026_CZI_cryoET/sample_potential/coarse_pixel_summary.json). The lowest N_max over
    # 25-800 nm sits near 400 nm, where the zero-loss noise starts to rise steeply.
    cps = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/sample_potential/"
               "coarse_pixel_summary.json")
    if cps.exists():
        S = json.loads(cps.read_text())
        G["coarse_pixel"] = dict(source=str(cps), noise=S["noise"], grids={
            n_: dict(dx=g["dx"], forward_s=g.get("forward_s"),
                     nmax20=g["add-back"]["N_max_20A"], nmax4=g["add-back"]["N_max_4A"],
                     nmax20_min=min(g["add-back"]["N_max_20A"]),
                     nmax4_min=min(g["add-back"]["N_max_4A"]) if g["add-back"]["N_max_4A"] else None,
                     nmax20_min_noterm=min(g["no term"]["N_max_20A"]))
            for n_, g in S["grids"].items()})

    Path(a.out).write_text(json.dumps(G, indent=1))
    # short report
    print(f"ref {a.rowc} seeds {rowc_seeds}; cost {a.cost}")
    for key in sorted(G["cells"]):
        cl = G["cells"][key]
        if cl.get("reference"):
            print(key, "reference")
            continue
        print(f"{key}: 20A t_max {cl['t_max20_flag']}{cl['t_max20_nm']:.0f} nm (min N {cl['nmax20_min']:.3g})  "
              f"4A N_max@200 {cl.get('nmax4_bound', '')}{cl['nmax4']:.3g}  [{cl['nmax4_kind']}] {cl['prov']}")
    for r, v in G["columns"].items():
        print("rung", r, f"cost {v['cost_rel']:.3f}")
    for r, v in sm.items():
        print("row", r, {k: (round(x, 3) if isinstance(x, float) else x) for k, x in v.items()})
    print("sample cost", G.get("sample_cost"))
    print("motion", G.get("motion"))
    print("protein", G.get("protein_20S"))


if __name__ == "__main__":
    main()
