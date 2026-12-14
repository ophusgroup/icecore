"""Slide figure: error of precomputed stamps against multislice through the same molecule, 200 beam directions.

    python fig_stamp.py

A stamp is the projected potential of a molecule, or of one slab of it, computed once and applied as one
phase grating. A molecule is split into K slabs along the beam; each slab becomes one stamp at its
potential-weighted depth, with free-space propagation between stamps. x: number of stamps K.
y: error power of the image in the molecule's window over the shot noise power of one tilt (3 e/A^2, 100 nm
lamella), mean over the 3 A band (2.4 to 3.75 A), which sets the stamp count; the 20 and 7 A bands go to the
summary. Line: median over 200 beam directions (orient_sweep.py on mallard); shading: all 200 directions.
The error is the same in every copy, so for an average of N particles the pass line is 10% / N
(CONVENTIONS.md); lines for N = 100 and 10,000.
Inputs: $ICECORE_DATA/talk/protein/[mallard/]orient_*.npz from orient_sweep.py, and box_*_errors.npz from
analyze_box.py (--t 1000) for the scene orientation (kept in the summary as the record), including the ribosome
at 0.25 A pixels (mallard/box_ribosome_80S_n2048_L512_px025_errors.npz) when present.
Writes stamp_summary.json: per molecule, the scene-orientation band values and stamps needed (K_<band>_N<N>),
and over the directions the stamps needed (orient.K_<band>_N<N>: min, median, max, counts).
"""
from __future__ import annotations

import json

import matplotlib.pyplot as plt
import numpy as np

import common as C
import style as S

FILES = {"20S": "box_proteasome_20S_n1024_L256_stamps_errors.npz",
         "ribosome": "box_ribosome_80S_n1024_L512_errors.npz"}
ORIENT = {"20S": "orient_proteasome_20S_n1024_L256.npz",
          "ribosome": "orient_ribosome_80S_n1024_L512.npz"}
PX025 = {"ribosome": "box_ribosome_80S_n2048_L512_px025_errors.npz"}
NAMES = {"20S": "20S proteasome", "ribosome": "Ribosome"}
NS = (1, 100, 10000)


def find(f, sub=""):
    for p in (C.OUT / sub / f, C.OUT / "mallard" / f):
        if p.exists():
            return p
    raise FileNotFoundError(f)


def load_box(f, sub=""):
    d = np.load(find(f, sub))
    info = json.loads(str(d["info"]))
    thick = info["z1"] - info["z0"]
    Ks = sorted(int(k[len("band3A_stamp"):]) for k in d.files if k.startswith("band3A_stamp"))
    bands = {b: np.array([float(d[f"band{b}_stamp{K}"]) for K in Ks]) for b in C.BANDS}
    return Ks, bands, thick, info["dx"], info.get("bonding", "none")


def needed(Ks, vals, N):
    ok = [K for K, v in zip(Ks, vals) if v < C.PASS / N]
    return min(ok) if ok else None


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
    for key, f in FILES.items():
        # scene orientation (box study): the record
        Ks, bands, thick, dx, bond = load_box(f)
        s = dict(thickness_nm=thick / 10, stamps=Ks, dx=dx, bonding=bond)
        for b in C.BANDS:
            s[f"band{b}"] = dict(zip(Ks, bands[b].tolist()))
            for N in NS:
                s[f"K_{b}_N{N}"] = needed(Ks, bands[b], N)
        if key in PX025:
            try:
                Kp, bp, _, dxp, bondp = load_box(PX025[key])
                # compare with the 0.5 A box of the same bonding mode (isolated-atom copies in isolated_atoms/)
                ref = bands if bondp == bond else load_box(f, "isolated_atoms" if bondp == "none" else "")[1]
                s["px025"] = dict(dx=dxp, stamps=Kp, bonding=bondp,
                                  **{f"band{b}": dict(zip(Kp, bp[b].tolist())) for b in C.BANDS},
                                  **{f"ratio{b}": dict(zip(Kp, (bp[b] / ref[b][[Ks.index(K) for K in Kp]]).tolist()))
                                     for b in C.BANDS},
                                  **{f"K_{b}_N{N}": needed(Kp, bp[b], N) for b in C.BANDS for N in NS})
            except FileNotFoundError:
                pass
        # 200 beam directions (orient_sweep.py)
        d = np.load(find(ORIENT[key]))
        Ko = [int(K) for K in d["stamps"]]
        th = d["thick"] / 10
        o = dict(n=int(len(th)), bonding="none", dx=float(json.loads(find(ORIENT[key]).with_suffix(".json").read_text())["dx"]),
                 thickness_nm=dict(min=float(th.min()), median=float(np.median(th)), max=float(th.max())), stamps=Ko)
        for b in C.BANDS:
            a = d[f"band{b}"]
            o[f"band{b}"] = dict(median=dict(zip(Ko, np.median(a, 0).tolist())), max=dict(zip(Ko, a.max(0).tolist())),
                                 min=dict(zip(Ko, a.min(0).tolist())))
            for N in NS:
                k = np.array([needed(Ko, row, N) or 999 for row in a])
                u, c = np.unique(k, return_counts=True)
                o[f"K_{b}_N{N}"] = dict(min=int(k.min()), median=float(np.median(k)), max=int(k.max()),
                                        counts={str(int(x)): int(y) for x, y in zip(u, c)})
        s["orient"] = o
        summary[key] = s
        a, c = d["band3A"], S.COLOR[key]
        ax.fill_between(Ko, a.min(0), a.max(0), color=c, alpha=0.25, lw=0, zorder=2)
        ax.loglog(Ko, np.median(a, 0), "-o", color=c, ms=6, lw=2.4, zorder=3,
                  label=f"{NAMES[key]}, {th.min():g} to {th.max():g} nm thick")
    ax.text(float(np.sqrt(0.85 * 38)), np.sqrt(C.PASS * 3.0), "fails for one tilt", fontsize=13, ha="center",
            va="center", color=S.INK)                                      # label the grey band (rule 15)
    ax.set_xlim(0.85, 38)
    ax.set_ylim(3e-7, 3.0)
    ax.set_xticks([1, 2, 4, 8, 16, 32])
    ax.set_xticklabels(["1", "2", "4", "8", "16", "32"])
    ax.minorticks_off()
    ax.set_xlabel("Stamps per molecule along the beam")
    ax.set_ylabel("Error / shot noise of one tilt")
    ax.set_title("One molecule, 3 Å band, same in every copy", fontsize=15, pad=8)
    ax.grid(visible=False)
    yc = (np.log10(C.PASS) + np.log10(C.PASS / 100)) / 2                     # between the 10% and 1/100 lines
    lo, hi = np.log10(ax.get_ylim())
    ax.legend(loc="center", bbox_to_anchor=(0.5, (yc - lo) / (hi - lo)), fontsize=12, handlelength=1.8,
              labelspacing=0.25, frameon=False, title="Median and range of 200 beam directions", title_fontsize=12)
    S.save(fig, "fig_stamp.png")
    print(json.dumps({k: {kk: v for kk, v in s["orient"].items() if kk.startswith("K_") or kk == "thickness_nm"}
                      for k, s in summary.items()}, indent=1))
    (C.OUT / "stamp_summary.json").write_text(json.dumps(summary, indent=1))


if __name__ == "__main__":
    main()
