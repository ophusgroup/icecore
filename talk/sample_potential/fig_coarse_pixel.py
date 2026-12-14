"""Coarse pixels with the absorptive term and the add-back: image error over the shot noise of one tilt, and the
transmitted intensity, against lamella thickness.

Reads forward/scripts/coarse_pixel.py output (runs/coarse_pixel/metrics.json): cell1000, atomic water (one seed),
multislice at 300 kV with 2.5 A slices, 3 um underfocus at the lamella mid-plane, 10 mrad aperture, imaged at 0.49,
0.98 and 1.95 A pixels and compared with multislice at 0.2441 A pixels (runs/cell1000s_rowc). Errors are on the
mean-normalized contrast I / <I> - 1, as in coarse_pixel.py, in the 20, 7 and 3 A bands (a band beyond a grid's
band limit is skipped). The left panel gives the largest error over the thicknesses 25 to 800 nm.
The shot noise of one tilt is 1 / (D <I_zl>) for D = 3 e/A^2 and the mean zero-loss intensity <I_zl> of the
reference (rung 5, mean_I5 in analysis.npz), as on the Tradeoffs grid (talk/deck/CONVENTIONS.md).
Writes fig_coarse_pixel.png and coarse_pixel_summary.json in the slide folder. CPU only.
    python fig_coarse_pixel.py --run coarse_pixel_mip --runs ~/data/icecore/talk/sample_potential/mallard_runs
"""
from __future__ import annotations

import json

import numpy as np

import common as C

GRIDS = (("2048", C.INK), ("1024", C.BLUE), ("512", C.PURPLE))
BAND_KEY = {"20 Å": "20A", "7 Å": "7A", "3 Å": "3A"}      # metrics.json keys


# each coarse-pixel run is scored against the reference made with the same water potential; the MIP-fixed
# rerun (water scaled 0.921 at low q) has its own row (c) reference
REF_OF = {"coarse_pixel": "cell1000s_rowc", "coarse_pixel_mip": "cell1000mip_rowc"}


def load(run, runs=None):
    runs = runs or C.FORWARD_RUNS
    m = json.loads((runs / run / "metrics.json").read_text())
    A = np.load(runs / REF_OF[run] / "analysis.npz")
    th = np.array([float(t) for t in A["thicknesses"]])
    shot = np.array([1.0 / (C.DOSE * float(A[f"mean_I5_{int(t)}"])) for t in th])
    return m, th / 10, shot


def summary(m, tnm, shot):
    out = {"dose_e_per_A2": C.DOSE, "noise": "shot noise of one tilt, zero-loss image (rung 5), 1/(D <I_zl>)",
           "pass_line": C.PASS, "thickness_nm": tnm.tolist(), "shot_psd_A2": shot.tolist(), "grids": {}}
    for n, v in sorted(m.items(), key=lambda kv: -int(kv[0])):
        g = dict(dx=v["dx"], band_limit_A=1 / v["q_cut"], forward_s=v["timing"]["term"]["forward_s"])
        for var in ("no term", "term", "add-back"):
            r = v["variants"][var]
            g[var] = dict(transmission_error_pct=[round(100 * (x - 1), 2) for x in r["mean_ratio"]])
            for b, key in BAND_KEY.items():
                y = r["band"][key]
                ok = not any(e is None for e in y)
                g[var][f"error_over_shot_{key}"] = [round(e / s, 5) for e, s in zip(y, shot)] if ok else None
        out["grids"][n] = g
    return out


def thickness_axis(ax, tnm):
    ax.set_xscale("log")
    ax.set_xticks(tnm)
    ax.set_xticklabels([f"{t:g}" for t in tnm])
    ax.minorticks_off()
    ax.set_xlim(tnm[0] / 1.2, tnm[-1] * 2.3)
    ax.set_xlabel("Lamella thickness (nm)")


def worst(y, shot):
    return None if any(e is None for e in y) else max(e / s for e, s in zip(y, shot))


