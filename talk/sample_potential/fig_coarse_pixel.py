"""Coarse pixels with the absorptive term and the add-back: image error over the shot noise of one tilt, and the
transmitted intensity, against lamella thickness.

Reads forward/scripts/coarse_pixel.py output (runs/coarse_pixel/metrics.json): cell1000, atomic water (one seed),
multislice at 300 kV with 2.5 A slices, 3 um underfocus at the lamella mid-plane, 10 mrad aperture, imaged at 0.49,
0.98 and 1.95 A pixels and compared with multislice at 0.2441 A pixels (runs/cell1000s_rowc). Errors are on the
mean-normalized contrast I / <I> - 1, as in coarse_pixel.py; the 20 A band is 16 to 25 A.
The shot noise of one tilt is 1 / (D <I_zl>) for D = 3 e/A^2 and the mean zero-loss intensity <I_zl> of the
reference (rung 5, mean_I5 in analysis.npz), as on the Tradeoffs grid (talk/deck/CONVENTIONS.md).
Writes fig_coarse_pixel.png and coarse_pixel_summary.json in the slide folder. CPU only.
"""
from __future__ import annotations

import json

import numpy as np

import common as C

GRIDS = (("2048", C.INK), ("1024", C.BLUE), ("512", C.PURPLE))
BAND_KEY = {"20 Å": "20A"}                       # metrics.json keys of the bands it has
DY = {"512": 9, "1024": -9}                     # end-label offsets (points) where labels would touch


# each coarse-pixel run is scored against the reference made with the same water potential; the MIP-fixed
# rerun (water scaled 0.921 at low q) has its own row (c) reference
REF_OF = {"coarse_pixel": "cell1000s_rowc", "coarse_pixel_mip": "cell1000mip_rowc"}


def load(run):
    m = json.loads((C.FORWARD_RUNS / run / "metrics.json").read_text())
    A = np.load(C.FORWARD_RUNS / REF_OF[run] / "analysis.npz")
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


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="coarse_pixel", choices=sorted(REF_OF))
    run = ap.parse_args().run
    C.apply()
    m, tnm, shot = load(run)
    S = summary(m, tnm, shot)
    (C.SLIDES / "coarse_pixel_summary.json").write_text(json.dumps(S, indent=1))
    for n, g in S["grids"].items():
        for var in ("term", "add-back"):
            print(f"{g['dx']:.2f} A {var:9s}: error/shot 20A {g[var]['error_over_shot_20A']}")

    fig, (ax, ax2) = C.plt.subplots(1, 2, figsize=(8.4, 4.4), gridspec_kw=dict(wspace=0.42))
    # left: error in the 20 A band over the shot noise of one tilt
    ax.axhspan(C.PASS, 10, color="#f3f3f3", zorder=0, lw=0)
    ax.axhline(C.PASS, color=C.INK, lw=1.6, zorder=2)
    ax.text(tnm[0], 1.6, "fails: above 10% of the shot noise", fontsize=13, color=C.INK, va="top")
    for n, col in GRIDS:
        v = m[n]["variants"]
        ab = np.array(v["add-back"]["band"]["20A"]) / shot
        ax.plot(tnm, ab, "-o", color=col, ms=6, lw=2.8, zorder=4)
        if m[n]["q_cut"] < 0.5:                           # band limit inside the aperture: the add-back matters
            ax.plot(tnm, np.array(v["term"]["band"]["20A"]) / shot, "--", color=col, lw=2.0, zorder=3)
        ax.annotate(f"{m[n]['dx']:.2f} Å", (tnm[-1], ab[-1]), xytext=(7, DY.get(n, 0)), textcoords="offset points",
                    va="center", fontsize=14, color=col)
    thickness_axis(ax, tnm)
    ax.set_yscale("log")
    ax.set_ylim(1e-5, 2)
    ax.set_ylabel("Error / shot noise of one tilt")
    ax.set_title("Image error, 20 Å band", fontsize=17)
    # right: transmitted intensity
    ax2.axhline(0, color=C.INK, lw=1.4, zorder=2)
    for n, col in GRIDS:
        v = m[n]["variants"]
        for var, ls in (("no term", ":"), ("term", "--"), ("add-back", "-o")):
            if var == "term" and m[n]["q_cut"] >= 0.5:
                continue
            y = 100 * (np.array(v[var]["mean_ratio"]) - 1)
            ax2.plot(tnm, y, ls, color=col, ms=6, lw=2.8 if var == "add-back" else 2.0, zorder=3)
    thickness_axis(ax2, tnm)
    ax2.set_ylim(-50, 110)
    ax2.set_ylabel("Transmitted intensity error (%)")
    ax2.text(tnm[0], 50, "no absorption", fontsize=13, color=C.INK2, va="center")
    ax2.text(tnm[0], -35, "absorption only", fontsize=13, color=C.INK2, va="center")
    ax2.set_title("Transmitted intensity", fontsize=17)
    ax.plot([], [], "--", color=C.INK2, lw=2.0, label="absorption only")
    ax.plot([], [], "-o", color=C.INK2, ms=6, lw=2.8, label="absorption and add-back")
    ax.legend(loc="lower right", fontsize=13, handlelength=2.2, borderaxespad=0.2)
    C.save(fig, "fig_coarse_pixel.png")


if __name__ == "__main__":
    main()
