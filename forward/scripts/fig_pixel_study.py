"""Figures for the pixel-size study (run scripts/pixel_study.py first).

figs/pixel_study_transmission.png   intensity inside the objective aperture vs thickness
figs/pixel_study_error.png          error at 800 nm vs pixel size, with and without the
                                    band-limit absorptive term
Also prints the table used in the README.
"""
from __future__ import annotations

import json
import re

import numpy as np

from icefwd import style
from icefwd.optics import Optics
from icefwd.paths import RUNS
from pathlib import Path

D = RUNS / "pixel_study"
FIG = Path(__file__).resolve().parents[1] / "figs"
L = 64.0
TH = [250, 500, 1000, 2000, 4000, 8000]
REF = (0.05, 1)


def load():
    runs = {}
    for f in sorted(D.glob("engine_*seed0_dz2.5.npz")):
        m = re.search(r"dx([\d.]+)_abs(\d)", f.name)
        runs[(float(m.group(1)), int(m.group(2)))] = dict(np.load(f))
    for f in sorted(D.glob("abtem_*seed0_dz2.5.npz")):
        m = re.search(r"dx([\d.]+)", f.name)
        runs[(float(m.group(1)), "abtem")] = dict(np.load(f))
    return runs


def metrics(runs, optics=Optics(), n_img=160):
    ref = runs[REF]
    hx, hy = ref["hx"], ref["hy"]
    q = np.sqrt(hx ** 2 + hy ** 2) / L
    ins = q < optics.q_aperture
    H = optics.transfer(q, 1 / L)

    def image(c):
        F = np.zeros((n_img, n_img), complex)
        F[hx % n_img, hy % n_img] = c * H * n_img ** 2
        return np.abs(np.fft.ifft2(F)) ** 2

    from icefwd.metrics import BANDS

    fq = np.fft.fftfreq(n_img, d=L / n_img)
    qq = np.sqrt(fq[:, None] ** 2 + fq[None, :] ** 2)
    rings = {b: (qq >= lo) & (qq < hi) for b, (lo, hi) in BANDS.items()}
    out = {}
    ref_index = {(int(a), int(b)): i for i, (a, b) in enumerate(zip(hx, hy))}

    def on_ref(r, c):
        """Coefficients of a run on the reference's (hx, hy) set; zero where the run has none
        (coarse grids whose band limit is inside the aperture)."""
        if c is None or len(c) == len(hx) and np.array_equal(r["hx"], hx) and np.array_equal(r["hy"], hy):
            return c
        out = np.zeros(len(hx), complex)
        for a, b, v in zip(r["hx"], r["hy"], c):
            i = ref_index.get((int(a), int(b)))
            if i is not None:
                out[i] = v
        return out

    for key, r in runs.items():
        Iap, eI, eImg = [], [], []
        eB = {b: [] for b in BANDS}
        for t in TH:
            c, cr = on_ref(r, r.get(f"c_{t}")), ref[f"c_{t}"]
            if c is None:
                Iap.append(np.nan); eI.append(np.nan); eImg.append(np.nan)  # noqa: E702
                for b in BANDS:
                    eB[b].append(np.nan)
                continue
            a = np.sum(np.abs(c[ins]) ** 2)
            b = np.sum(np.abs(cr[ins]) ** 2)
            Iap.append(a)
            eI.append(100 * (a / b - 1))
            ia, ib = image(c), image(cr)
            ca, cb = ia / ia.mean() - 1, ib / ib.mean() - 1
            eImg.append(100 * np.linalg.norm(ca - cb) / np.linalg.norm(cb))
            Fa, Fb = np.fft.fft2(ca), np.fft.fft2(cb)
            for b, m in rings.items():
                eB[b].append(100 * np.sqrt(np.sum(np.abs(Fa[m] - Fb[m]) ** 2) / np.sum(np.abs(Fb[m]) ** 2)))
        out[key] = dict(Iap=np.array(Iap), eI=np.array(eI), eImg=np.array(eImg),
                        eBand={b: np.array(v) for b, v in eB.items()}, wall=float(r["wall"]))
    return out


