"""Slide figure: error of each protein model against all atoms with explicit hydrogens, as error power over
the shot noise power of one tilt (3 e/A^2), in the deck's three bands (20, 7 and 3 A; CONVENTIONS.md).

    python fig_representation.py

Left, one tilt, whole field of a 100 nm lamella (errors that differ from place to place; pass line 10%):
  united atom      forward hydrogen study (saved exit waves, proteins and RNA, no water)
  coarse-grained   benchmark rows (a) minus (b): one bead per residue against atomic proteins, both in
                   continuum water, rung 5 images (if row (a) is there; else an estimate from the 20S box)
  maps             estimate, (1 - T_d)^2 times the image signal of the same proteins and RNA (dashed)
Right, one 20S proteasome in its window, from the box study (analyze_box.py). This error is the same in every
copy, so for an average of N particles the pass line is 10% / N; lines for N = 100 and 10,000 are drawn.
Inputs: $ICECORE_DATA/talk/protein/lamella_errors.npz and box_proteasome_20S_n1024_L256_errors.npz.
"""
from __future__ import annotations

import matplotlib.pyplot as plt
import numpy as np

import common as C
import style as S

REPS = ["beads", "map20", "map7", "map3", "ua"]
X = np.arange(len(C.BANDS))


def main():
    S.apply()
    L = np.load(C.OUT / "lamella_errors.npz")
    B = np.load(C.OUT / "box_proteasome_20S_n1024_L256_errors.npz")
    t = 1000
    Pc = float(L[f"Pcount_{t}"])
    have_rowa = f"band20A_beads_{t}" in L.files
    left, est = {}, {}
    for k in REPS:
        if k == "beads" and not have_rowa:          # estimate: box ratio error / signal times the lamella signal
            sig_box = [float(C.band_mean(B["sig_img"], B["q"], b)) / float(B["P_count"]) for b in C.BANDS]
            left[k] = np.array([float(B[f"band{b}_beads"]) / s * float(L[f"band{b}_sig_{t}"]) / Pc
                                for b, s in zip(C.BANDS, sig_box)])
            est[k] = True
        else:
            left[k] = np.array([float(L[f"band{b}_{k}_{t}"]) / Pc for b in C.BANDS])
            est[k] = k.startswith("map")
    right = {k: np.array([float(B[f"band{b}_{k}"]) for b in C.BANDS]) for k in REPS}

    fig, axs = plt.subplots(1, 2, figsize=(6.1, 4.7), sharey=True, gridspec_kw=dict(wspace=0.1))
    for ax, vals, title in ((axs[0], left, "One tilt, 100 nm"),
                            (axs[1], right, "One 20S, every copy")):
        ax.axhspan(C.PASS, 10, color=S.BAND, lw=0, zorder=0)
        ax.axhline(C.PASS, color=S.INK, lw=1.8, zorder=1)
        for k in REPS:
            e = est[k] and ax is axs[0]
            ax.semilogy(X, vals[k], "--" if e else "-", color=S.COLOR[k], lw=2.4, zorder=3)
            ax.semilogy(X, vals[k], "o", color=S.COLOR[k], ms=8, mfc="white" if e else S.COLOR[k], mew=2, zorder=4)
        ax.set_xticks(X)
        ax.set_xticklabels([C.BAND_LABEL[b] for b in C.BANDS], fontsize=13)
        ax.tick_params(axis="x", length=0, pad=6)
        ax.set_xlim(-0.35, len(X) - 0.65)
        ax.set_title(title, fontsize=16, pad=8)
        ax.grid(visible=False)
    axs[0].set_ylim(3e-7, 3.0)
    axs[0].set_ylabel("Error / shot noise of one tilt")
    # curves: one legend, in the empty lower part of the left panel
    from matplotlib.lines import Line2D
    hs = [Line2D([], [], color=S.COLOR[k], lw=2.4, marker="o", ms=7) for k in REPS[::-1]]
    leg = axs[0].legend(hs, [S.LABEL[k] for k in REPS[::-1]], loc="lower left", fontsize=12, handlelength=1.8,
                        labelspacing=0.2, borderaxespad=0.3, frameon=False,
                        title="dashed, open: estimate" if any(est.values()) else None, title_fontsize=12)
    leg._legend_box.align = "left"
    # pass lines: 10% of the shot noise of one tilt; for an error repeated in every copy of an average of N, 10% / N
    for N in (1e2, 1e4):
        axs[1].axhline(C.PASS / N, color=S.INK, lw=1.4, ls=(0, (2, 2)), zorder=1)
    for yv, txt in ((C.PASS, "one tilt: 10%"), (C.PASS / 1e2, "average of 100"), (C.PASS / 1e4, "average of 10,000")):
        axs[1].text(len(X) - 0.6, yv, txt, fontsize=13, ha="left", va="center", color=S.INK)
    axs[1].text((len(X) - 1) / 2, np.sqrt(C.PASS * 3.0), "fails for one tilt", fontsize=13, ha="center",
                va="center", color=S.INK)                                  # label the grey band (rule 15)
    S.save(fig, "fig_representation.png")
    print("row (a) used" if have_rowa else "row (a) not there: coarse-grained on the left is an estimate (dashed)")
    for k in REPS:
        print(f"{k:6s} left " + " ".join(f"{v:.2e}" for v in left[k]) + "   right " + " ".join(f"{v:.2e}" for v in right[k]))


if __name__ == "__main__":
    main()
