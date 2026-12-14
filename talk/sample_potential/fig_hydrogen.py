"""United-atom against explicit hydrogens: image error over the shot noise of one tilt, against resolution.

Reads the exit waves written by forward/scripts/hydrogen_study.py (cell1000 scene cut about the mid-plane, water
alone and proteins and RNA alone, multislice at 300 kV, 4096^2 pixels of 0.244 A, 2.5 A slices, 25 and 100 nm).
Each exit wave is imaged on the CPU with the forward optics (icefwd.optics.Optics: 3 um underfocus at the lamella
mid-plane, Cs 2.7 mm, 10 mrad aperture, coherent), as icefwd.ladder.images does for rung 4. The error is the PSD of
the difference of the two contrast images (I / <I> - 1), on the rings of forward/scripts/analyze_ladder.py.
The shot noise of one tilt is 1 / (D <I_zl>) with D = 3 e/A^2 and the mean zero-loss intensity of the full
lamella at that thickness (mean_I5 in runs/cell1000s_rowc/analysis.npz), as on the Tradeoffs grid.
Curves are cached in $ICECORE_DATA/talk/sample_potential/hydrogen_shot_curves.npz. CPU only.
The right panel is the GPU time per slice of forward/scripts/h_cost.py (runs/h_cost/h_cost_t1000.json): rung 4 of
one 100 nm lamella of the cell, 4096^2, explicit hydrogens against united atoms, on the Mac (M3 Max) GPU.
"""
from __future__ import annotations

import json
import math

import numpy as np

import common as C
from icefwd import metrics as M
from icefwd import physics as ph
from icefwd.optics import Optics

SAMPLES = (("water", "Water", C.BLUE), ("macromolecules", "Proteins and RNA", C.ORANGE))
THICK = (250, 1000)        # A


def image(psi, t, dx, optics):
    n = psi.shape[0]
    f = np.fft.fftfreq(n, d=dx)
    q2 = f[:, None] ** 2 + f[None, :] ** 2
    q = np.sqrt(q2)
    lam = ph.wavelength(optics.energy_ev)
    back = np.exp(-1j * math.pi * lam * q2 * (-t / 2.0))           # exit plane back to the mid-plane
    H = optics.transfer(q, 1.0 / (n * dx))
    return np.abs(np.fft.ifft2(np.fft.fft2(psi) * back * H)) ** 2


def curves():
    cache = C.CACHE / "hydrogen_shot_curves.npz"
    if cache.exists():
        return dict(np.load(cache))
    A = np.load(C.FORWARD_RUNS / C.SHOT_REF / "analysis.npz")
    optics = Optics()
    out = {}
    for sample, _, _ in SAMPLES:
        for t in THICK:
            d = np.load(C.FORWARD_RUNS / "hydrogen_study" / f"{sample}_t{t}.npz")
            info = json.loads(str(d["info"]))
            n, dx = d["ex"].shape[0], info["dx"]
            idx, qc, _ = M.ring_bins(n, dx, nbins=200, q_max=min(0.5 / dx, 1.2 * optics.q_aperture))
            c = {k: M.contrast(image(d[k].astype(np.complex128), t, dx, optics)) for k in ("ex", "ua")}
            shot = M.shot_noise_psd(C.DOSE, float(A[f"mean_I5_{t}"]))
            out[f"{sample}_{t}"] = M.radial_psd(c["ua"] - c["ex"], dx, idx, nb=len(qc)) / shot
            out[f"{sample}_{t}_signal"] = M.radial_psd(c["ex"], dx, idx, nb=len(qc)) / shot
            out["q"] = qc
            print(sample, t, "shot", round(shot, 4),
                  {b: float(M.band_mean(out[f"{sample}_{t}"], qc, *r)) for b, r in C.BANDS.items()})
    C.CACHE.mkdir(parents=True, exist_ok=True)
    np.savez(cache, **out)
    return out


def summary(c):
    q = c["q"]
    return {f"{s}_{t // 10}nm": {b: float(M.band_mean(c[f"{s}_{t}"], q, *r)) for b, r in C.BANDS.items()}
            for s, _, _ in SAMPLES for t in THICK}


