"""United-atom against explicit hydrogens: image error over the shot noise of one tilt, against resolution.

Reads the exit waves written by forward/scripts/hydrogen_study.py (cell1000 scene cut about the mid-plane, water
alone and proteins and RNA alone, multislice at 300 kV, 4096^2 pixels of 0.244 A, 2.5 A slices, 25 and 100 nm).
Each exit wave is imaged on the CPU with the forward optics (icefwd.optics.Optics: 3 um underfocus at the lamella
mid-plane, Cs 2.7 mm, 10 mrad aperture, coherent), as icefwd.ladder.images does for rung 4. The error is the PSD of
the difference of the two contrast images (I / <I> - 1), on the rings of forward/scripts/analyze_ladder.py.
The shot noise of one tilt is 1 / (D <I_zl>) with D = 3 e/A^2 and the mean zero-loss intensity of the full
lamella at that thickness (mean_I5 in analysis.npz), as on the Tradeoffs grid.
Uses the bonding-corrected rerun (runs/hydrogen_study_mip, ICEFWD_BONDING=all, L40S) and the zero-loss mean of
its reference cell1000mip_rowc. Curves are cached in $ICECORE_DATA/talk/sample_potential/hydrogen_mip_shot_curves.npz.
CPU only.
The middle panel is the GPU time per slice, explicit hydrogens against united atoms: on the Mac (M3 Max) GPU measured
by forward/scripts/h_cost.py (runs/h_cost/h_cost_t1000.json, rung 4 through 100 nm of the cell, 4096^2), and on one
L40S estimated from hydrogen_study_mip potential times plus the water session's multislice step (l40s_cost).
The right panel is the potential build of one 2.5 A water slice by three methods (potential_cost.py on the Mac GPU,
Talks/.../sample_potential/potential_cost_mps.json, 1024 A field at 0.25 A, busy machine).
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

import common as C
from icefwd import metrics as M
from icefwd import physics as ph
from icefwd.optics import Optics

SAMPLES = (("water", "Water", C.BLUE), ("macromolecules", "Proteins and RNA", C.ORANGE))
THICK = (250, 1000)        # A
RUN, REF = "hydrogen_study_mip", "cell1000mip_rowc"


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
    cache = C.CACHE / "hydrogen_mip_shot_curves.npz"
    if cache.exists():
        return dict(np.load(cache))
    A = np.load(C.FORWARD_RUNS / REF / "analysis.npz")
    optics = Optics()
    out = {}
    for sample, _, _ in SAMPLES:
        for t in THICK:
            d = np.load(C.FORWARD_RUNS / RUN / f"{sample}_t{t}.npz")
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
    fig, (ax, bx, cx) = C.plt.subplots(1, 3, figsize=(15.4, 4.5),
                                       gridspec_kw=dict(width_ratios=[2.0, 1.55, 1.35], wspace=0.5))
    ax.axhspan(C.PASS, 10, color="#f3f3f3", zorder=0, lw=0)
    ax.axhline(C.PASS, color=C.INK, lw=1.6, zorder=2)
    ax.text(-0.3, C.PASS * 1.3, "pass line: 10% of the shot noise", fontsize=14, color=C.INK, va="bottom")
    for sample, label, col in SAMPLES:
        for t, mk, fill in ((1000, "-o", col), (250, "--o", "white")):
            y = [S[f"{sample}_{t // 10}nm"][b] for b in bands]
            ax.plot(x, y, mk, color=col, mfc=fill, mec=col, mew=2.2, ms=9, lw=2.4 if t == 1000 else 1.8, zorder=3,
                    label=f"{label}, {t // 10} nm")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{b}\n{C.BAND_NAME[b].replace(', ', ',\n').replace(' ', '\n')}" for b in bands], linespacing=1.15)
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
    method_panel(cx)
    C.save(fig, "fig_hydrogen.png")


STAGES = (("potential", "potential", "#555555"), ("transmission", "transmission", "#9a9a9a"),
          ("propagation", "propagation", "#d0d0d0"))


L40S_STEP = Path.home() / "data/icecore/talk/water/time_water.json"     # water session: clean multislice step


def l40s_cost():
    """Estimate for one benchmark slice on one L40S: potential of water plus potential of proteins and RNA
    (hydrogen_study_mip, 100 nm, built separately, so the O and H channels are counted twice for explicit H),
    plus one multislice step (transmission and propagation, 4096^2) from the water session's clean timing."""
    h = json.loads((C.FORWARD_RUNS / RUN / "summary.json").read_text())
    n_sl = 1000 / 2.5
    step = json.loads(L40S_STEP.read_text())["per_slice_s"]["step"]
    out = {}
    for mode in ("ex", "ua"):
        pot = (h["water_1000"]["potential_s"][mode] + h["macromolecules_1000"]["potential_s"][mode]) / n_sl
        out[mode] = dict(potential=pot, step=step)
    return out


