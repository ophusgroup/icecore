"""Backup figure: phase error of each coherent aberration against resolution, with the noise limits.

    python fig_aberrations.py

Curves are analytic (common.py parameters). The horizontal limits convert the noise session's adequacy rule
into a phase error: for a small phase error delta the band-mean error power is delta^2 times the signal,
so P_err < P_count needs delta < sqrt(P_count / P_sig) and P_err < P_count / N needs delta < sqrt(P_count /
(N P_sig)), with P_sig / P_count taken from the cell1000 images (effects.py) at 200 nm.
Output: beam_detection/fig_aberrations.png
"""
from __future__ import annotations

import json
import math

import numpy as np

import common as cm


def main():
    plt = cm.apply_style()
    r = json.loads((cm.CACHE / "effects" / "effects_t2000.json").read_text())
    snr20 = r["P_sig"]["20A"] / r["P_count"]
    snr4 = r["P_sig"]["4A"] / r["P_count"]
    lim_tomo = math.sqrt(1 / snr20)
    lim_avg = math.sqrt(1 / (cm.NMAX_MULTISLICE["2000"] * snr4))   # N_max = P_count / (delta^2 P_sig)
    d = np.geomspace(2.5, 60, 400)          # resolution in A
    q = 1 / d
    lam = cm.LAM
    curves = [
        ("Spherical aberration, 2.7 mm", np.pi / 2 * cm.CS * lam ** 3 * q ** 4, cm.INK),
        ("Astigmatism, 50 nm", np.pi * lam * q ** 2 * cm.ASTIG_A / 2, cm.BLUE),
        ("Defocus error, 50 nm", np.pi * lam * q ** 2 * 500.0, cm.GREEN),
        ("Beam tilt, 0.2 mrad", 2 * np.pi * cm.CS * lam ** 2 * cm.BEAM_TILT_MRAD * 1e-3 * q ** 3, cm.ORANGE),
    ]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    for lo, hi in cm.BANDS.values():
        ax.axvspan(1 / hi, 1 / lo, color="#f1f1f1", zorder=0, lw=0)
    for name, y, c in curves:
        ax.plot(d, y, color=c, label=name)
    ax.axhline(lim_tomo, color=cm.GREY, lw=1.6, ls="--")
    ax.axhline(lim_avg, color=cm.GREY, lw=1.6, ls="--")
    ax.text(57, lim_tomo * 1.2, "counting noise of one tilt at 20 Å", ha="left", va="bottom", color=cm.INK2, fontsize=14)
    ax.text(2.6, lim_avg / 1.2, "$N_{\\rm max}$ of multislice at 4 Å", ha="right", va="top", color=cm.INK2,
            fontsize=14)
    ax.text(4.0, 25, "4 Å", ha="center", color=cm.INK2, fontsize=14)
    ax.text(20, 25, "20 Å", ha="center", color=cm.INK2, fontsize=14)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(60, 2.5)
    ax.set_ylim(1e-5, 100)
    ax.set_xticks([50, 20, 10, 5, 4, 3])
    ax.set_xticklabels(["50", "20", "10", "5", "4", "3"])
    ax.set_xlabel("Resolution (Å)")
    ax.set_ylabel("Phase error (rad)")
    ax.text(57, 8, "200 nm lamella, 3 µm underfocus", ha="left", va="center", color=cm.INK2, fontsize=14)
    ax.legend(loc="lower right", fontsize=13.5, handlelength=1.4, borderaxespad=0.2)
    ax.grid(True, which="minor", color="#f4f4f4", lw=0.5)
    cm.save(fig, "fig_aberrations.png")
    print(f"limits: one tilt {lim_tomo:.3g} rad (P_sig/P_count {snr20:.3g} at 20 A); "
          f"multislice N_max {lim_avg:.3g} rad (P_sig/P_count {snr4:.3g} at 4 A)")


if __name__ == "__main__":
    main()
