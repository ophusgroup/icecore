"""Slide figures: the non-learned water surrogate against atomic water, on the deck's common error axis,
and its compute time.

    /Users/cophus/repos/tempest/.venv/bin/python fig_surrogate.py [--L 512 --n 2048 --t 8000]

Inputs: <ICECORE_DATA>/talk/water/surrogate/*.npz from surrogate_test.py (pure water, two seeds of each
model) and time_water.json from time_water.py (if present). Band means use the bands of CONVENTIONS.md.

fig_surrogate.png, at one thickness, per band: how far each water model's solvent noise (the image power
spectrum of the water, benchmark optics) is from atomic water, over the shot noise power of one tilt
(3 e/A^2, the benchmark lamella's zero-loss intensity at that thickness, cell1000m_rowc/analysis.npz):
    uniform water              all of it (no solvent noise)
    surrogate, independent     |P_sur - P_atomic|, seed by seed (11 vs 3, 12 vs 4), mean of the two
    surrogate, correlated      the same with the measured neighbour-slice correlation
    atomic water, seed to seed |P_atomic(seed 3) - P_atomic(seed 4)|: how much two valid waters differ
fig_surrogate_cost.png: per-slice times on one GPU (time_water.json).
surrogate_summary[_L<L>].json: the numbers behind both, plus transmission and exit-wave spreads.
"""
from __future__ import annotations

import argparse
import json

import numpy as np
import matplotlib.pyplot as plt

import common as C
from icefwd import metrics as M

