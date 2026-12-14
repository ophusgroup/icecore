"""Numbers for the synthesis slides (Tradeoffs grid and take-home messages), from saved runs.

    ~/data/icecore/env/scene/bin/python grid_numbers.py [--t 200]

Accuracy (v04 conventions, talk/deck/CONVENTIONS.md): error power over the shot noise power of one tilt
(Poisson noise of a 3 e/A^2 energy-filtered image), band means in the 20 A (16-25 A), 7 A (5.6-8.75 A)
and 3 A (2.4-3.75 A) bands, relative to our best model (row c rung 5, inelastic multislice, atomic water).
Proposed pass line: 10% of the shot noise of one tilt; for an average of N particles the systematic part
must stay under 10% / N. The error spectra come from error_table.py (error_table.json), which splits
each cell's error into the part that repeats in every copy (systematic) and the part that does not.

Cost (clean timings only): physics per image from the forward cost table (runs/<cost>/cost_table.json,
4096^2 of the 1000 A cell, GPU not shared) at the stated thickness; sample per row from the run summaries
of rows made on the L40S workstation with the GPU not shared (wall time of one nested 25-800 nm pass).

Writes grid_numbers.json next to this script.
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
DATA = Path("~/data/icecore").expanduser()
RUNS = DATA / "forward" / "runs"
DROP = Path("/Users/cophus/Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET")

PASS = 0.1                      # proposed pass line, fraction of the shot noise power of one tilt
BANDS = ["20A", "7A", "3A"]
CLEAN_MACHINE = {"cell1000m_rowa": "L40S workstation, GPU not shared",
                 "cell1000m_rowc": "L40S workstation, GPU not shared",
                 "cell1000mip_rowa": "L40S workstation, GPU not shared",
                 "cell1000mip_rowb": "L40S workstation, GPU not shared",
                 "cell1000mip_rowc": "L40S workstation, GPU not shared"}


LINES = (0.1, 0.3, 1.0)          # pass lines shown on the three grid slides (10%, 30%, 100% of one tilt's shot noise)


def t_max(tnm, ratio):
    """Thickness up to which error / line stays under 1: the forward session's rule (forward/scripts/grid.py t_max),
    first crossing, log-log interpolation between the simulated thicknesses. Flag '>' passes at the thickest
    lamella, '<' fails at the thinnest, '' interpolated."""
    r = np.log(np.asarray(ratio, float))
    lt = np.log(np.asarray(tnm, float))
    if r[0] >= 0:
        return float(tnm[0]), "<"
    for i in range(len(r) - 1):
        if r[i] < 0 <= r[i + 1]:
            return float(np.exp(lt[i] + (lt[i + 1] - lt[i]) * (-r[i]) / (r[i + 1] - r[i]))), ""
    return float(tnm[-1]), ">"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", default=str(HERE / "error_table.json"))
    ap.add_argument("--t", type=float, default=200.0, help="stated thickness, nm")
    ap.add_argument("--out", default=str(HERE / "grid_numbers.json"))
    a = ap.parse_args()

    E = json.loads(Path(a.table).read_text())
    th = E["thicknesses_nm"]
    k = th.index(a.t)
    shot = E["shot"]
    G = dict(made=datetime.now().isoformat(timespec="minutes"), table_made=E["made"], rowc=E["rowc"],
             rows=E["rows"], dose=E["dose"], t_nm=a.t, thicknesses_nm=th, pass_line=PASS, bands=E["bands"],
             shot=shot, cells={}, columns={}, row_cost={})
    G["solvent_over_shot"] = {b: E["solvent"][k][b] / shot[k] for b in BANDS}
    for key, c in E["cells"].items():
        cell = {}
        for part in ("total", "sys", "random"):
            cell[part] = {b: [c[part][i][b] / shot[i] for i in range(len(th))] for b in BANDS}
            cell[part + "_t"] = {b: cell[part][b][k] for b in BANDS}
        cell["pass_t"] = {b: cell["total_t"][b] < PASS for b in BANDS}
        cell["pass_all_t"] = {b: all(v < PASS for v in cell["total"][b]) for b in BANDS}
        # largest average whose systematic error stays under the 10%/N line (only where one tilt passes)
        cell["avg_ok_t"] = {b: (PASS / cell["sys_t"][b] if cell["sys_t"][b] > 0 else None) for b in BANDS}
        G["cells"][key] = cell
    G["cells"]["c5"] = dict(reference=True)

    # ---------------------------------------------------------------- thickest lamella under the 10% line
    # (forward session's grid.json, same reference and error spectra; first crossing, log interpolation)
    fg = RUNS / E["rowc"] / "grid.json"
    if fg.exists():
        FG = json.loads(fg.read_text())
        G["tmax10"] = {key: {b: dict(t=c[b]["t_max_10pct_nm"], flag=c[b]["flag_10pct"],
                                     t_full=c[b].get("t_max_1x_nm", c[b]["t_max_nm"]),
                                     flag_full=c[b].get("flag_1x", c[b]["flag"])) for b in BANDS}
                       for key, c in FG["cells"].items() if all(b in c for b in BANDS)}
        G["tmax10_source"] = f"forward runs/{E['rowc']}/grid.json (pass_fraction {FG.get('pass_fraction')})"
        # error power over the shot noise power of one tilt, per thickness (grid.json "error" is raw error power)
        G["ratio"] = {key: {b: [e / s for e, s in zip(c[b]["error"], FG["shot_psd"])] for b in BANDS}
                      for key, c in FG["cells"].items() if all(b in c for b in BANDS)}
        # the same rule at each pass line; it must reproduce grid.json's own 10% and 100% values
        tnm = FG["thicknesses_nm"]
        G["tmax_at"] = {}
        for frac in LINES:
            G["tmax_at"][f"{frac * 100:.0f}"] = {
                key: {b: dict(zip(("t", "flag"), t_max(tnm, [max(x, 1e-30) / frac for x in G["ratio"][key][b]])))
                      for b in BANDS} for key in G["ratio"]}
        for key, c in G["tmax10"].items():
            for b in BANDS:
                for pct, tk, fk in (("10", "t", "flag"), ("100", "t_full", "flag_full")):
                    v = G["tmax_at"][pct][key][b]
                    assert v["flag"] == c[b][fk] and abs(v["t"] - c[b][tk]) < 1e-6 * c[b][tk], (pct, key, b, v, c[b])

    # ---------------------------------------------------------------- physics cost per image: one L40S (forward HPC table)
    H = json.loads((REPO / "forward" / "hpc_times.json").read_text())
    rk = sorted(H["rungs"], key=lambda k: int(k.split()[0]))
    G["columns"] = {k.split()[0]: dict(s=H["rungs"][k]["l40s_s"], est=H["rungs"][k]["label"] == "estimate") for k in rk}
    G["cost_note"] = dict(source="forward/hpc_times.json", machine=H["machine"], image=H["image"])
    G["hpc"] = dict(stages=H["stages_200nm_rung5"], per_slice=H["per_slice"],
                    water_pass_s=H["water"]["l40s_s_800nm_pass"], water_200nm_s=H["water"]["l40s_s_200nm"],
                    pass_made_s=H["full_pass"]["water_made_s"], pass_cached_s=H["full_pass"]["cached_water_s"])

    # ---------------------------------------------------------------- sample cost per row (clean runs only)
    for rk, tag in E["rows"].items():
        f = sorted((RUNS / tag).glob("seed*/summary.json"))
        if not f:
            continue
        s = json.loads(f[0].read_text())
        tm = s["timings_s"]
        G["row_cost"][rk] = dict(
            tag=tag, machine=CLEAN_MACHINE.get(tag, "not timed alone"),
            clean=tag in CLEAN_MACHINE, wall_s=s["wall_s"],
            water_s=s["wall_s"] - sum(tm.values()),            # scene streaming: making the atomic water on the CPU
            potential_s=tm.get("potential", 0) + tm.get("scene_bin", 0), continuum_s=tm.get("continuum", 0),
            optics_s=tm.get("transmission", 0) + tm.get("multislice", 0) + tm.get("rungs123_accumulate", 0),
            scatterers=float(s["atoms"]))

    # ---------------------------------------------------------------- motion (closed form, motion piece)
    df = REPO / "talk" / "motion" / "differ.json"
    if df.exists():
        D = json.loads(df.read_text())
        G["motion"] = dict(source="talk/motion/differ.json (closed form, not run on the benchmark)",
                           thickness_nm=D["thickness_A"] / 10, bands=list(D["bands"]))
        cm = REPO / "talk" / "motion" / "cost_model.json"
        if cm.exists():
            K = json.loads(cm.read_text())
            if "ratio_frames_to_static" in K:
                G["motion"]["frames_cost"] = K["ratio_frames_to_static"]
                G["motion"]["frames_cost_source"] = f"talk/motion/cost_model.json ({K.get('machine', '')})"
            elif "minutes" in K:
                G["motion"]["frames_cost"] = K["minutes"]["One tilt in 10 frames"] / K["minutes"]["One static image"]
        # v07: in a tilt series the atoms are made once and read from the cache per tilt; potential and multislice
        # run per frame (talk/motion/cost_model.json, one L40S and CPU threads of the same workstation)
        K = json.loads(cm.read_text())
        mv = dict(atoms_s=K["atoms_s"]["read_once_per_tilt_timed"], frame_s=K["per_frame_s"]["total"],
                  frames=K["frames"], made_s=K["atoms_s"]["made_once_per_series_estimate"],
                  source="talk/motion/cost_model.json: atoms read once per tilt, potential and multislice per frame")
        mv["static_s"] = mv["atoms_s"] + mv["frame_s"]
        mv["frames_s"] = mv["atoms_s"] + mv["frames"] * mv["frame_s"]
        assert abs(mv["frames_s"] / mv["static_s"] - K["ratio_frames_to_static"]) < 1e-6
        G["motion"]["frames_cost"] = mv["frames_s"] / mv["static_s"]
        G["motion"]["frames_cost_source"] = mv["source"]
        G["motion"]["timing"] = mv
        mg = REPO / "talk" / "motion" / "magnitudes.json"
        if mg.exists():
            G["motion"]["magnitudes"] = json.loads(mg.read_text())

    # ---------------------------------------------------------------- coarse pixels (sample potential piece)
    cps = DROP / "sample_potential" / "coarse_pixel_summary.json"
    if cps.exists():
        G["coarse_pixel"] = json.loads(cps.read_text())
    # clean coarse-pixel timing: each pixel size alone on one L40S (sample-potential job coarse_pixel_mip_timing)
    ctd = Path.home() / "data/icecore/talk/sample_potential/mallard_runs/coarse_pixel_mip_timing"
    tf = sorted(ctd.glob("timing_*.json"))
    if tf:
        recs = [json.loads(f.read_text()) for f in tf]
        G["coarse_timing"] = dict(
            source="talk/sample_potential/coarse_timing.py, mallard job coarse_pixel_mip_timing (L40S alone)",
            gpu_s={str(n): sum(r["total_s"] for r in recs if r["n"] == n) / sum(1 for r in recs if r["n"] == n)
                   for n in sorted({r["n"] for r in recs})},
            dx={str(r["n"]): r["dx"] for r in recs})

    Path(a.out).write_text(json.dumps(G, indent=1))
    print(f"{a.t:.0f} nm, error / shot noise of one tilt (total | systematic), pass < {PASS:.0%}")
    for key in sorted(G["cells"]):
        cl = G["cells"][key]
        if cl.get("reference"):
            continue
        print(key, "  ".join(f"{b}: {cl['total_t'][b]:.2g}{'*' if cl['pass_t'][b] else ' '}|{cl['sys_t'][b]:.2g}"
                             for b in BANDS))
    print("cost per image (s):", {r: round(v["s"], 1) for r, v in G["columns"].items()})
    for rk, v in G["row_cost"].items():
        print("row", rk, v["machine"], {x: round(v[x]) for x in ("wall_s", "water_s", "potential_s", "continuum_s", "optics_s")})


if __name__ == "__main__":
    main()
