"""The benchmark grid: sample representation (rows) x imaging physics (columns).

    python scripts/grid.py --ref cell1000_F1000_px0.244_dz2.5 \
        --rows c=cell1000_F1000_px0.244_dz2.5 b=cell1000_cont_F1000_px0.244_dz2.5

Rows are run tags (analyze_ladder.py must have written runs/<tag>/images/ and analysis.npz).
The reference is rung 5 (absorptive multislice) of the reference tag: our best
model, atomic proteins in atomic water. Every (row, column, thickness) gets the error power of
its contrast image against that reference in each resolution band. t_max is the largest
thickness at which the error power stays below the pass line, metrics.PASS_FRACTION (10%) of the
shot-noise power of one tilt (log-log interpolation between the simulated thicknesses);
t_max_1x_nm is the same at the full shot-noise power of one tilt. The cost of a cell is the wall time
of that column at t_max, interpolated from the row's cost table when there is one.

Writes runs/<ref>/grid.json, figs/grid/grid_table.md, figs/grid/grid_tmax.png and
figs/grid/grid_error_<band>.png.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from icefwd import metrics as M
from icefwd import style
from icefwd.paths import RUNS

FIG = Path(__file__).resolve().parents[1] / "figs" / "grid"
COLUMNS = [1, 2, 3, 4, 5]
COL_NAME = {1: "Weak phase\nprojection", 2: "Strong phase\nprojection", 3: "Single scatt.,\nCTF per slab",
            4: "Multislice", 5: "Absorptive\nmultislice"}
ROW_NAME = {"a": "Coarse-grained proteins,\ncontinuum water", "b": "Atomic proteins,\ncontinuum water", "c": "Atomic proteins,\natomic water"}


def t_max(tnm, err, noise):
    """Largest thickness with err < noise, assuming the ratio grows with thickness.

    Returns (value_nm, flag) with flag '' (interpolated), '>' (passes at the thickest lamella)
    or '<' (fails at the thinnest)."""
    r = np.log(np.asarray(err, float) / np.asarray(noise, float))
    lt = np.log(np.asarray(tnm, float))
    if r[0] >= 0:
        return float(tnm[0]), "<"
    for i in range(len(r) - 1):
        if r[i] < 0 <= r[i + 1]:
            return float(np.exp(lt[i] + (lt[i + 1] - lt[i]) * (-r[i]) / (r[i + 1] - r[i]))), ""
    return float(tnm[-1]), ">"


def fmt_t(v, flag):
    return f"{flag}{v:.0f} nm" if flag else f"{v:.0f} nm"


def interp_cost(cost, r, t_nm):
    if cost is None:
        return None
    tt = np.array([row["thickness_nm"] for row in cost["rows"]])
    cc = np.array([row[f"rung{r}_s"] for row in cost["rows"]])
    return float(np.exp(np.interp(np.log(t_nm), np.log(tt), np.log(cc))))


def machine(tag: str) -> str:
    """Where a run was made, from the tag convention of the 13 and 14 December runs (cell1000mip_*:
    the 14 December reruns with the bonding correction; nvidia-smi showed no other process on
    their GPU, 128 cores at load 10 to 34)."""
    if tag.startswith(("cell1000m_", "cell1000mip_")):
        return "L40S workstation, GPU not shared"
    if tag.startswith("cell1000s_"):
        return "this Mac, GPU shared with other runs"
    return "not recorded"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ref", required=True)
    ap.add_argument("--rows", nargs="+", required=True, help="row=tag pairs, e.g. c=cell1000_...")
    ap.add_argument("--dose", type=float, default=3.0, help="dose per tilt (e/A^2)")
    ap.add_argument("--out", default=None, help="figure folder (default figs/grid; use another for tests)")
    args = ap.parse_args()
    rows = dict(a.split("=", 1) for a in args.rows)
    ref_root = RUNS / args.ref
    A = dict(np.load(ref_root / "analysis.npz"))
    th = [float(t) for t in A["thicknesses"]]
    tnm = np.array(th) / 10
    s0 = json.loads((sorted(ref_root.glob("seed*"))[0] / "summary.json").read_text())
    n, dx = s0["n"], s0["dx"]
    style.set_grid(n, dx, s0.get("slice_A"))
    idx, qc, _ = M.ring_bins(n, dx, nbins=300, q_max=max(hi for _, hi in M.ALL_BANDS.values()) * 1.05)  # past the 3 A band
    nb = len(qc)
    shot = {t: 1.0 / (args.dose * float(A[f"mean_I5_{int(t)}"])) for t in th}   # white, A^2
    refs = {t: np.load(ref_root / "images" / f"r5_t{int(t)}.npy") for t in th}

    out = dict(ref=args.ref, dose=args.dose, bands={k: list(v) for k, v in M.BANDS.items()},
               pass_fraction=M.PASS_FRACTION,
               thicknesses_nm=tnm.tolist(), shot_psd=[shot[t] for t in th], cells={})
    for row, tag in rows.items():
        root = RUNS / tag
        cost_f = root / "cost_table.json"
        cost = json.loads(cost_f.read_text()) if cost_f.exists() else None
        for r in COLUMNS:
            files = [root / "images" / f"r{r}_t{int(t)}.npy" for t in th]
            if not all(f.exists() for f in files):
                continue
            psd = []
            for t, f in zip(th, files):
                psd.append(M.radial_psd(np.load(f) - refs[t], dx, idx, nb))
            cell = dict(row=row, column=r, tag=tag)
            for band, (lo, hi) in M.BANDS.items():
                err = [M.band_mean(p, qc, lo, hi) for p in psd]
                tm1, flag1 = t_max(tnm, np.maximum(err, 1e-30), [shot[t] for t in th])
                tm, flag = t_max(tnm, np.maximum(err, 1e-30), [M.PASS_FRACTION * shot[t] for t in th])
                cell[band] = dict(error=err, t_max_nm=tm, flag=flag,                # at the pass line
                                  t_max_1x_nm=tm1, flag_1x=flag1,                   # at one tilt's shot noise
                                  t_max_10pct_nm=tm, flag_10pct=flag,               # old name of t_max_nm
                                  cost_at_t_max_s=interp_cost(cost, r, tm))
            cell["cost_s"] = None if cost is None else [row_[f"rung{r}_s"] for row_ in cost["rows"]]
            out["cells"][f"{row}{r}"] = cell
    (ref_root / "grid.json").write_text(json.dumps(out, indent=1))

    # ---------------------------------------------------------------- markdown table
    global FIG
    if args.out:
        FIG = Path(args.out)
    FIG.mkdir(parents=True, exist_ok=True)
    lines = [f"Reference: rung 5 of `{args.ref}` (absorptive multislice, atomic water). "
             f"Pass line: error power below {M.PASS_FRACTION:g} of the shot-noise power of one tilt "
             f"({args.dose:g} e/Å², zero-loss image).", ""]
    for band in M.BANDS:
        lines += [f"**t_max, {M.BAND_LABEL[band]}** (wall time at t_max)", "",
                  "| Row | " + " | ".join(COL_NAME[c].replace("\n", " ") for c in COLUMNS) + " |",
                  "|---" * (len(COLUMNS) + 1) + "|"]
        for row in sorted(rows):
            cells = []
            for c in COLUMNS:
                cell = out["cells"].get(f"{row}{c}")
                if cell is None:
                    cells.append("")
                elif row == "c" and c == 5 and rows[row] == args.ref:
                    cells.append("reference")
                else:
                    b = cell[band]
                    cs = b["cost_at_t_max_s"]
                    cells.append(fmt_t(b["t_max_nm"], b["flag"]) + ("" if cs is None else f" ({cs:.3g} s)"))
            lines.append(f"| {ROW_NAME.get(row, row).replace(chr(10), ' ')} | " + " | ".join(cells) + " |")
        lines.append("")
    # per-row cost of building the sample potential, from each row's own 800 nm nested run
    lines += [f"**Cost of the sample potential per row** (one nested 25-800 nm pass, {n}², all rungs; "
              "seconds for the whole pass). Times from different machines do not compare; the clean "
              "per-rung times are in `runs/cost_mac/cost_table.json`.", "",
              "| Row | Machine | Scatterers | Scene streaming (s) | Atoms or beads to potential (s) | Continuum water (s) "
              "| Multislice, 12 waves (s) | Wall (s) |", "|---|---|---|---|---|---|---|---|"]
    costs = {}
    for row, tag in sorted(rows.items()):
        f = sorted((RUNS / tag).glob("seed*"))
        if not f:
            continue
        sm = json.loads((f[0] / "summary.json").read_text())
        tm = sm["timings_s"]
        timed = sum(tm.values())
        c = dict(scatterers=float(sm["atoms"]), streaming_s=float(sm["wall_s"]) - timed,
                 potential_s=tm.get("potential", 0.0) + tm.get("scene_bin", 0.0),
                 continuum_s=tm.get("continuum", 0.0),
                 multislice_s=tm.get("multislice", 0.0) + tm.get("transmission", 0.0), wall_s=float(sm["wall_s"]))
        c["machine"] = machine(tag)
        costs[row] = c
        lines.append(f"| {ROW_NAME.get(row, row).replace(chr(10), ' ')} | {c['machine']} | {c['scatterers']:.3g} | {c['streaming_s']:.0f} "
                     f"| {c['potential_s']:.0f} | {c['continuum_s']:.0f} | {c['multislice_s']:.0f} | {c['wall_s']:.0f} |")
    lines.append("")
    out["potential_cost"] = costs
    (ref_root / "grid.json").write_text(json.dumps(out, indent=1))
    (FIG / "grid_table.md").write_text("\n".join(lines))

    # ---------------------------------------------------------------- t_max grid figure
    style.apply()
    order = [r for r in ("a", "b", "c") if r in rows]
    fig, axs = plt.subplots(len(M.BANDS), 1, figsize=(13, (2.6 + 1.3 * len(order)) * len(M.BANDS)))
    for ax, band in zip(np.atleast_1d(axs), M.BANDS):
        vals = np.full((len(order), len(COLUMNS)), np.nan)
        for i, row in enumerate(order):
            for j, c in enumerate(COLUMNS):
                cell = out["cells"].get(f"{row}{c}")
                if cell is not None:
                    vals[i, j] = np.log10(cell[band]["t_max_nm"])
        ax.imshow(vals, cmap="Blues", vmin=np.log10(15), vmax=np.log10(1300), aspect="auto")
        for i, row in enumerate(order):
            for j, c in enumerate(COLUMNS):
                cell = out["cells"].get(f"{row}{c}")
                if cell is None:
                    txt = ""
                elif row == "c" and c == 5 and rows[row] == args.ref:
                    txt = "reference"
                else:
                    b = cell[band]
                    txt = fmt_t(b["t_max_nm"], b["flag"])
                    if b["cost_at_t_max_s"] is not None:
                        txt += f"\n{b['cost_at_t_max_s']:.2g} s"
                dark = np.isfinite(vals[i, j]) and vals[i, j] > np.log10(250)
                ax.text(j, i, txt, ha="center", va="center", fontsize=15,
                        color="white" if dark else style.INK)
        ax.set_xticks(range(len(COLUMNS)))
        ax.set_xticklabels([COL_NAME[c] for c in COLUMNS], fontsize=14)
        ax.xaxis.tick_top()
        ax.set_yticks(range(len(order)))
        ax.set_yticklabels([ROW_NAME[r] for r in order], fontsize=14)
        ax.grid(False)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_xlabel(f"Largest thickness with error below {M.PASS_FRACTION:.0%} of the shot noise of one tilt, "
                      f"{M.BAND_LABEL[band]}", fontsize=16)
    fig.subplots_adjust(hspace=0.45, bottom=0.08)
    fig.text(0.01, 0.0, M.GRID_REF_NOTE + f"; {args.dose:g} e/Å² per tilt", fontsize=12, color=style.INK2)
    style.save(fig, FIG / "grid_tmax.png")

    # ---------------------------------------------------------------- error vs thickness per row
    for band in M.BANDS:
        fig, axs = plt.subplots(1, len(order), figsize=(6.5 * len(order), 6), sharey=True, squeeze=False)
        for ax, row in zip(axs[0], order):
            for c in COLUMNS:
                cell = out["cells"].get(f"{row}{c}")
                if cell is None or (row == "c" and c == 5 and rows[row] == args.ref):
                    continue
                ax.plot(tnm, np.maximum(cell[band]["error"], 1e-12), "-o", color=style.RUNG_COLOR[c],
                        label=COL_NAME[c].replace("\n", " "))
            ax.plot(tnm, [shot[t] for t in th], "--", color=style.INK, label=f"Shot noise, {args.dose:g} e/Å²")
            ax.plot(tnm, [M.PASS_FRACTION * shot[t] for t in th], "--", color=M.PASS_COLOR, lw=1.8, label=M.PASS_LABEL)
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_xticks(tnm)
            ax.set_xticklabels([f"{t:g}" for t in tnm])
            ax.minorticks_off()
            ax.set_xlabel("Lamella thickness (nm)")
            ax.set_title(ROW_NAME[row].replace("\n", " "), fontsize=17)
        axs[0, 0].set_ylabel(f"Error power, {M.BAND_LABEL[band]} (Å²)")
        leg = {}                                   # every column, also those the reference panel skips
        for ax in axs[0]:
            for h, lab in zip(*ax.get_legend_handles_labels()):
                leg.setdefault(lab, h)
        axs[0, -1].legend(list(leg.values()), list(leg), loc="center left", bbox_to_anchor=(1.02, 0.5),
                          fontsize=14, frameon=False)
        fig.subplots_adjust(bottom=0.2)
        fig.text(0.01, 0.0, M.GRID_REF_NOTE, fontsize=12, color=style.INK2)
        style.save(fig, FIG / f"grid_error_{band}.png")
    # ---------------------------------------------------------------- t_max vs dose (acceptance is a parameter)
    doses = np.logspace(0, 5, 101)
    marks = {args.dose: f"{args.dose:g} e/Å², one tilt", 40 * args.dose: f"{40 * args.dose:g} e/Å², 40 tilts"}
    for row in order:
        fig, axs = plt.subplots(1, len(M.BANDS), figsize=(7.5 * len(M.BANDS), 6), sharey=True, squeeze=False)
        for ax, band in zip(axs[0], M.BANDS):
            for c in COLUMNS:
                cell = out["cells"].get(f"{row}{c}")
                if cell is None or (row == "c" and c == 5 and rows[row] == args.ref):
                    continue
                err = np.maximum(cell[band]["error"], 1e-30)
                tm = []
                for D in doses:
                    v, flag = t_max(tnm, err, [M.PASS_FRACTION / (D * float(A[f"mean_I5_{int(t)}"])) for t in th])
                    tm.append(np.nan if flag == "<" else v)
                ax.plot(doses, tm, color=style.RUNG_COLOR[c], lw=3, label=COL_NAME[c].replace("\n", " "))
            for D, lab in marks.items():
                ax.axvline(D, color=style.AXIS, lw=1.5, zorder=0)
                ax.text(D * 1.1, tnm[0] * 1.05, lab, rotation=90, fontsize=12, color=style.INK2, va="bottom")
            ax.set_xscale("log")
            ax.set_yscale("log")
            ax.set_yticks(tnm)
            ax.set_yticklabels([f"{t:g}" for t in tnm])
            ax.minorticks_off()
            ax.set_ylim(tnm[0] * 0.9, tnm[-1] * 1.1)
            ax.set_xlabel(f"Dose per tilt (e/Å²); pass line {M.PASS_FRACTION:g} of its shot noise")
            ax.set_title(M.BAND_LABEL[band], fontsize=17)
        axs[0, 0].set_ylabel("Largest acceptable thickness (nm)")
        axs[0, -1].legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=14, frameon=False)
        fig.subplots_adjust(bottom=0.2)
        fig.text(0.01, 0.0, M.GRID_REF_NOTE + "; curves stop at 800 nm, the thickest lamella simulated",
                 fontsize=12, color=style.INK2)
        style.save(fig, FIG / f"tmax_vs_dose_row{row}.png")
    print((FIG / "grid_table.md").read_text())


if __name__ == "__main__":
    main()
