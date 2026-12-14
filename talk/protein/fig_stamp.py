"""Slide figure: error of precomputed stamps against multislice through the same molecule.

    python fig_stamp.py

A stamp is the projected potential of a molecule, or of one slab of it, computed once and applied as one
phase grating. A molecule of thickness t along the beam is split into K slabs; each slab becomes one stamp at
its potential-weighted depth, with free-space propagation between stamps. x: stamp thickness t/K.
y: error power of the image in the molecule's window over the shot noise power of one tilt (3 e/A^2, 100 nm
lamella), mean over the 3 A band (2.4 to 3.75 A), which sets the stamp count; the 20 and 7 A bands go to the summary. The error is the same in every copy,
so for an average of N particles the pass line is 10% / N (CONVENTIONS.md); lines for N = 100 and 10,000.
Inputs: $ICECORE_DATA/talk/protein/box_*_errors.npz from analyze_box.py (--t 1000).
Writes stamp_summary.json: the largest stamp thickness and the stamps needed for each pass line and band.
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
NS = (1, 100, 10000)


def load(f):
    d = np.load(C.OUT / f)
    info = json.loads(str(d["info"]))
    thick = info["z1"] - info["z0"]
    Ks = sorted(int(k[len("band3A_stamp"):]) for k in d.files if k.startswith("band3A_stamp"))
    x = np.array([thick / K / 10 for K in Ks])                       # nm
    bands = {b: np.array([float(d[f"band{b}_stamp{K}"]) for K in Ks]) for b in C.BANDS}
    return Ks, x, bands, thick


def main():
    S.apply()
    fig, ax = plt.subplots(figsize=(5.1, 4.45))
    summary = {}
    ax.axhspan(C.PASS, 10, color=S.BAND, lw=0, zorder=0)
    ax.axhline(C.PASS, color=S.INK, lw=1.8, zorder=1)
    for N in NS[1:]:
        ax.axhline(C.PASS / N, color=S.INK, lw=1.4, ls=(0, (2, 2)), zorder=1)
    for yv, txt in ((C.PASS, "one tilt: 10%"), (C.PASS / 1e2, "average of 100"), (C.PASS / 1e4, "average of 10,000")):
        ax.text(1.03, yv, txt, fontsize=13, ha="left", va="center", color=S.INK, transform=ax.get_yaxis_transform())
    ends = []
    for key, f in FILES.items():
        Ks, x, bands, thick = load(f)
        c = S.COLOR[key]
        ax.loglog(x, bands["3A"], "-o", color=c, ms=6, lw=2.4, zorder=3,
                  label=f"{NAMES[key]}, {thick / 10:.0f} nm")
        ends.append(x[0])
        s = dict(thickness_nm=thick / 10, stamps=Ks)
        for b in C.BANDS:
            s[f"band{b}"] = dict(zip(Ks, bands[b].tolist()))
            for N in NS:
                ok = [K for K, v in zip(Ks, bands[b]) if v < C.PASS / N]
                s[f"K_{b}_N{N}"] = min(ok) if ok else None
        summary[key] = s
    ax.text(float(np.sqrt(np.prod(ends))), 2.2e-3, "1 stamp", fontsize=13, ha="center", va="bottom", color=S.INK)
    ax.set_xlim(1.0, 40)
    ax.set_ylim(3e-7, 3.0)
    ax.set_xticks([1, 2, 5, 10, 20])
    ax.set_xticklabels(["1", "2", "5", "10", "20"])
    ax.set_xlabel("Stamp thickness along the beam (nm)")
    ax.set_ylabel("Error / shot noise of one tilt")
    ax.set_title("One molecule, 3 Å band, same in every copy", fontsize=15, pad=8)
    ax.grid(visible=False)
    ax.legend(loc="lower right", fontsize=12, handlelength=1.8, labelspacing=0.25, borderaxespad=0.3, frameon=False)
    S.save(fig, "fig_stamp.png")
    print(json.dumps({k: {kk: v for kk, v in s.items() if kk.startswith("K_") or kk == "thickness_nm"}
                      for k, s in summary.items()}, indent=1))
    (C.OUT / "stamp_summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
