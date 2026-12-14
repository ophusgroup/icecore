"""Numbers for the synthesis slides (Tradeoffs grid and take-home messages), from saved runs.

    ~/data/icecore/env/scene/bin/python grid_numbers.py [--cost cost_mac] [--t 200]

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


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", default=str(HERE / "error_table.json"))
    ap.add_argument("--cost", default="cost_mac", help="tag holding the clean cost_table.json")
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

    # ---------------------------------------------------------------- physics cost per image (clean)
    cf = RUNS / a.cost / "cost_table.json"
    C = json.loads(cf.read_text())
    row = next(r for r in C["rows"] if r["thickness_nm"] == a.t)
    G["columns"] = {str(r): dict(s=row[f"rung{r}_s"], rel=row[f"rung{r}_s"] / row["rung5_s"]) for r in range(1, 6)}
    G["cost_note"] = dict(tag=a.cost, n=C["n"], pixel=C["pixel"], footprint=C["footprint"], device=C["device"],
                          thickness_nm=a.t, gpu="Apple M3 Max GPU, not shared" if C["device"] == "mps" else C["device"])
    r800 = next((r for r in C["rows"] if r["thickness_nm"] == 800), None)
    G["multislice_800_s"] = r800["rung4_s"] if r800 else None   # pixel 0.244 A, for the coarse-pixel comparison

    # ---------------------------------------------------------------- sample cost per row (clean runs only)
    for rk, tag in E["rows"].items():
        f = sorted((RUNS / tag).glob("seed*/summary.json"))
        if not f:
            continue
        s = json.loads(f[0].read_text())
        tm = s["timings_s"]
        G["row_cost"][rk] = dict(
            tag=tag, machine=CLEAN_MACHINE.get(tag, "this Mac, GPU shared with other runs"),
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