D = C.CACHE / "surrogate"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--L", default=None, help="box size in the file names (512 if present, else 128)")
    ap.add_argument("--n", default=None)
    ap.add_argument("--t", type=int, default=2000, help="thickness in A (the slide shows 200 nm)")
    ap.add_argument("--rowc", default="cell1000m_rowc")
    a = ap.parse_args()
    C.apply()
    L = a.L or ("512" if (D / "explicit_water_L512_s3_n2048.npz").exists() else "128")
    n = a.n or ("2048" if L == "512" else "512")
    ld = lambda f: np.load(D / f)
    ex = [ld(f"explicit_water_L{L}_s3_n{n}.npz"), ld(f"explicit_water_L{L}_s4_n{n}.npz")]
    ind = [ld(f"surrogate_seed11_n{n}.npz"), ld(f"surrogate_seed12_n{n}.npz")]
    rho = [ld(f"surrogate_rho_seed11_n{n}.npz"), ld(f"surrogate_rho_seed12_n{n}.npz")]
    co = ld(f"continuum_n{n}.npz")
    th = [int(x) for x in ex[0]["thick"]]
    t = a.t or max(th)
    an = np.load(C.FORWARD_RUNS / a.rowc / "analysis.npz")
    shot = {x: float(an[f"shot_{x}"]) for x in th}

    def band(d, x, b):
        lo, hi = C.BANDS[b]
        return M.band_mean(d[f"psd_img_{x}"], d[f"q_{x}"], lo, hi)

    def errors(x):
        out = {}
        for b in C.BANDS:
            e = [band(d, x, b) for d in ex]
            out[b] = dict(
                uniform=float(np.mean(e)) / shot[x],
                independent=float(np.mean([abs(band(s, x, b) - ei) for s, ei in zip(ind, e)])) / shot[x],
                correlated=float(np.mean([abs(band(s, x, b) - ei) for s, ei in zip(rho, e)])) / shot[x],
                seed_to_seed=abs(e[0] - e[1]) / shot[x],
            )
        return out

    # ---- error bars at one thickness: groups = water model, colours = band (as on the water slide)
    E = errors(t)
    kinds = [("uniform", "continuum\nwater"), ("correlated", "surrogate"), ("seed_to_seed", "atomic water,\nanother draw")]
    fig, ax = plt.subplots(figsize=(5.3, 4.6))
    w = 0.26
    for j, bnd in enumerate(C.BANDS):
        xs = np.arange(len(kinds)) + (j - 1) * w
        vals = [max(E[bnd][k], 1.2e-5) for k, _ in kinds]
        ax.bar(xs, vals, w * 0.9, color=C.BAND_COLOR[bnd], label=C.BAND_LABEL[bnd], zorder=3)
        for xv, v in zip(xs, vals):          # the number on every bar: inside tall bars, above short ones
            txt = f"{100 * v:.0f}%" if v >= 0.1 else f"{100 * v:.1f}%" if v >= 0.01 else f"{100 * v:.2f}%"
            inside = v >= 0.05
            ax.text(xv, 0.075 if inside else v * 1.3, txt, rotation=90, ha="center",   # inside: just under the 10% line
                    va="top" if inside else "bottom", fontsize=12, zorder=5,
                    color="white" if inside and bnd == "3A" else C.INK)
    ax.axhline(C.PASS, color=C.INK, lw=1.6, ls="--", zorder=4)
    ax.text(1.02, C.PASS, "pass for\none tilt", transform=ax.get_yaxis_transform(), va="center", fontsize=14,
            color=C.INK, clip_on=False)
    ax.set_yscale("log")
    ax.set_ylim(1e-4, 1.0)
    ax.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1])
    ax.set_yticklabels(["0.01%", "0.1%", "1%", "10%", "100%"])
    ax.minorticks_off()
    ax.set_xticks(range(len(kinds)))
    ax.set_xticklabels([lab for _, lab in kinds], fontsize=15)
    ax.grid(axis="x", visible=False)
    ax.set_ylabel("Error power / shot noise power of one tilt", fontsize=14)
    ax.set_title(f"Error against atomic water\n{t / 10:g} nm of pure water, no proteins", fontsize=16, pad=8)
    ax.legend(loc="lower left", fontsize=14, handlelength=1.0, labelspacing=0.25, borderaxespad=0.0,
              bbox_to_anchor=(1.01, 0.0))
    C.save(fig, "fig_surrogate.png")

    # ---- compute time per slice
    tf = C.CACHE / "time_water.json"
    if tf.exists():
        T = json.loads(tf.read_text())
        ps = T["per_slice_s"]
        rows = [("making atomic water", T["make_s_per_slice"], C.GREY),
                ("its potential", ps["explicit"], C.GREY),
                ("surrogate slice", ps["surrogate"], C.BLUE),
                ("multislice step", ps["step"], C.INK2)]
        fig, ax = plt.subplots(figsize=(5.3, 4.6))
        y = np.arange(len(rows))[::-1]
        ax.barh(y, [r[1] * 1e3 for r in rows], 0.62, color=[r[2] for r in rows], zorder=3)
        for yi, (lab, v, _) in zip(y, rows):
            ax.text(v * 1e3 * 1.15, yi, f"{v * 1e3:.0f} ms" if v >= 0.0095 else f"{v * 1e3:.1f} ms",
                    va="center", fontsize=15, color=C.INK)
        ax.set_yticks(y)
        ax.set_yticklabels([r[0] for r in rows], fontsize=15)
        ax.set_xscale("log")
        ax.set_xlim(0.3, 3e4)
        ax.minorticks_off()
        ax.grid(axis="y", visible=False)
        ax.set_xlabel("Time per 2.5 Å slice (ms)")
        ax.set_title(f"1000 × 1000 Å slice, {T['grid']['n']}² pixels", fontsize=17, pad=8)
        C.save(fig, "fig_surrogate_cost.png")

    # ---- summary
    Tm = lambda ds, x: float(np.mean([float(d[f"T_ap_{x}"]) for d in ds]))
    summary = dict(L=L, n=n, rowc=a.rowc, thickness_for_figure=t, errors={x: errors(x) for x in th},
                   T_ap={x: dict(atomic=Tm(ex, x), correlated=Tm(rho, x), independent=Tm(ind, x),
                                 uniform=float(co[f"T_ap_{x}"])) for x in th},
                   phase_std={x: dict(atomic=float(np.mean([float(d[f"phase_std_{x}"]) for d in ex])),
                                      correlated=float(np.mean([float(d[f"phase_std_{x}"]) for d in rho])))
                              for x in th})
    f = C.CACHE / ("surrogate_summary.json" if L == "128" else f"surrogate_summary_L{L}.json")
    f.write_text(json.dumps(summary, indent=1, default=float))
    for x in th:
        print(x, {b: {k: f"{v:.2e}" for k, v in e.items()} for b, e in summary["errors"][x].items()},
              "T_ap rel", f"{summary['T_ap'][x]['correlated'] / summary['T_ap'][x]['atomic'] - 1:+.4f}")


if __name__ == "__main__":
    main()
