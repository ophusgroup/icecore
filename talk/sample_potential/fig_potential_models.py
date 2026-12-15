"""Figures for the v07 slides "Sample: Atomic Potentials, Lookup Table or Integration" (fig_iam.png) and
"Sample: Bonding and Charged Residues" (fig_charge.png), from potential_models.json (potential_models.py).

Errors: power of the contrast difference against the lookup table in the 20, 7 and 3 A bands, over the shot noise
power of one tilt (3 e/A^2, zero-loss), on a 250 A crop of the benchmark cell around the 20S proteasome, 100 and
200 nm. GPU time per 2.5 A slice on one L40S: the lookup table is measured (cell1000mip_rowc, whole cell, 4096^2,
potential with absorptive terms, 92.8 s over 3200 slices); the other methods are estimates, the lookup time times
(1 + the ratio of each method's elastic potential to the full lookup, measured together in potential_models.py on
the same atoms and GPU), since the absorptive terms still come from the lookup; for direct quadrature the
real-space table ratio times the per-atom ratio of direct quadrature to the table in potential_cost.py.
HPC numbers only.
"""
from __future__ import annotations

import json

import numpy as np
from matplotlib.patches import Patch

import common as C

L40S_LOOKUP_S = 92.78966537863016 / 3200      # cell1000mip_rowc seed 1, potential per slice, one L40S


def load():
    return json.loads((C.SLIDES / "potential_models.json").read_text())


def rows(d):
    return {int(round(r["thickness_nm"])): r for r in d["rows"]}


