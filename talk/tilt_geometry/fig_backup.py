"""Backup figures for the tilt geometry slides.

    python fig_backup.py        # after tilt_numbers.py; numpy and matplotlib

fig_zero_loss.png   zero-loss fraction exp(-t / (L cos theta)) against tilt for 100, 200 and 400 nm lamellae, with the
                    zero-loss intensity of the cell1000 rung 5 images (10 mrad aperture) as points: the 2t lamella
                    is the t lamella at 60 deg.
fig_defocus.png     error / shot noise of one tilt of a twin that uses one defocus per tilt (the value on the tilt axis)
                    across an 800 nm field, 200 nm lamella, in the 20, 7 and 3 A bands, with the 10% pass line.
Output: Talks/2026_CZI_cryoET/tilt_geometry/
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = Path(__file__).resolve().parent
OUT = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET/tilt_geometry"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#b0b0b0"
BAND_COLOR = {"20A": "#b6d5f8", "7A": "#6aaaf0", "3A": "#257de0"}      # blue ramp of physics_ladder and motion
BAND_EDGE = {"20A": "#8fbdf2", "7A": "#6aaaf0", "3A": "#257de0"}
BAND_LABEL = {"20A": "20 Å", "7A": "7 Å", "3A": "3 Å"}
PASS = 0.1

plt.rcParams.update({
    "figure.facecolor": "white", "axes.facecolor": "white", "savefig.facecolor": "white",
    "font.family": "Arial", "font.size": 17, "axes.labelsize": 18,
    "xtick.labelsize": 15, "ytick.labelsize": 15, "legend.fontsize": 15,
    "text.color": INK, "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.edgecolor": AXIS, "axes.linewidth": 1.2, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "lines.linewidth": 2.8, "legend.frameon": False,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
})


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / name, dpi=200, bbox_inches="tight", pad_inches=0.08)
    plt.close(fig)
    print("wrote", OUT / name)


def zero_loss(n):
    L = n["L_A"] / 10
    th = np.linspace(0, 60, 241)
    fig, ax = plt.subplots(figsize=(6.3, 4.2))
    styles = {100: ":", 200: "-", 400: "--"}
    meas = {float(k): v for k, v in n["zero_loss_measured"].items()}
    for t, ls in styles.items():
        y = np.exp(-t / (L * np.cos(np.radians(th))))
        ax.plot(th, y, color=INK, ls=ls, lw=2.6 if ls == "-" else 2.2)
        ax.text(61, y[-1], f"{t} nm", color=INK, fontsize=15, va="center", ha="left")
        for a, tt in ((0, t), (60, 2 * t)):
            if tt in meas:
                ax.plot(a, meas[tt], "o", ms=9, mfc="white", mec="#257de0", mew=2.2, zorder=5)
    ax.plot([], [], "o", ms=9, mfc="white", mec="#257de0", mew=2.2, label="Simulated images: $t$ at 0°, 2$t$ at 60°")
    ax.legend(loc="lower left", handletextpad=0.3, borderaxespad=0.2)
    ax.set_yscale("log")
    ax.set_ylim(0.04, 1.0)
    ax.set_yticks([0.05, 0.1, 0.2, 0.5, 1.0])
    ax.set_yticklabels(["0.05", "0.1", "0.2", "0.5", "1"])
    ax.set_xlim(0, 60)
    ax.set_xticks([0, 15, 30, 45, 60])
    ax.set_xlabel(r"Tilt angle $\theta$ (°)")
    ax.set_ylabel("Zero-loss fraction")
    ax.set_title(r"$\exp(-t\,/\,L \cos\theta)$,  " + f"$L$ = {L:.0f} nm", fontsize=17, color=INK, pad=10)
    save(fig, "fig_zero_loss.png")


def defocus(n):
    g = n["gradient_200nm_800nm_field"]
    th = np.array(g["tilts"])
    fig, ax = plt.subplots(figsize=(6.3, 4.2))
    cross = {}
    for b in ("20A", "7A", "3A"):
        y = np.array(g["per_tilt"][b])
        m = th >= 1
        ax.plot(th[m], y[m], color=BAND_COLOR[b], lw=3.0, zorder=3)
        i = np.argmax(y > PASS)
        cross[b] = float(np.interp(np.log(PASS), np.log(y[i - 1:i + 1]), th[i - 1:i + 1]))
    ax.axhline(PASS, color=INK2, lw=1.6, ls="--", zorder=2)
    ax.text(59.5, PASS * 0.78, "10% of shot noise", color=INK2, fontsize=14, ha="right", va="top")
    # direct labels on the curves
    ax.text(47, 0.19, BAND_LABEL["20A"], color="#5a9ee8", fontsize=16, ha="left", va="center")
    ax.text(18, 0.2, BAND_LABEL["7A"], color=BAND_COLOR["7A"], fontsize=16, ha="left", va="center")
    ax.text(9, 1.75, BAND_LABEL["3A"], color=BAND_COLOR["3A"], fontsize=16, ha="left", va="center")
    ax.set_yscale("log")
    ax.set_ylim(1e-3, 3)
    ax.set_yticks([1e-3, 1e-2, 0.1, 1])
    ax.set_yticklabels(["0.001", "0.01", "0.1", "1"])
    ax.set_xlim(0, 60)
    ax.set_xticks([0, 15, 30, 45, 60])
    ax.set_xlabel(r"Tilt angle $\theta$ (°)")
    ax.set_ylabel("Error / shot noise of one tilt")
    ax.set_title("One defocus per tilt, 800 nm field, 200 nm", fontsize=17, color=INK, pad=10)
    save(fig, "fig_defocus.png")
    return cross


def main():
    n = json.loads((HERE / "numbers.json").read_text())
    zero_loss(n)
    cross = defocus(n)
    n["gradient_200nm_800nm_field"]["pass_angle_deg"] = cross
    (HERE / "numbers.json").write_text(json.dumps(n, indent=1))
    print("one defocus per tilt passes 10% below (deg):", {b: round(v, 1) for b, v in cross.items()})


if __name__ == "__main__":
    main()
