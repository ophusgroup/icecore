"""Slide figure: error of precomputed stamps against multislice through the same molecule.

    python fig_stamp.py

A molecule of thickness t along the beam is split into K slabs; each slab becomes one transmission
(stamp) at its potential-weighted depth. x: stamp thickness t/K. y: error power of the image in the
molecule's window over the counting noise of one tilt (3 e/A^2, 100 nm lamella), band means near 4 A
(solid) and near 20 A (dashed). Right axis: N_max = 1/y, the number of particles we can average before the
error shows (deck CONVENTIONS.md); the dashed line marks N_max = 1e4, the 4 A threshold of the Tradeoffs grid.
Inputs: $ICECORE_DATA/talk/protein/box_*_errors.npz from analyze_box.py (--t 1000).
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np

import common as C
import style as S

FILES = {"20S": "box_proteasome_20S_n1024_L256_stamps_errors.npz",
         "ribosome": "box_ribosome_80S_n1024_L512_errors.npz"}
NAMES = {"20S": "20S proteasome", "ribosome": "Ribosome"}


def load(f):
    d = np.load(C.OUT / f)
    info = json.loads(str(d["info"]))
    thick = info["z1"] - info["z0"]
    Ks = sorted(int(k[len("band4A_stamp"):]) for k in d.files if k.startswith("band4A_stamp"))
    x = np.array([thick / K / 10 for K in Ks])                       # nm
    b4 = np.array([float(d[f"band4A_stamp{K}"]) for K in Ks])
    b20 = np.array([float(d[f"band20A_stamp{K}"]) for K in Ks])
    return Ks, x, b4, b20, thick, float(d["P_count"])


def main():
    S.apply()
    fig, ax = plt.subplots(figsize=(6.2, 4.45))
    summary = {}
    for key, f in FILES.items():
        Ks, x, b4, b20, thick, Pc = load(f)
        c = S.COLOR[key]
        ax.loglog(x, b4, "-o", color=c, ms=6, label=f"{NAMES[key]}, 4 Å")
        ax.loglog(x, b20, "--o", color=c, ms=5, mfc="white", label=f"{NAMES[key]}, 20 Å")
        off, ha, va = ((0, 9), "center", "bottom") if key == "ribosome" else ((9, 0), "left", "center")
        ax.annotate("1 stamp", (x[0], b4[0]), xytext=off, textcoords="offset points", ha=ha, va=va,
                    fontsize=13, color=c)
        ok = [K for K, v in zip(Ks, b4) if v < 1 / C.N_AVG]
        summary[key] = dict(thickness_nm=thick / 10, K_needed_4A=min(ok) if ok else None,
                            band4A=dict(zip(Ks, b4.tolist())), band20A=dict(zip(Ks, b20.tolist())))
    ax.axhline(1 / C.N_AVG, color=S.INK, lw=1.6, ls=(0, (4, 3)))
    ax.text(1.05, 1.5 / C.N_AVG, r"$N_\mathrm{max} = 10^4$", fontsize=14, color=S.INK, va="bottom")
    ax.text(1.05, 1.6e-3, "3 µm underfocus", fontsize=13, color=S.INK2, va="center")   # at the molecule centre
    ax.set_xlim(1.0, 40)
    ax.set_ylim(1e-7, 3e-3)
    ax.set_xticks([1, 2, 5, 10, 20])
    ax.set_xticklabels(["1", "2", "5", "10", "20"])
    ax.set_xlabel("Stamp thickness along the beam (nm)")
    ax.set_ylabel("Error power / noise of one tilt")
    ax.legend(loc="lower right", fontsize=13, handlelength=2.2, labelspacing=0.25, borderaxespad=0.2)
    S.nmax_axis(ax)
    S.save(fig, "fig_stamp.png")
    print(json.dumps(summary, indent=1))
    (C.OUT / "stamp_summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
