"""Mean inner potential (MIP) of water and ice, every value scaled to 0.94 g/cm^3 (left), and the protein to ice
contrast that each choice of ice and protein MIP gives (right).

MIP is taken as proportional to mass density. Sources, reported densities and scaling are in literature.md
and values.py. Writes Talks/2026_CZI_cryoET/mip/fig_mip.png and mip_numbers.json.
    ~/data/icecore/forward/bin/py fig_mip.py
"""
from __future__ import annotations

import json
import math

import common as C
import values as V

PROT_ERR = 0.04       # 1 sigma of the protein factor (fraction of the isolated-atom value), see literature.md


def panel_values(ax, rows, rec, rec_err):
    n = len(rows)
    y = list(range(n))[::-1]
    ax.axvspan(rec - rec_err, rec + rec_err, color=C.BAND, zorder=0, lw=0)
    ax.text(rec, n - 0.5, "recommended", ha="center", va="bottom", fontsize=15, color=C.BLUE)
    for yi, r in zip(y, rows):
        col = V.COLORS[r["group"]]
        pts = r["points"]
        if len(pts) > 1:
            lo, hi = min(p["v094"] for p in pts), max(p["v094"] for p in pts)
            ax.plot([lo, hi], [yi, yi], color=col, lw=2.2, alpha=0.5)
        for p in pts:
            e = p["e094"]
            ax.errorbar(p["v094"], yi, xerr=e if e > 0 else None, fmt="o", color=col,
                        ms=10 if len(pts) == 1 else 8, capsize=5, lw=2.2)
        if len(pts) == 1:
            v, e = pts[0]["v094"], pts[0]["e094"]
            vtxt = f"{v:.2f}" if e == 0 else (f"{v:.1f} ± {e:.1f}" if e >= 0.5 else f"{v:.2f} ± {e:.2f}")
        else:
            vtxt = f"{lo:.1f} to {hi:.1f}"
        ax.text(5.85, yi, vtxt + " V", va="center", ha="right", fontsize=15, color=col)
    ax.set_yticks(y)
    ax.set_yticklabels([r["label"] for r in rows], fontsize=15)
    for tl, r in zip(ax.get_yticklabels(), rows):
        tl.set_color(V.COLORS[r["group"]])
    ax.set_xlim(2.2, 5.9)
    ax.set_xticks([2.5, 3.0, 3.5, 4.0, 4.5, 5.0])
    ax.spines["bottom"].set_bounds(2.2, 5.0)
    ax.set_ylim(-0.6, n - 0.45)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Mean inner potential of ice at 0.94 g/cm³ (V)", x=0.38)


def contrast_cases(iam_ice, iam_prot, ratio, rec_err, dft_lo, dft_hi):
    """Protein minus ice potential (V) for each choice; (label, value, lo, hi, colour)."""
    rec = ratio * iam_ice
    both = ratio * iam_prot - rec
    both_err = math.hypot(PROT_ERR * iam_prot, rec_err)
    return [
        ("Isolated atoms\nfor both", iam_prot - iam_ice, None, None, C.INK),
        ("Ice from older DFT,\nprotein isolated atoms", None, iam_prot - dft_hi, iam_prot - dft_lo, C.ORANGE),
        ("Ice corrected,\nprotein isolated atoms", iam_prot - rec, None, None, C.GREY),
        ("Both × 0.92\n(protein assumed)", both, both - both_err, both + both_err, C.BLUE),
    ]


def panel_contrast(ax, cases, ref):
    n = len(cases)
    y = list(range(n))[::-1]
    for yi, (label, v, lo, hi, col) in zip(y, cases):
        if v is None:
            ax.barh(yi, lo, height=0.55, color=col, alpha=0.85)
            ax.barh(yi, hi - lo, left=lo, height=0.55, color=col, alpha=0.4)
            txt = f"+{100 * (lo / ref - 1):.0f} to +{100 * (hi / ref - 1):.0f}%"
            xt = hi
        else:
            ax.barh(yi, v, height=0.55, color=col, alpha=0.85)
            if lo is not None:
                ax.errorbar(v, yi, xerr=[[v - lo], [hi - v]], fmt="none", ecolor=C.INK, capsize=5, lw=1.8)
            c = 100 * (v / ref - 1)
            txt = "reference" if abs(c) < 0.5 else f"{c:+.0f}%".replace("-", "\u2212")
            xt = hi if hi is not None else v
        ax.text(xt + 0.08, yi, txt, va="center", ha="left", fontsize=15, color=col)
    ax.set_axisbelow(True)
    ax.axvline(ref, color=C.INK, lw=1.0, ls=":", zorder=3)
    ax.set_yticks(y)
    ax.set_yticklabels([c[0] for c in cases], fontsize=15)
    for tl, c in zip(ax.get_yticklabels(), cases):
        tl.set_color(c[4])
    ax.set_xlim(0, 6.2)
    ax.set_xticks([0, 1, 2, 3, 4, 5])
    ax.spines["bottom"].set_bounds(0, 5)
    ax.set_ylim(-0.6, n - 0.45)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Protein minus ice potential (V)", x=0.4)


def main():
    C.apply()
    iam_ice, iam_prot = C.iam_water(), C.iam_protein()
    ratio, ratio_err = C.water_ratio()
    rec, rec_err = ratio * iam_ice, V.REC_ERR
    rows = V.rows(iam_ice)
    dft = [p["v094"] for r in rows if r["label"].startswith("Other DFT") for p in r["points"]]
    cases = contrast_cases(iam_ice, iam_prot, ratio, rec_err, min(dft), max(dft))

    fig = C.plt.figure(figsize=(14.2, 4.6))
    ax1 = fig.add_axes([0.215, 0.17, 0.355, 0.74])
    ax2 = fig.add_axes([0.80, 0.17, 0.20, 0.74])
    panel_values(ax1, rows, rec, rec_err)
    panel_contrast(ax2, cases, iam_prot - iam_ice)
    fig.text(0.215 + 0.355 / 2, 1.0, "Ice values in the literature, scaled to 0.94 g/cm³", ha="center", va="bottom",
             fontsize=17, color=C.INK)
    fig.text(0.80 + 0.10, 1.0, "Protein to ice contrast, protein at 1.35 g/cm³", ha="center", va="bottom", fontsize=17,
             color=C.INK)
    C.save(fig, "fig_mip.png")

    out = {"iam_ice_094": iam_ice, "iam_water_0997": C.iam_water(C.RHO_WATER_MEAS), "iam_protein_135": iam_prot,
           "ratio": ratio, "ratio_err": ratio_err, "recommended": rec, "recommended_err": rec_err,
           "protein_factor_err": PROT_ERR, "rows": rows,
           "contrast": [{"label": c[0].replace("\n", " "), "v": c[1], "lo": c[2], "hi": c[3]} for c in cases]}
    (C.SLIDES / "mip_numbers.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    for r in rows:
        for p in r["points"]:
            print(f"{r['label'].replace(chr(10), ' / '):60s} {p['v094']:.2f} +- {p['e094']:.2f}")
    for c in cases:
        print(c[0].replace("\n", " "), c[1:4])
    print(f"isolated atoms ice {iam_ice:.3f} V, protein {iam_prot:.3f} V, ratio {ratio:.4f} +- {ratio_err:.4f}, "
          f"recommended {rec:.3f} +- {rec_err:.2f} V")


if __name__ == "__main__":
    main()
