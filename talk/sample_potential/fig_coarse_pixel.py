"""Coarse pixels with the absorptive term and the add-back: error near 20 A and 4 A over the shot noise of one tilt.

Reads forward/scripts/coarse_pixel.py output (runs/coarse_pixel/metrics.json): cell1000, atomic water (one seed),
multislice at 300 kV with 2.5 A slices, 3 um underfocus at the mid-plane, 10 mrad aperture, imaged at 0.49, 0.98
and 1.95 A pixels and compared with multislice at 0.2441 A pixels (runs/cell1000s_rowc). The shot noise is
1 / (D <I>) for D = 3 e/A^2 per tilt and the mean intensity <I> of the reference at each thickness.
Writes fig_coarse_pixel.png and coarse_pixel_summary.json in the slide folder. CPU only.
"""
from __future__ import annotations

import json

import numpy as np

import common as C

DOSE = 3.0
COLORS = {"2048": C.INK, "1024": C.BLUE, "512": C.PURPLE}
DY = {("20A", "512"): -3, ("20A", "1024"): -17}    # label offsets (points) where labels would touch


def load():
    m = json.loads((C.FORWARD_RUNS / "coarse_pixel" / "metrics.json").read_text())
    A = np.load(C.FORWARD_RUNS / "cell1000s_rowc" / "analysis.npz")
    th = np.array([float(t) for t in A["thicknesses"]])
    shot = np.array([1.0 / (DOSE * float(A[f"mean_I4_{int(t)}"])) for t in th])
    return m, th / 10, shot


def summary(m, tnm, shot):
    out = {"dose_e_per_A2": DOSE, "thickness_nm": tnm.tolist(), "shot_psd_A2": shot.tolist(), "grids": {}}
    for n, v in sorted(m.items(), key=lambda kv: -int(kv[0])):
        g = dict(dx=v["dx"], band_limit_A=1 / v["q_cut"], forward_s=v["timing"]["term"]["forward_s"])
        for var in ("no term", "term", "add-back"):
            r = v["variants"][var]
            g[var] = dict(transmission_error_pct=[round(100 * (x - 1), 2) for x in r["mean_ratio"]])
            for b, y in r["band"].items():
                g[var][f"error_over_shot_{b}"] = None if any(e is None for e in y) else \
                    [round(e / s, 4) for e, s in zip(y, shot)]
        out["grids"][n] = g
    return out


def main():
    C.apply()
    m, tnm, shot = load()
    S = summary(m, tnm, shot)
    (C.SLIDES / "coarse_pixel_summary.json").write_text(json.dumps(S, indent=1))
    for n, g in S["grids"].items():
        print(f"{g['dx']:.2f} A: band limit {g['band_limit_A']:.1f} A, forward {g['forward_s']:.0f} s, "
              f"800 nm transmission add-back {g['add-back']['transmission_error_pct'][-1]}% term "
              f"{g['term']['transmission_error_pct'][-1]}%, error/shot at 800 nm 20A "
              f"{g['add-back']['error_over_shot_20A'][-1]} 4A {(g['add-back']['error_over_shot_4A'] or [None])[-1]}")

    fig, axs = C.plt.subplots(1, 2, figsize=(7.0, 4.3), sharey=True, gridspec_kw=dict(wspace=0.12))
    for ax, b, title in zip(axs, ("20A", "4A"), ("near 20 Å", "near 4 Å")):
        ax.axhspan(1, 10, color="#f3f3f3", zorder=0, lw=0)
        ax.axhline(1, color=C.INK, lw=1.6, ls="--")
        for n in sorted(m, key=lambda s: -int(s)):
            v = m[n]["variants"]
            col = COLORS[n]
            ab = v["add-back"]["band"][b]
            if any(e is None for e in ab):
                ax.text(tnm[0], 0.15, f"{m[n]['dx']:.2f} Å pixels:\nband limit {1 / m[n]['q_cut']:.1f} Å",
                        fontsize=14, color=col, va="bottom")
                continue
            ax.plot(tnm, np.array(ab) / shot, "-o", color=col, ms=6, lw=2.8, zorder=4)
            if m[n]["q_cut"] < 0.5:                       # band limit inside the aperture: the add-back matters
                ax.plot(tnm, np.array(v["term"]["band"][b]) / shot, "--", color=col, lw=2.0, zorder=3)
            ax.annotate(f"{m[n]['dx']:.2f} Å", (tnm[-1], ab[-1] / shot[-1]), xytext=(7, DY.get((b, n), 0)),
                        textcoords="offset points", va="center", fontsize=14, color=col)
        ax.set_title(title, fontsize=17)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(tnm)
        ax.set_xticklabels([f"{t:g}" for t in tnm])
        ax.minorticks_off()
        ax.set_xlim(tnm[0] / 1.2, tnm[-1] * 2.1)
        ax.set_ylim(1e-4, 5)
        ax.set_xlabel("Lamella thickness (nm)")
    axs[0].set_ylabel("Error / shot noise, one tilt")
    axs[0].text(tnm[0], 1.25, "shot noise, 3 e/Å²", fontsize=14, color=C.INK, va="bottom")
    axs[1].plot([], [], "-o", color=C.INK2, ms=6, lw=2.8, label="add-back")
    axs[1].plot([], [], "--", color=C.INK2, lw=2.0, label="absorption only")
    axs[1].legend(loc="lower right", fontsize=13, handlelength=2.0)
    fig.text(0.5, -0.09, "300 kV, 3 µm underfocus at the mid-plane, 10 mrad aperture; "
             "reference: multislice at 0.24 Å pixels", ha="center", fontsize=13, color=C.INK2)
    C.save(fig, "fig_coarse_pixel.png")


if __name__ == "__main__":
    main()
