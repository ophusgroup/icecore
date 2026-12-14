"""United-atom against explicit hydrogens: error power over signal power against spatial frequency.

Reads the exit waves written by forward/scripts/hydrogen_study.py (cell1000 scene, multislice at 300 kV,
4096^2 pixels of 0.244 A, 2.5 A slices), computes the same ratio as that script, and plots it for the slide.
Signal is the exit-wave power of each sample alone; for water that is its own solvent noise.
Curves are cached in $ICECORE_DATA/talk/sample_potential/hydrogen_curves.npz.
"""
from __future__ import annotations

import json

import numpy as np

import common as C
from icefwd import metrics as M

SAMPLES = (("water", "Water", C.BLUE), ("macromolecules", "Proteins and RNA", C.ORANGE))
THICK = (250, 1000)


def curves():
    cache = C.CACHE / "hydrogen_curves.npz"
    if cache.exists():
        return dict(np.load(cache))
    out = {}
    for sample, _, _ in SAMPLES:
        for t in THICK:
            d = np.load(C.FORWARD_RUNS / "hydrogen_study" / f"{sample}_t{t}.npz")
            info = json.loads(str(d["info"]))
            ex, ua = d["ex"], d["ua"]
            n, dx = ex.shape[0], info["dx"]
            idx, qc, _ = M.ring_bins(n, dx, nbins=300, q_max=0.5)
            nb = len(qc)
            out[f"{sample}_{t}"] = M.radial_psd(ua - ex, dx, idx, nb) / M.radial_psd(ex - ex.mean(), dx, idx, nb)
            out["q"] = qc
            print(sample, t, {r: float(np.interp(1 / r, qc, out[f"{sample}_{t}"])) for r in (20, 8, 4)})
    C.CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(cache, **out)
    return out


def main():
    C.apply()
    c = curves()
    q = c["q"]
    fig, ax = C.plt.subplots(figsize=(6.6, 4.7))
    for r in (20, 8, 4):
        ax.axvline(1 / r, color=C.AXIS, lw=1.5, zorder=0)
        ax.text(1 / r, 1.02, f"{r} Å", transform=ax.get_xaxis_transform(), ha="center", va="bottom",
                fontsize=16, color=C.INK2)
    for sample, label, col in SAMPLES:
        ax.plot(q, 100 * c[f"{sample}_250"], "-", color=col, label=label)
        ax.plot(q, 100 * c[f"{sample}_1000"], "--", color=col, lw=2.0)
    ax.set_yscale("log")
    ax.set_xlim(0, 0.5)
    ax.set_ylim(1e-4, 20)
    ax.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1, 10])
    ax.set_yticklabels(["0.0001%", "0.001%", "0.01%", "0.1%", "1%", "10%"])
    ax.set_xlabel("Spatial frequency (1/Å)")
    ax.set_ylabel("Error power / signal power")
    ax.legend(loc="lower right", handlelength=1.6)
    ax.text(0.49, 4e-3, "solid 25 nm, dashed 100 nm", ha="right", va="bottom", fontsize=13, color=C.INK2)
    C.save(fig, "fig_hydrogen.png")


if __name__ == "__main__":
    main()