def main():
    style.apply()
    import matplotlib.pyplot as plt
    runs = load()
    m = metrics(runs)
    tnm = np.array(TH) / 10.0

    # ---- figure 1: transmission vs thickness
    fig, ax = plt.subplots(figsize=(8, 6))
    show = [(0.5, style.BLUE[1]), (0.25, style.BLUE[3]), (0.125, style.BLUE[5])]
    for dx, col in show:
        if (dx, 0) in m:
            ax.plot(tnm, m[(dx, 0)]["Iap"], "--", color=col, lw=2.5)
        if (dx, 1) in m:
            ax.plot(tnm, m[(dx, 1)]["Iap"], "-", color=col, lw=2.5, label=f"{dx:g} Å")
    ax.plot(tnm, m[REF]["Iap"], "-", color=style.INK, lw=3.5, label="0.05 Å, reference", zorder=0)
    if (0.05, "abtem") in m:
        ax.plot(tnm, m[(0.05, "abtem")]["Iap"], "o", ms=11, mfc="none", mec=style.INK, mew=2,
                label="abTEM 0.05 Å")
    ax.set_xscale("log")
    ax.set_xticks(tnm)
    ax.set_xticklabels([f"{t:g}" for t in tnm])
    ax.minorticks_off()
    ax.set_xlabel("Lamella thickness (nm)")
    ax.set_ylabel("Intensity inside 10 mrad")
    ax.set_ylim(0.45, 1.01)
    h, lab = ax.get_legend_handles_labels()
    from matplotlib.lines import Line2D
    h += [Line2D([], [], color=style.INK2, ls="--"), Line2D([], [], color=style.INK2, ls="-")]
    lab += ["band-limited only", "+ absorptive term"]
    ax.legend(h, lab, loc="lower left")
    style.save(fig, FIG / "pixel_study_transmission.png")

    # ---- figure 2: error at 800 nm vs pixel size, and cost per slice at 1024 A
    from matplotlib.ticker import NullFormatter
    dxs = sorted({k[0] for k in m if k[1] in (0, 1)})
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(15, 6))
    x0 = [d for d in dxs if (d, 0) in m]
    x1 = [d for d in dxs if (d, 1) in m and (d, 1) != REF]
    ax.plot(x0, [abs(m[(d, 0)]["eI"][-1]) for d in x0], "--o", color=style.CAT[0],
            label="Transmitted intensity, band-limited")
    ax.plot(x1, [max(abs(m[(d, 1)]["eI"][-1]), 0.01) for d in x1], "-o", color=style.CAT[0],
            label="Transmitted intensity, + absorptive term")
    ax.plot(x1, [m[(d, 1)]["eImg"][-1] for d in x1], "-s", color=style.CAT[1],
            label="Image contrast, + absorptive term")
    ax.axhline(1.0, color=style.INK2, lw=1.2)
    bx_ticks = [0.05, 0.1, 0.2, 0.5]
    for a_ in (ax, bx):
        a_.set_xscale("log")
        a_.set_xticks(bx_ticks)
        a_.set_xticklabels([f"{t:g}" for t in bx_ticks])
        a_.xaxis.set_minor_formatter(NullFormatter())
        a_.set_xlabel("Pixel size (Å)")
    ax.set_yscale("log")
    ax.set_ylim(0.01, 150)
    ax.set_ylabel("Error at 800 nm (%)")
    ax.legend(loc="upper left", fontsize=13)
    cf = RUNS / "slice_cost_F1024.json"
    if cf.exists():
        rows = json.loads(cf.read_text())
        px = np.array([r["pixel"] for r in rows])
        ms_ = np.array([r["potential"] + r["transmission"] + r["wave_step"] for r in rows])
        bx.plot(px, ms_ / 1e3, "-o", color=style.INK)
        for p_, v in zip(px, ms_):
            bx.annotate(f"{v / 1e3:.2g} s", (p_, v / 1e3), xytext=(8, 6), textcoords="offset points",
                        fontsize=14, color=style.INK2)
        bx.set_yscale("log")
        bx.set_ylabel("Seconds per slice, 1024 Å field")
        bx.set_xlim(ax.get_xlim())
    style.save(fig, FIG / "pixel_study_error.png")

    # ---- table
    print("pixel  abs  | dI/I (%) at", TH, "| image err (%) | wall (s)")
    for k in sorted(m, key=lambda k: (k[0], str(k[1]))):
        v = m[k]
        print(f"{k[0]:6.4f} {str(k[1]):5s} | {np.round(v['eI'], 2)} | {np.round(v['eImg'], 2)} | {v['wall']:.1f}")
    def plain(v):
        if isinstance(v, dict):
            return {k: plain(x) for k, x in v.items()}
        return v.tolist() if hasattr(v, "tolist") else v

    json.dump({f"{k[0]}_{k[1]}": plain(v) for k, v in m.items()}, open(D / "metrics.json", "w"), indent=1)


if __name__ == "__main__":
    main()