def main():
    C.apply()
    c = curves()
    S = summary(c)
    (C.SLIDES / "hydrogen_summary.json").write_text(json.dumps(S, indent=1))
    print(json.dumps(S, indent=1))
    bands = list(C.BANDS)
    x = np.arange(len(bands))
    fig, (ax, bx) = C.plt.subplots(1, 2, figsize=(9.6, 4.7), gridspec_kw=dict(width_ratios=[2.0, 1.7], wspace=0.42))
    ax.axhspan(C.PASS, 10, color="#f3f3f3", zorder=0, lw=0)
    ax.axhline(C.PASS, color=C.INK, lw=1.6, zorder=2)
    ax.text(-0.3, C.PASS * 1.3, "pass line: 10% of the shot noise", fontsize=14, color=C.INK, va="bottom")
    for sample, label, col in SAMPLES:
        for t, mk, fill in ((1000, "-o", col), (250, "--o", "white")):
            y = [S[f"{sample}_{t // 10}nm"][b] for b in bands]
            ax.plot(x, y, mk, color=col, mfc=fill, mec=col, mew=2.2, ms=9, lw=2.4 if t == 1000 else 1.8, zorder=3,
                    label=f"{label}, {t // 10} nm")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{b}\n{C.BAND_NAME[b].replace(' and ', ',\n')}" for b in bands], linespacing=1.15)
    ax.tick_params(axis="x", colors=C.INK, labelsize=14)
    ax.set_yscale("log")
    ax.set_xlim(-0.5, len(bands) - 1 + 0.4)
    ax.set_ylim(3e-6, 1)
    ax.legend(loc="lower right", fontsize=12, handlelength=1.8, borderaxespad=0.2, labelspacing=0.3,
              framealpha=0.9, edgecolor="none")
    ax.grid(axis="x", visible=False)
    ax.spines["bottom"].set_visible(False)
    ax.tick_params(axis="x", length=0)
    ax.set_ylabel("Error / shot noise of one tilt")
    ax.set_title("Error of united atoms", fontsize=17)
    cost_panel(bx)
    C.save(fig, "fig_hydrogen.png")


STAGES = (("potential", "potential", "#555555"), ("transmission", "transmission", "#9a9a9a"),
          ("propagation", "propagation", "#d0d0d0"))


def cost_panel(bx):
    """GPU time per slice, explicit hydrogens against united atoms, stacked by stage."""
    h = json.loads((C.FORWARD_RUNS / "h_cost" / "h_cost_t1000.json").read_text())
    rows = {r["mode"]: r for r in h["rows"]}
    order = (("explicit", "explicit H"), ("united atom", "united atom"))
    for k, (mode, name) in enumerate(order):
        i = 1.7 * k
        r = rows[mode]
        y0 = 0.0
        for key, label, col in STAGES:
            v = 1e3 * r["per_slice_s"][key]
            bx.bar(i, v, bottom=y0, width=0.85, color=col, edgecolor="white", lw=1.0, zorder=3)
            if k == 1:
                bx.text(i + 0.52, y0 + v / 2, label, fontsize=13, color=C.INK2, va="center")
            y0 += v
        bx.text(i, y0 + 2, f"{y0:.0f} ms", ha="center", va="bottom", fontsize=14, color=C.INK)
        bx.text(i, -4, name, ha="center", va="top", fontsize=13, color=C.INK)
        bx.text(i, 4, f"{r['atoms_per_slice'] / 1e3:.0f}k\natoms", ha="center", va="bottom",
                fontsize=12, color="white", linespacing=1.1)
    bx.set_xlim(-0.6, 4.25)
    bx.set_ylim(0, 100)
    bx.set_xticks([])
    bx.spines["bottom"].set_visible(False)
    bx.grid(axis="x", visible=False)
    bx.set_ylabel("GPU time per slice (ms)")
    bx.set_title("Compute", fontsize=17)
    print("cost per slice (ms):", {m: round(1e3 * sum(rows[m]["per_slice_s"][k] for k, _, _ in STAGES), 1)
                                   for m, _ in order})


if __name__ == "__main__":
    main()