def band_axis(ax, bands, ylim):
    x = np.arange(len(bands))
    ax.axhspan(C.PASS, 100, color="#f3f3f3", zorder=0, lw=0)
    ax.axhline(C.PASS, color=C.INK, lw=1.6, zorder=2)
    ax.set_xticks(x)
    ax.set_xticklabels([f"{b}\n{C.BAND_NAME[b].replace(', ', ',\n').replace(' ', '\n')}" for b in bands],
                       linespacing=1.15)
    ax.tick_params(axis="x", colors=C.INK, labelsize=14, length=0)
    ax.set_yscale("log")
    ax.set_xlim(-0.5, len(bands) - 1 + 0.5)
    ax.set_ylim(*ylim)
    ax.grid(axis="x", visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.set_ylabel("Error / shot noise of one tilt")
    return x


KEY = {"20 Å": "20A", "7 Å": "7A", "3 Å": "3A"}


def series(ax, x, R, wave, col, label, dx=0.0, ms=9):
    for t, mk, fill, lw in ((200, "-o", col, 2.4), (100, "--o", "white", 1.8)):
        y = [R[t]["error_over_shot"][wave][KEY[b]] for b in C.BANDS]
        ax.plot(x + dx, y, mk, color=col, mfc=fill, mec=col, mew=2.2, ms=ms, lw=lw, zorder=3,
                label=f"{label}, {t} nm")


def cost_rows(d):
    R = rows(d)
    tm = {k: sum(r["timing_s"][k] for r in R.values()) for k in ("lookup", "integrate", "rstable")}
    pc = json.loads((C.SLIDES / "potential_cost_mps.json").read_text())
    direct_per_table = pc["direct_us_per_atom"] / pc["realspace_table_us_per_atom"]
    r_int = tm["integrate"] / tm["lookup"]
    r_rs = tm["rstable"] / tm["lookup"]
    # the other methods replace the elastic potential only; the absorptive terms still come from the lookup
    out = [("lookup\ntable", L40S_LOOKUP_S, True),
           ("integration\nin slices", L40S_LOOKUP_S * (1 + r_int), False),
           ("real-space\ntable", L40S_LOOKUP_S * (1 + r_rs), False),
           ("direct\nquadrature", L40S_LOOKUP_S * (1 + r_rs * direct_per_table), False)]
    info = dict(ratio_integrate=r_int, ratio_rstable=r_rs, ratio_direct_per_table=direct_per_table,
                seconds={n.replace("\n", " "): v for n, v, _ in out})
    return out, info


def fig_iam():
    d = load()
    R = rows(d)
    bands = list(C.BANDS)
    fig, (ax, bx) = C.plt.subplots(1, 2, figsize=(11.4, 4.9), gridspec_kw=dict(width_ratios=[1.4, 1.4], wspace=0.36))
    x = band_axis(ax, bands, (1e-7, 1))
    ax.text(-0.4, C.PASS * 1.3, "pass line: 10% of the shot noise", fontsize=14, color=C.INK, va="bottom")
    series(ax, x, R, "rstable", C.ORANGE, "Real-space table")
    series(ax, x, R, "integrate", C.BLUE, "Integration")
    from matplotlib.lines import Line2D
    h = [Line2D([], [], color=C.ORANGE, lw=2.4), Line2D([], [], color=C.BLUE, lw=2.4),
         Line2D([], [], color=C.INK, marker="o", lw=2.4, ms=8),
         Line2D([], [], color=C.INK, marker="o", mfc="white", ls="--", lw=1.8, ms=8)]
    ax.legend(h, ["Real-space table", "Integration", "200 nm", "100 nm"], loc="center", bbox_to_anchor=(0.5, 0.33),
              ncol=2, fontsize=13, handlelength=1.8, borderaxespad=0.2, labelspacing=0.3, columnspacing=1.2)
    ax.text(-0.42, 2.2e-4, "Real-space table, 3 Å cutoff:\nmean intensity +1.6% (100 nm), +3.2% (200 nm)",
            fontsize=12, color=C.ORANGE, va="top", linespacing=1.15)
    ax.set_title("Change against the lookup table", fontsize=17)
    out, info = cost_rows(d)
    for i, (name, v, measured) in enumerate(out):
        bx.bar(i, 1e3 * v, width=0.7, color="#555555" if measured else "#b5b5b5",
               edgecolor="#555555", lw=1.2, zorder=3)
        txt = f"{1e3 * v:.0f} ms" if v < 1 else f"{v:.1f} s"
        bx.text(i, 1e3 * v * 1.25, txt, ha="center", va="bottom", fontsize=14, color=C.INK)
    bx.set_yscale("log")
    bx.set_ylim(10, 3e4)
    bx.set_yticks([10, 100, 1000, 10000])
    bx.set_yticklabels(["10", "100", "1000", "10000"])
    bx.yaxis.set_minor_formatter(C.plt.NullFormatter())
    bx.set_xlim(-0.6, len(out) - 0.4)
    bx.set_xticks(range(len(out)))
    bx.set_xticklabels([n for n, _, _ in out], fontsize=13, color=C.INK, linespacing=1.1)
    bx.tick_params(axis="x", length=0)
    bx.grid(axis="x", visible=False)
    bx.spines["bottom"].set_visible(False)
    bx.legend([Patch(facecolor="#555555", edgecolor="#555555"), Patch(facecolor="#b5b5b5", edgecolor="#555555")],
              ["measured", "estimate"], loc="upper left", fontsize=13, handlelength=1.0, borderaxespad=0.1)
    bx.set_ylabel("GPU time per slice (ms)")
    bx.set_title("Potential, whole cell, one L40S", fontsize=17)
    C.save(fig, "fig_iam.png")
    print("cost:", json.dumps(info, indent=1))
    for t, r in R.items():
        print(t, "nm", {w: {b: float(f"{v:.2g}") for b, v in r["error_over_shot"][w].items()}
                        for w in ("integrate", "rstable")})


CHARGE_SERIES = (("bonding", C.GREY, "Bonding, mean potential 8% lower"),
                 ("q_born", C.BLUE, "Charges, ions and water screen"),
                 ("q_debye", C.ORANGE, "Charges, ions screen"),
                 ("q_bare", C.RED, "Charges, bare: upper bound"))


def fig_charge():
    """Bars: 200 nm; black ticks: 100 nm; one group per band, log scale, with the pass line."""
    d = load()
    R = rows(d)
    bands = list(C.BANDS)
    fig, ax = C.plt.subplots(1, 1, figsize=(8.0, 4.7))
    bottom = 1e-4
    x = band_axis(ax, bands, (bottom, 5e3))
    w = 0.2
    for i, (wv, col, lab) in enumerate(CHARGE_SERIES):
        xs = x + (i - 1.5) * w
        y2 = np.array([R[200]["error_over_shot"][wv][KEY[b]] for b in bands])
        y1 = np.array([R[100]["error_over_shot"][wv][KEY[b]] for b in bands])
        ax.bar(xs, y2 - bottom, bottom=bottom, width=0.9 * w, color=col, edgecolor="white", lw=0.8, zorder=3,
               hatch="//" if wv == "q_bare" else None)
        ax.hlines(y1, xs - 0.4 * w, xs + 0.4 * w, colors=C.INK, lw=2.4, zorder=4)
    from matplotlib.lines import Line2D
    h = [Patch(facecolor=col, edgecolor="white", hatch="//" if wv == "q_bare" else None)
         for wv, col, _ in CHARGE_SERIES]
    h += [Line2D([], [], color=C.INK, lw=1.6), Line2D([], [], color=C.INK, lw=2.4)]
    labs = [lab for _, _, lab in CHARGE_SERIES] + ["Pass line, 10% of the shot noise", "Bars 200 nm, ticks 100 nm"]
    ax.legend(h, labs, loc="upper right", fontsize=12, handlelength=1.4, borderaxespad=0.2, labelspacing=0.3,
              framealpha=0.95, edgecolor="none")
    ax.set_title("Change against neutral isolated atoms", fontsize=17)
    C.save(fig, "fig_charge.png")
    for t, r in R.items():
        print(t, "nm", {w: {b: float(f"{v:.2g}") for b, v in r["error_over_shot"][w].items()}
                        for w in ("bonding", "q_bare", "q_debye", "q_born", "pq_bare", "pq_debye", "pq_born")})


def fig_charge_small():
    """Decision-table companion: 200 nm, bonding and screened charges per band, in % of the shot noise of one
    tilt, with the pass lines of one particle (10%) and of an average of 10 (10% / 10)."""
    d = load()
    R = rows(d)
    bands = list(C.BANDS)
    fig, ax = C.plt.subplots(1, 1, figsize=(3.6, 4.6))
    x = np.arange(len(bands))
    w = 0.34
    for i, (wv, col, lab) in enumerate((("bonding", C.GREY, "Bonding"),
                                         ("q_born", C.BLUE, "Charges, screened"))):
        y = np.array([100 * R[200]["error_over_shot"][wv][KEY[b]] for b in bands])
        ax.bar(x + (i - 0.5) * w, y - 0.01, bottom=0.01, width=0.9 * w, color=col, edgecolor="white", lw=0.8,
               zorder=3, label=lab)
    for yv, txt, ls in ((10.0, "N = 1", "-"), (1.0, "N = 10", "--")):
        ax.axhline(yv, color=C.INK, lw=1.5, ls=ls, zorder=2)
        ax.text(2.52, yv * 1.12, txt, ha="right", va="bottom", fontsize=14, color=C.INK)
    ax.set_xticks(x)
    ax.set_xticklabels([b for b in bands])
    ax.tick_params(axis="x", colors=C.INK, labelsize=16, length=0)
    ax.set_yscale("log")
    ax.set_ylim(0.05, 100)
    ax.set_yticks([0.1, 1, 10])
    ax.set_yticklabels(["0.1%", "1%", "10%"])
    ax.set_xlim(-0.55, 2.55)
    ax.grid(axis="x", visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.set_title("Change at 200 nm", fontsize=16)
    ax.legend(handles=[Patch(facecolor=C.GREY), Patch(facecolor=C.BLUE)], labels=["Bonding", "Charges,\nscreened"],
              loc="upper left", fontsize=13, handlelength=1.0,
              borderaxespad=0.1, framealpha=0.95, edgecolor="none", labelspacing=0.25)
    C.save(fig, "fig_charge_small.png")


if __name__ == "__main__":
    C.apply()
    fig_iam()
    fig_charge()
    fig_charge_small()