def cost_panel(bx):
    """GPU time per slice, explicit hydrogens against united atoms, on the Mac GPU (measured, whole cell) and on
    one L40S (estimate), stacked as potential and multislice step."""
    h = json.loads((C.FORWARD_RUNS / "h_cost" / "h_cost_t1000.json").read_text())
    rows = {r["mode"]: r for r in h["rows"]}
    mac = {m: dict(potential=rows[k]["per_slice_s"]["potential"],
                   step=rows[k]["per_slice_s"]["transmission"] + rows[k]["per_slice_s"]["propagation"],
                   atoms=rows[k]["atoms_per_slice"]) for m, k in (("ex", "explicit"), ("ua", "united atom"))}
    l40 = l40s_cost()
    bars = ((0.0, mac["ex"], "explicit\nH"), (1.0, mac["ua"], "united\natom"),
            (2.45, l40["ex"], "explicit\nH"), (3.45, l40["ua"], "united\natom"))
    for x, r, name in bars:
        y0 = 0.0
        for key, col in (("potential", "#555555"), ("step", "#b5b5b5")):
            v = 1e3 * r[key]
            bx.bar(x, v, bottom=y0, width=0.8, color=col, edgecolor="white", lw=1.0, zorder=3)
            y0 += v
        bx.text(x, y0 + 2, f"{y0:.0f} ms", ha="center", va="bottom", fontsize=14, color=C.INK)
        bx.text(x, -3, name, ha="center", va="top", fontsize=12, color=C.INK, linespacing=1.05)
    for x, txt in ((0.5, "Mac GPU"), (2.95, "L40S, estimate")):
        bx.text(x, -21, txt, ha="center", va="top", fontsize=14, color=C.INK)
    from matplotlib.patches import Patch
    bx.legend([Patch(color="#555555"), Patch(color="#b5b5b5")], ["potential", "multislice step"], loc="upper right",
              bbox_to_anchor=(1.0, 0.82), fontsize=13, handlelength=1.0, borderaxespad=0.1)
    bx.set_xlim(-0.55, 4.0)
    bx.set_ylim(0, 100)
    bx.set_xticks([])
    bx.spines["bottom"].set_visible(False)
    bx.grid(axis="x", visible=False)
    bx.set_ylabel("GPU time per slice (ms)")
    bx.set_title("Whole cell, 100 nm lamella", fontsize=17)
    tot = {f"{mach} {m}": round(1e3 * (r["potential"] + r["step"]), 1) for mach, d in (("mac", mac), ("l40s", l40))
           for m, r in d.items()}
    print("cost per slice (ms):", tot, "explicit / united: mac",
          round(tot["mac ex"] / tot["mac ua"], 3), "l40s", round(tot["l40s ex"] / tot["l40s ua"], 3))


def method_panel(cx):
    """Potential build of one water slice: Fourier lookup table against real-space table and direct integration."""
    d = json.loads((C.SLIDES / "potential_cost_mps.json").read_text())
    case = next(c for c in d["cases"] if c["footprint_A"] == 1024.0)
    small = next(c for c in d["cases"] if c["footprint_A"] == 256.0)
    rows = (("lookup_s", "lookup\ntable"), ("realspace_table_s", "real-space\ntable"),
            ("direct_s", "direct\nintegration"))
    for i, (key, name) in enumerate(rows):
        v = 1e3 * case[key]
        cx.bar(i, v, width=0.7, color="#555555", edgecolor="white", zorder=3)
        txt = f"{v:.0f} ms" if v < 1000 else f"{v / 1e3:.1f} s"
        cx.text(i, v * 1.25, txt, ha="center", va="bottom", fontsize=14, color=C.INK)
    cx.set_yscale("log")
    cx.set_ylim(1, 3e4)
    cx.set_yticks([1, 10, 100, 1000, 10000])
    cx.set_yticklabels(["1", "10", "100", "1000", "10000"])
    cx.yaxis.set_minor_formatter(C.plt.NullFormatter())
    cx.text(-0.45, 9000, "direct integration:\nabout 150 to 300×\nthe lookup table", fontsize=13, color=C.INK,
            va="top", linespacing=1.15)
    cx.set_xlim(-0.6, 2.6)
    cx.set_xticks(range(3))
    cx.set_xticklabels([n for _, n in rows], fontsize=13, color=C.INK, linespacing=1.1)
    cx.tick_params(axis="x", length=0)
    cx.grid(axis="x", visible=False)
    cx.spines["bottom"].set_visible(False)
    cx.set_ylabel("GPU time per slice (ms)")
    cx.set_title("One water slice,\nMac GPU, shared", fontsize=17, linespacing=1.1)
    print("potential build (ms):", {k: round(1e3 * case[k], 1) for k, _ in rows},
          "direct / lookup:", round(small["ratio"]), "to", round(case["ratio"]))


if __name__ == "__main__":
    main()
