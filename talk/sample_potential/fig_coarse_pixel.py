"""Coarse pixels with the absorptive term and the add-back: error near 20 A and 4 A over the counting noise of one tilt.

Reads forward/scripts/coarse_pixel.py output (runs/coarse_pixel/metrics.json): cell1000, atomic water (one seed),
multislice at 300 kV with 2.5 A slices, 3 um underfocus at the lamella mid-plane, 10 mrad aperture, imaged at 0.49,
0.98 and 1.95 A pixels and compared with multislice at 0.2441 A pixels (runs/cell1000s_rowc). Errors are on the
mean-normalized contrast I / <I> - 1, as in coarse_pixel.py.

The noise is the counting noise of one tilt in the zero-loss image, as on the Tradeoffs grid (forward/scripts/grid.py,
talk/deck/CONVENTIONS.md): 1 / (D <I_zl>) for D = 3 e/A^2 and the mean zero-loss intensity <I_zl> of the reference
(rung 5, mean_I5 in analysis.npz) at each thickness. N_max = noise / error.
Writes fig_coarse_pixel.png and coarse_pixel_summary.json in the slide folder. CPU only.
"""
from __future__ import annotations

import json

import numpy as np

import common as C

DOSE = 3.0
COLORS = {"2048": C.INK, "1024": C.BLUE, "512": C.PURPLE}
DY = {("20A", "512"): -8, ("20A", "1024"): 8}    # label offsets (points) where labels would touch


def load():
    m = json.loads((C.FORWARD_RUNS / "coarse_pixel" / "metrics.json").read_text())
    A = np.load(C.FORWARD_RUNS / "cell1000s_rowc" / "analysis.npz")
    th = np.array([float(t) for t in A["thicknesses"]])
    noise = np.array([1.0 / (DOSE * float(A[f"mean_I5_{int(t)}"])) for t in th])
    return m, th / 10, noise


def summary(m, tnm, noise):
    out = {"dose_e_per_A2": DOSE, "noise": "counting noise of one tilt, zero-loss image (rung 5), 1/(D <I_zl>)",
           "thickness_nm": tnm.tolist(), "noise_psd_A2": noise.tolist(), "grids": {}}
    for n, v in sorted(m.items(), key=lambda kv: -int(kv[0])):
        g = dict(dx=v["dx"], band_limit_A=1 / v["q_cut"], forward_s=v["timing"]["term"]["forward_s"])
        for var in ("no term", "term", "add-back"):
            r = v["variants"][var]
            g[var] = dict(transmission_error_pct=[round(100 * (x - 1), 2) for x in r["mean_ratio"]])
            for b, y in r["band"].items():
                ok = not any(e is None for e in y)
                g[var][f"error_over_noise_{b}"] = [round(e / s, 5) for e, s in zip(y, noise)] if ok else None
                g[var][f"N_max_{b}"] = [round(s / e, 1) for e, s in zip(y, noise)] if ok else None
        out["grids"][n] = g
    return out


def main():
    C.apply()
    m, tnm, noise = load()
    S = summary(m, tnm, noise)
    (C.SLIDES / "coarse_pixel_summary.json").write_text(json.dumps(S, indent=1))
    for n, g in S["grids"].items():
        for var in ("term", "add-back"):
            print(f"{g['dx']:.2f} A {var:9s}: N_max 20A {g[var]['N_max_20A']}  4A {g[var]['N_max_4A']}")

    fig, axs = C.plt.subplots(1, 2, figsize=(7.0, 4.3), sharey=True, gridspec_kw=dict(wspace=0.12))
    for ax, b, title in zip(axs, ("20A", "4A"), ("near 20 Å", "near 4 Å")):
        ax.axhspan(0.1, 1, color="#f3f3f3", zorder=0, lw=0)
        ax.axhline(1, color=C.INK, lw=1.6, ls="--")
        for n in sorted(m, key=lambda s: -int(s)):
            v = m[n]["variants"]
            col = COLORS[n]
            ab = v["add-back"]["band"][b]
            if any(e is None for e in ab):
                ax.text(tnm[2], 2500, f"{m[n]['dx']:.2f} Å pixels:\nband limit {1 / m[n]['q_cut']:.1f} Å",
                        fontsize=14, color=col, va="bottom")
                continue
            nm = noise / np.array(ab)
            ax.plot(tnm, nm, "-o", color=col, ms=6, lw=2.8, zorder=4)
            if m[n]["q_cut"] < 0.5:                       # band limit inside the aperture: the add-back matters
                ax.plot(tnm, noise / np.array(v["term"]["band"][b]), "--", color=col, lw=2.0, zorder=3)
            ax.annotate(f"{m[n]['dx']:.2f} Å", (tnm[-1], nm[-1]), xytext=(7, DY.get((b, n), 0)),
                        textcoords="offset points", va="center", fontsize=14, color=col)
        ax.set_title(title, fontsize=17)
        ax.set_xscale("log")
        ax.set_yscale("log")
        ax.set_xticks(tnm)
        ax.set_xticklabels([f"{t:g}" for t in tnm])
        ax.minorticks_off()
        ax.set_xlim(tnm[0] / 1.2, tnm[-1] * 2.1)
        ax.set_ylim(0.4, 3e4)
        ax.set_xlabel("Lamella thickness (nm)")
    axs[0].set_ylabel(r"$N_\mathrm{max}$ = counting noise / error")
    axs[0].text(tnm[0], 0.78, "error above the counting noise", fontsize=12, color=C.INK2, va="top")
    axs[0].plot([], [], "-o", color=C.INK2, ms=6, lw=2.8, label="add-back")
    axs[0].plot([], [], "--", color=C.INK2, lw=2.0, label="absorption only")
    axs[0].legend(loc="upper right", fontsize=13, handlelength=2.0)
    fig.text(0.5, -0.07, "Counting noise of one tilt at 3 e/Å², zero-loss image\n300 kV, 3 µm underfocus at the "
             "lamella mid-plane, 10 mrad aperture", ha="center", va="top", fontsize=13, color=C.INK2, linespacing=1.4)
    C.save(fig, "fig_coarse_pixel.png")


if __name__ == "__main__":
    main()
