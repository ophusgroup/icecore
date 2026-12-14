"""Mean inner potential (MIP) of water and ice, as reported and scaled to 0.94 g/cm^3 (left), and the protein to ice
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
    """Open markers: as reported, at the density of the measurement or calculation. Filled: scaled to 0.94 g/cm^3."""
    n = len(rows)
    y = list(range(n))[::-1]
    ax.axvspan(rec - rec_err, rec + rec_err, color=C.BAND, zorder=0, lw=0)
    ax.text(rec, -0.55, "recommended", ha="center", va="bottom", fontsize=14, color=C.BLUE)
    for yi, r in zip(y, rows):
        col = V.COLORS[r["group"]]
        pts = r["points"]
        scaled = [p for p in pts if abs(p["rho"] - C.RHO_ICE) > 1e-6]
        if len(pts) > 1:
            lo, hi = min(p["v094"] for p in pts), max(p["v094"] for p in pts)
            ax.plot([lo, hi], [yi, yi], color=col, lw=2.2, alpha=0.5)
            ax.plot([min(p["v"] for p in pts), max(p["v"] for p in pts)], [yi + 0.22] * 2, color=col, lw=1.6,
                    alpha=0.35)
        for p in pts:
            ms = 10 if len(pts) == 1 else 8
            if p in scaled:
                yo = yi + (0.22 if len(pts) > 1 else 0)
                ax.errorbar(p["v"], yo, xerr=p["e"] if p["e"] > 0 else None, fmt="o", mfc="white", mec=col,
                            mew=2.0, ecolor=col, elinewidth=1.4, alpha=0.9, ms=ms, capsize=4, zorder=3)
                if len(pts) == 1:
                    ax.annotate("", xy=(p["v094"] + 0.07, yi), xytext=(p["v"] - 0.07, yi),
                                arrowprops=dict(arrowstyle="-|>", color=col, lw=1.6, shrinkA=0, shrinkB=0),
                                zorder=4)
            e = p["e094"]
            ax.errorbar(p["v094"], yi, xerr=e if e > 0 else None, fmt="o", color=col, ms=ms, capsize=5, lw=2.2,
                        zorder=5)
        if len(pts) == 1:
            v, e = pts[0]["v094"], pts[0]["e094"]
            vtxt = f"{v:.2f}" if e == 0 else (f"{v:.1f} ± {e:.1f}" if e >= 0.5 else f"{v:.2f} ± {e:.2f}")
        else:
            vtxt = f"{lo:.1f} to {hi:.1f}"
        ax.text(5.95, yi, vtxt + " V", va="center", ha="right", fontsize=15, color=col)
        if "Harscher" in r["label"]:
            # same 1998 study: polystyrene 8.5 +- 0.7 V (Dunin-Borkowski et al. 2019, quoting Harscher and Lichte);
            # 6.48 +- 0.24 V at 5.3 K in Lu et al. 2026
            ax.text(2.32, yi - 0.5, "same study: polystyrene 8.5 V, 30% above 6.5 V\nat 5 K (2026), so its scale is uncertain",
                    va="center", ha="left", fontsize=12.5, color=col, linespacing=1.05)
    ax.set_yticks(y)
    ax.set_yticklabels([r["label"] for r in rows], fontsize=15)
    for tl, r in zip(ax.get_yticklabels(), rows):
        tl.set_color(V.COLORS[r["group"]])
    ax.set_xlim(2.2, 6.0)
    ax.set_xticks([2.5, 3.0, 3.5, 4.0, 4.5, 5.0])
    ax.spines["bottom"].set_bounds(2.2, 5.0)
    ax.set_ylim(-0.6, n - 0.45)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Mean inner potential (V)", x=0.37)
    from matplotlib.lines import Line2D
    keys = [Line2D([], [], ls="none", marker="o", mfc="white", mec=C.INK2, mew=2.0, ms=9),
            Line2D([], [], ls="none", marker="o", color=C.INK2, ms=9)]
    ax.legend(keys, ["as reported (liquid, near 1.0 g/cm³)", "scaled to vitreous ice, 0.94 g/cm³"], ncol=2,
              loc="lower center", bbox_to_anchor=(0.5, 1.0), fontsize=14, handletextpad=0.3, columnspacing=1.2,
              borderaxespad=0.1, labelcolor=C.INK2)


def contrast_cases(iam_ice, iam_prot, ratio, rec_err, ice_old):
    """Protein minus ice potential (V) for each choice; (label, value, lo, hi, colour)."""
    rec = ratio * iam_ice
    both = ratio * iam_prot - rec
    both_err = math.hypot(PROT_ERR * iam_prot, rec_err)
    return [
        ("Isolated atoms\nfor both", iam_prot - iam_ice, None, None, C.INK),
        (f"Ice {ice_old:.1f} V (1998),\nprotein isolated atoms", iam_prot - ice_old, None, None, C.GREY),
        ("Ice × 0.92,\nprotein isolated atoms", iam_prot - rec, None, None, C.GREY),
        ("Both × 0.92\n(recommended)", both, both - both_err, both + both_err, C.BLUE),
    ]


def panel_factors(ax, ratio, ratio_err, iam_prot, rec):
    """Ratio to isolated atoms for bonded solids; top axis: the protein minus ice potential a protein at that ratio
    would give, with ice at the recommended value."""
    rows = V.FACTORS
    n = len(rows)
    y = list(range(n))[::-1]
    ax.axvspan(ratio - PROT_ERR, ratio + PROT_ERR, color=C.BAND, zorder=0, lw=0)
    ax.text(ratio, -0.55, "used for protein", ha="center", va="bottom", fontsize=14, color=C.BLUE)
    ax.axvline(1.0, color=C.INK, lw=1.0, ls=":", zorder=1)
    ax.text(1.008, (n - 1) / 2, "isolated atoms", ha="left", va="center", rotation=90, fontsize=14, color=C.INK)
    for yi, (label, group, pts) in zip(y, rows):
        col = V.FACTOR_COLORS[group]
        for r, e in pts:
            if r is None:
                r, e = ratio, ratio_err
            ax.errorbar(r, yi, xerr=e if e else None, fmt="o", color=col, ms=9 if len(pts) == 1 else 8, capsize=5,
                        lw=2.2, zorder=5)
    ax.set_yticks(y)
    ax.set_yticklabels([r[0] for r in rows], fontsize=14)
    for tl, r in zip(ax.get_yticklabels(), rows):
        tl.set_color(V.FACTOR_COLORS[r[1]])
    ax.set_xlim(0.62, 1.04)
    ax.set_xticks([0.7, 0.8, 0.9, 1.0])
    ax.set_ylim(-0.6, n - 0.45)
    ax.grid(axis="y", visible=False)
    ax.set_xlabel("Ratio to isolated atoms")
    top = ax.secondary_xaxis("top", functions=(lambda f: f * iam_prot - rec, lambda d: (d + rec) / iam_prot))
    top.set_xticks([1.5, 2.0, 2.5, 3.0, 3.5])
    top.tick_params(labelsize=14, colors=C.INK2)
    top.set_xlabel("Protein minus ice potential at this ratio (V)", fontsize=15, color=C.INK2, labelpad=6)


def main():
    C.apply()
    iam_ice, iam_prot = C.iam_water(), C.iam_protein()
    ratio, ratio_err = C.water_ratio()
    rec, rec_err = ratio * iam_ice, V.REC_ERR
    rows = V.rows(iam_ice)
    ice_old = next(r for r in rows if "Harscher" in r["label"])["points"][0]["v094"]
    cases = contrast_cases(iam_ice, iam_prot, ratio, rec_err, ice_old)

    fig = C.plt.figure(figsize=(14.2, 4.6))
    ax1 = fig.add_axes([0.205, 0.14, 0.30, 0.66])
    ax2 = fig.add_axes([0.765, 0.14, 0.235, 0.66])
    panel_values(ax1, rows, rec, rec_err)
    panel_factors(ax2, ratio, ratio_err, iam_prot, rec)
    fig.text(0.205 + 0.30 / 2, 0.97, "Mean inner potential of water and ice", ha="center", va="bottom",
             fontsize=17, color=C.INK)
    fig.text(0.765 + 0.235 / 2, 0.97, "Bonded solids against isolated atoms", ha="center", va="bottom", fontsize=17,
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
