"""Where atom-level motion and an image-level envelope differ, for one tilt (closed form, differ.py).

    python fig_differ.py --water-rate S --tilt-mrad T [T2 ...] [--thickness 1000] [--frames 8] [--dose 3]

Curves against resolution for one tilt of 3 e/A^2 in 8 frames, aligned with one rigid shift per frame:
* the Grant and Grigorieff envelope, which the atom-level damage model reproduces on average by construction;
* the extra blur of a feature at a face of the lamella (t/2 from the mid-plane) when the plate tilts by T,
  growing linearly over the tilt;
* the solvent noise power of the frame sum relative to a static solvent, for water stepping S A^2 per e/A^2.
Writes motion/fig_differ.png.
"""
from __future__ import annotations

import argparse
import math

import numpy as np

import common as C
from differ import bend_amp, water_R
from motion_model import critical_exposure, frame_doses

import matplotlib.pyplot as plt  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--water-rate", type=float, required=True)
    ap.add_argument("--tilt-mrad", type=float, nargs="+", required=True)
    ap.add_argument("--thickness", type=float, default=1000.0)
    ap.add_argument("--frames", type=int, default=8)
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--dose-before", type=float, default=0.0)
    args = ap.parse_args()
    C.apply()
    doses = frame_doses(args.dose, args.frames, args.dose_before)
    res = np.linspace(2.5, 40, 400)
    q = 1 / res
    env = np.array([np.mean([math.exp(-N / (2 * critical_exposure(k))) for N in doses]) for k in q])
    fig, ax = plt.subplots(figsize=(7.4, 4.6))
    ax.axvspan(16, 25, color=C.GRID, alpha=0.8, lw=0)
    ax.axvspan(3.2, 5, color=C.GRID, alpha=0.8, lw=0)
    ax.plot(res, env, color=C.INK, label="Damage envelope")
    for T, ls in zip(args.tilt_mrad, ("-", "--", ":")):
        b = np.array([abs(bend_amp(k, args.thickness / 2, T * 1e-3)) for k in q])
        ax.plot(res, b, color=C.ORANGE, ls=ls, label=f"Tilt {T:g} mrad, at a face")
    R = np.array([water_R(k, args.water_rate, doses) for k in q])
    ax.plot(res, R, color=C.BLUE, label="Solvent noise, frame sum")
    ax.set_xscale("log")
    ax.set_xlim(40, 2.5)
    ax.set_xticks([40, 20, 10, 5, 4, 2.5])
    ax.set_xticklabels(["40", "20", "10", "5", "4", "2.5"])
    ax.minorticks_off()
    ax.set_ylim(0, 1.05)
    ax.set_xlabel("Resolution (Å)")
    ax.set_ylabel("Fraction kept")
    ax.legend(loc="lower left", fontsize=14)
    C.save(fig, "fig_differ.png")


if __name__ == "__main__":
    main()
