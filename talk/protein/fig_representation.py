"""Slide figure: error of each macromolecule representation against all atoms with explicit hydrogens,
in units of the counting noise of one tilt (3 e/A^2, 100 nm lamella).

    python fig_representation.py

Left, whole field of a 100 nm lamella (single tomogram, threshold 1):
  united atom   forward hydrogen study (saved exit waves, proteins and RNA, no water)
  beads         rows (a) minus (b) of the benchmark if row (a) has finished, else an estimate:
                the 20S box ratio error/signal times the image signal of the hydrogen-study lamella
  maps          estimate, (1 - T_d)^2 times the same image signal
Right, 20S proteasome in its window (subtomogram averaging): every curve from the box study
  (analyze_box.py), computed. The error repeats in every copy, so the right axis gives
  N_max = counting noise of one tilt / error power, the number of particles before it shows (deck CONVENTIONS.md).
Inputs: $ICECORE_DATA/talk/protein/lamella_errors.npz and box_proteasome_20S_n1024_L256_errors.npz.
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np

import common as C
import style as S

REPS = ["beads", "map20", "map8", "map4", "ua"]
KL = 7          # lamella spectra: average over 7 bins (0.015/A), about one CTF ring at 20 A
Q_MIN = 0.02    # frequencies below 1/(50 A) are outside both bands and not shown


def main():
    S.apply()
    L = np.load(C.OUT / "lamella_errors.npz")
    B = np.load(C.OUT / "box_proteasome_20S_n1024_L256_errors.npz")
    t = 1000
    qL, Pc = L["q"], float(L[f"Pcount_{t}"])
    qB = B["q"]
    sigL = L[f"sig_{t}"]
    have_rowa = f"beads_{t}" in L.files
    curves_L, est_L = {}, {}
    for k in REPS:
        if k == "ua":
            curves_L[k], est_L[k] = S.smooth(L[f"ua_{t}"], KL) / Pc, False
        elif k == "beads":
            if have_rowa:
                curves_L[k], est_L[k] = S.smooth(L[f"beads_{t}"], KL) / Pc, False
            else:
                rel = S.smooth(B["img_beads"], 5) / S.smooth(B["sig_img"], 5)
                curves_L[k], est_L[k] = np.interp(qL, qB, rel) * S.smooth(sigL, KL) / Pc, True
        else:
            curves_L[k], est_L[k] = S.smooth(L[f"{k}_{t}"], KL) / Pc, True
    curves_B = {k: S.smooth(B[f"ratio_{k}"], 3) for k in REPS}

    fig, axs = plt.subplots(1, 2, figsize=(6.35, 4.45), sharey=True)
    for ax, curves, est, q, thr, title, thr_label in (
            (axs[0], curves_L, est_L, qL, 1.0, "Whole 100 nm lamella", "one tomogram"),
            (axs[1], curves_B, {k: False for k in REPS}, qB, None, "One 20S proteasome", None)):
        S.band(ax, "20A")
        S.band(ax, "4A")
        S.resolution_lines(ax)
        m = q > Q_MIN
        for k in REPS:
            ax.semilogy(q[m], curves[k][m], color=S.COLOR[k], ls="--" if est[k] else "-", label=S.LABEL[k])
        if thr is not None:
            ax.axhline(thr, color=S.INK, lw=1.6, ls=(0, (4, 3)))
            ax.text(0.315, thr * 1.5, thr_label, ha="right", va="bottom", fontsize=14, color=S.INK)
        ax.set_xlim(0, 0.32)
        ax.set_xticks([0, 0.1, 0.2, 0.3])
        ax.set_xlabel("Spatial frequency (1/Å)")
        ax.set_title(title, pad=24, fontsize=16)
    axs[0].set_ylim(1e-7, 80)
    axs[0].set_ylabel("Error power / noise of one tilt")
    h, lab = axs[1].get_legend_handles_labels()
    order = [lab.index(S.LABEL[k]) for k in REPS]
    axs[0].legend([h[i] for i in order], [lab[i] for i in order], loc="lower right", fontsize=13,
                  handlelength=1.6, borderaxespad=0.2, labelspacing=0.25)
    for ax in axs:                                    # defocus: lamella mid-plane (left), molecule centre (right)
        ax.text(0.012, 38.0, "3 µm underfocus", fontsize=13, color=S.INK2, va="center")
    if any(est_L.values()):
        axs[0].text(0.012, 11.0, "dashed: estimate", fontsize=13, color=S.INK2, va="center")
    S.nmax_axis(axs[1])
    fig.subplots_adjust(wspace=0.08)
    S.save(fig, "fig_representation.png")
    info = json.loads(str(B["info"]))
    print("row (a) used" if have_rowa else "row (a) not finished: beads on the left are an estimate (dashed)")
    print(f"P_count 100 nm {Pc:.3f} A^2; box {info['n']}^2 of {info['dx']} A, window radius {info['radius']:.1f} A")


if __name__ == "__main__":
    main()