def main():
    import argparse
    from pathlib import Path
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="coarse_pixel", choices=sorted(REF_OF))
    ap.add_argument("--runs", default=None, help="folder holding <run>/metrics.json and <ref>/analysis.npz")
    a = ap.parse_args()
    run = a.run
    C.apply()
    m, tnm, shot = load(run, Path(a.runs).expanduser() if a.runs else None)
    S = summary(m, tnm, shot)
    S["run"] = run
    (C.SLIDES / "coarse_pixel_summary.json").write_text(json.dumps(S, indent=1))
    for n, g in S["grids"].items():
        for var in ("term", "add-back"):
            print(f"{g['dx']:.2f} A {var:9s}: " + "; ".join(f"{k} {g[var]['error_over_shot_' + k]}"
                                                          for k in BAND_KEY.values()))

    fig, (ax, ax2) = C.plt.subplots(1, 2, figsize=(8.6, 4.5), gridspec_kw=dict(wspace=0.45, width_ratios=[1, 1.05]))
    # left: largest error over thickness, in each band, over the shot noise of one tilt
    bands = list(BAND_KEY)
    x = np.arange(len(bands))
    ax.axhspan(C.PASS, 10, color="#f3f3f3", zorder=0, lw=0)
    ax.axhline(C.PASS, color=C.INK, lw=1.6, zorder=2)
    ax.text(-0.35, 0.75, "fails: above 10%\nof the shot noise", fontsize=13, color=C.INK, va="top", linespacing=1.1)
    for n, col in GRIDS:
        v = m[n]["variants"]
        ab = [worst(v["add-back"]["band"][BAND_KEY[b]], shot) for b in bands]
        k = [i for i, e in enumerate(ab) if e is not None]
        ax.plot(x[k], [ab[i] for i in k], "-o", color=col, ms=9, lw=2.6, zorder=4)
        if m[n]["q_cut"] < 0.5:                           # band limit inside the aperture: the add-back matters
            tm = [worst(v["term"]["band"][BAND_KEY[b]], shot) for b in bands]
            ax.plot(x[k], [tm[i] for i in k], "--o", color=col, mfc="white", mec=col, mew=2.0, ms=9, lw=1.8, zorder=3)
        if n == "512":                                    # one band: label beside the open marker, above the rest
            ax.annotate(f"{m[n]['dx']:.2f} Å", (0, tm[0]), xytext=(12, 0), textcoords="offset points", va="center",
                        fontsize=14, color=col)
        else:
            ax.annotate(f"{m[n]['dx']:.2f} Å", (x[k[-1]], ab[k[-1]]), xytext=(12, -2), textcoords="offset points",
                        va="center", fontsize=14, color=col)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{b}\n{C.BAND_NAME[b].replace(' and ', ',\n')}" for b in bands], linespacing=1.15)
    ax.tick_params(axis="x", colors=C.INK, labelsize=14, length=0)
    ax.set_xlim(-0.45, len(bands) - 1 + 0.75)
    ax.set_yscale("log")
    ax.set_ylim(1e-3, 1)
    ax.set_yticks([1e-3, 1e-2, 1e-1, 1])
    ax.set_yticklabels(["0.001", "0.01", "0.1", "1"])
    ax.grid(axis="x", visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.set_ylabel("Error / shot noise of one tilt")
    ax.set_title("Largest error, 25 to 800 nm", fontsize=17)
    ax.plot([], [], "--o", color=C.INK2, mfc="white", mec=C.INK2, mew=2.0, ms=8, lw=1.8, label="absorption only")
    ax.plot([], [], "-o", color=C.INK2, ms=8, lw=2.6, label="absorption, add-back")
    ax.legend(loc="lower left", fontsize=13, handlelength=2.2, borderaxespad=0.2, bbox_to_anchor=(0.0, 0.0))
    # right: transmitted intensity
    ax2.axhline(0, color=C.INK, lw=1.4, zorder=2)
    for n, col in GRIDS:
        v = m[n]["variants"]
        for var, ls in (("no term", ":"), ("term", "--"), ("add-back", "-o")):
            if var == "term" and m[n]["q_cut"] >= 0.5:
                continue
            y = 100 * (np.array(v[var]["mean_ratio"]) - 1)
            ax2.plot(tnm, y, ls, color=col, ms=6, lw=2.8 if var == "add-back" else 2.0, zorder=3,
                     label=f"{m[n]['dx']:.2f} Å pixels" if var == "add-back" else None)
    thickness_axis(ax2, tnm)
    ax2.set_xlim(tnm[0] / 1.2, tnm[-1] * 1.25)
    ax2.set_ylim(-50, 110)
    ax2.set_ylabel("Transmitted intensity error (%)")
    h, l = ax2.get_legend_handles_labels()
    leg = ax2.legend(h[::-1], l[::-1], loc="upper left", fontsize=13, handlelength=1.6, borderaxespad=0.2,
                     bbox_to_anchor=(0.0, 0.99))
    ax2.add_artist(leg)
    st = [ax2.plot([], [], ls, color=C.INK2, lw=lw, ms=6)[0] for ls, lw in ((":", 2.0), ("--", 2.0), ("-o", 2.8))]
    ax2.legend(st, ["no absorption", "absorption only", "absorption, add-back"], loc="lower left", fontsize=13,
               handlelength=1.6, borderaxespad=0.2)
    ax2.set_title("Transmitted intensity", fontsize=17)
    C.save(fig, "fig_coarse_pixel.png")


if __name__ == "__main__":
    main()
