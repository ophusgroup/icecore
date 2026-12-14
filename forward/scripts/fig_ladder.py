"""Slide figures for a ladder run (after scripts/analyze_ladder.py and cost_benchmark.py).

    python scripts/fig_ladder.py <tag>

figs/<tag>/headline_<band>.png   band-averaged error power of each rung vs thickness,
                                 against shot noise and solvent noise
figs/<tag>/spectra_<t>nm.png     error spectra of each rung against noise, one thickness
figs/<tag>/frc.png               FRC of each rung with multislice, all thicknesses
figs/<tag>/images.png            noiseless images, rungs x thicknesses
figs/<tag>/noisy.png             multislice + zero-loss image with shot noise at the dose
figs/<tag>/transmission.png      mean intensity vs thickness, implied mean free paths
figs/<tag>/cost.png              wall time of each rung vs thickness
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from icefwd import metrics as M
from icefwd import style
from icefwd.paths import RUNS

FIG = Path(__file__).resolve().parents[1] / "figs"


def lowpass(img, dx, q_cut):
    n = img.shape[0]
    q = np.fft.fftfreq(n, d=dx)
    qq = np.sqrt(q[:, None] ** 2 + q[None, :] ** 2)
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-0.5 * (qq / q_cut) ** 2)).real


def bin_image(img, f):
    n = img.shape[0] // f * f
    return img[:n, :n].reshape(n // f, f, n // f, f).mean((1, 3))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag")
    ap.add_argument("--crop", type=float, default=None, help="crop width (A) around centre")
    args = ap.parse_args()
    style.apply()
    import matplotlib.pyplot as plt
    root = RUNS / args.tag
    out = FIG / args.tag
    out.mkdir(parents=True, exist_ok=True)
    A = dict(np.load(root / "analysis.npz"))
    s0 = json.loads((sorted(root.glob("seed*"))[0] / "summary.json").read_text())
    style.set_grid(s0["n"], s0["dx"], s0.get("slice_A"))
    th = A["thicknesses"]
    tnm = th / 10
    q = A["q"]
    rungs = [r for r in A["rungs"] if r != 4]
    dose = float(A["dose"])

    def tick_t(ax):
        ax.set_xscale("log")
        ax.set_xticks(tnm)
        ax.set_xticklabels([f"{t:g}" for t in tnm])
        ax.minorticks_off()
        ax.set_xlabel("Lamella thickness (nm)")

    # ---------------------------------------------------------------- headline
    for band in M.BANDS:
        if f"band_{band}_ref" not in A:
            continue
        fig, ax = plt.subplots(figsize=(13, 6.5))
        for r in rungs:
            lab = style.RUNG_NAME[r] if r != 5 else "Zero-loss absorption (5 vs 4)"
            ax.plot(tnm, A[f"band_{band}_err_r{r}"], "-o", color=style.RUNG_COLOR[r], label=lab)
        ax.plot(tnm, A[f"band_{band}_shot"], "--", color=style.INK, label=f"Shot noise, {dose:g} e/Å²")
        ax.plot(tnm, M.PASS_FRACTION * np.asarray(A[f"band_{band}_shot"]), "--", color=M.PASS_COLOR, lw=1.8,
                label=M.PASS_LABEL)
        if f"band_{band}_solvent" in A:
            ax.plot(tnm, A[f"band_{band}_solvent"], ":", color=style.INK2, lw=3, label="Solvent noise")
        if f"band_{band}_cell" in A:
            ax.plot(tnm, A[f"band_{band}_cell"], "-.", color=style.INK2, lw=2.5, label="Rest of cell")
        ax.plot(tnm, A[f"band_{band}_ref"], "-", color=style.GRID, lw=8, zorder=0, label="Signal (multislice image)")
        tick_t(ax)
        ax.set_yscale("log")
        ax.set_ylabel("Power, " + M.BAND_LABEL[band] + " (Å²)")
        ax.set_title(M.REF_NOTE, fontsize=13, color=style.INK2, loc="left")
        ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=15, frameon=False)
        style.save(fig, out / f"headline_{band}.png")

    # ---------------------------------------------------------------- target window
    for band in M.BANDS:
        if f"win_{band}_ref_{int(th[0])}" not in A:
            continue
        fig, ax = plt.subplots(figsize=(13, 6.5))
        for r in rungs:
            lab = style.RUNG_NAME[r] if r != 5 else "Zero-loss absorption (5 vs 4)"
            ax.plot(tnm, [A[f"win_{band}_err_r{r}_{int(t)}"] for t in th], "-o", color=style.RUNG_COLOR[r], label=lab)
        ax.plot(tnm, [A[f"win_{band}_shot_{int(t)}"] for t in th], "--", color=style.INK, label=f"Shot noise, {dose:g} e/Å²")
        ax.plot(tnm, [M.PASS_FRACTION * A[f"win_{band}_shot_{int(t)}"] for t in th], "--", color=M.PASS_COLOR, lw=1.8,
                label=M.PASS_LABEL)
        if f"win_{band}_solvent_{int(th[0])}" in A:
            ax.plot(tnm, [A[f"win_{band}_solvent_{int(t)}"] for t in th], ":", color=style.INK2, lw=3, label="Solvent noise")
        if f"win_{band}_cell_{int(th[0])}" in A:
            ax.plot(tnm, [A[f"win_{band}_cell_{int(t)}"] for t in th], "-.", color=style.INK2, lw=2.5, label="Rest of cell")
        ax.plot(tnm, [A[f"win_{band}_ref_{int(t)}"] for t in th], "-", color=style.GRID, lw=8, zorder=0, label="Signal")
        tick_t(ax)
        ax.set_yscale("log")
        ax.set_ylabel("Variance at target, " + M.BAND_LABEL[band])
        ax.set_title(M.REF_NOTE, fontsize=13, color=style.INK2, loc="left")
        ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=15, frameon=False)
        style.save(fig, out / f"target_{band}.png")

    # ---------------------------------------------------------------- crossover table
    def crossing(err, noise):
        """Thickness (nm) where err first exceeds noise, log-log interpolated; nan if never."""
        r = np.log(np.asarray(err) / np.asarray(noise))
        lt = np.log(tnm)
        if r[0] >= 0:
            return float(tnm[0])
        for i in range(len(r) - 1):
            if r[i] < 0 <= r[i + 1]:
                return float(np.exp(lt[i] + (lt[i + 1] - lt[i]) * (-r[i]) / (r[i + 1] - r[i])))
        return float("nan")

    cross = {}
    for band in M.BANDS:
        for src, key in (("band", "{p}_{b}_err_r{r}"), ("win", None)):
            for r in rungs:
                if src == "band":
                    if f"band_{band}_err_r{r}" not in A:
                        continue
                    err = A[f"band_{band}_err_r{r}"]
                    shot = A[f"band_{band}_shot"]
                    solv = A.get(f"band_{band}_solvent")
                else:
                    if f"win_{band}_err_r{r}_{int(th[0])}" not in A:
                        continue
                    err = [A[f"win_{band}_err_r{r}_{int(t)}"] for t in th]
                    shot = [A[f"win_{band}_shot_{int(t)}"] for t in th]
                    solv = [A[f"win_{band}_solvent_{int(t)}"] for t in th] if f"win_{band}_solvent_{int(th[0])}" in A else None
                cross[f"{src}_{band}_r{r}_vs_shot_nm"] = crossing(err, shot)
                if solv is not None:
                    cross[f"{src}_{band}_r{r}_vs_solvent_nm"] = crossing(err, solv)
    (out / "crossover.json").write_text(json.dumps(cross, indent=1))

    # ---------------------------------------------------------------- spectra
    for t in th:
        fig, ax = plt.subplots(figsize=(13, 6.5))
        for r in rungs:
            ax.plot(q, A[f"psd_err_r{r}_{int(t)}"], color=style.RUNG_COLOR[r], label=style.RUNG_SHORT[r] + " error")
        ax.axhline(A[f"shot_{int(t)}"], ls="--", color=style.INK, label="Shot noise")
        if f"psd_solvent_{int(t)}" in A:
            ax.plot(q, A[f"psd_solvent_{int(t)}"], ":", color=style.INK2, lw=3, label="Solvent noise")
        if f"psd_cell_{int(t)}" in A:
            ax.plot(q, A[f"psd_cell_{int(t)}"], "-.", color=style.INK2, lw=2.5, label="Rest of cell")
        ax.plot(q, A[f"psd_ref_{int(t)}"], color=style.GRID, lw=8, zorder=0, label="Signal")
        ax.set_yscale("log")
        ax.set_xlim(0, float(A["q_aperture"]) * 1.05)
        ax.set_xlabel("Spatial frequency (1/Å)")
        ax.set_ylabel("Power spectral density (Å²)")
        ax.set_title(f"{t / 10:g} nm")
        ax.legend(loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=15, frameon=False)
        style.save(fig, out / f"spectra_{int(t / 10)}nm.png")

    # ---------------------------------------------------------------- FRC
    fig, axs = plt.subplots(1, len(rungs), figsize=(5 * len(rungs), 5), sharey=True)
    cols = style.BLUE[1:]
    for ax, r in zip(np.atleast_1d(axs), rungs):
        for k, t in enumerate(th):
            ax.plot(q, A[f"frc_r{r}_{int(t)}"], color=cols[min(k, len(cols) - 1)], label=f"{t / 10:g} nm")
        ax.set_title(style.RUNG_SHORT[r])
        ax.set_xlim(0, float(A["q_aperture"]))
        ax.set_ylim(-0.2, 1.02)
        ax.set_xlabel("Spatial frequency (1/Å)")
    np.atleast_1d(axs)[0].set_ylabel("FRC with multislice")
    np.atleast_1d(axs)[-1].legend(loc="lower left", fontsize=12)
    style.save(fig, out / "frc.png")

    # ---------------------------------------------------------------- images
    dx = s0["dx"]
    show_t = [t for t in th if t in (250.0, 2000.0, 8000.0)] or list(th[::2])
    show_r = [1, 2, 3, 4, 5]
    fig, axs = plt.subplots(len(show_t), len(show_r), figsize=(3.2 * len(show_r), 3.2 * len(show_t)), squeeze=False)
    def centred(img, pix):
        """Roll a periodic image so the target window (if any) sits at the centre."""
        if "target" not in A:
            return img
        m = img.shape[0]
        sx = int(round(m / 2 - A["target"][0] / pix))
        sy = int(round(m / 2 - A["target"][1] / pix))
        return np.roll(img, (sx, sy), axis=(0, 1))

    for i, t in enumerate(show_t):
        ref = centred(np.load(root / "images" / f"r4_t{int(t)}.npy"), dx)
        ref = lowpass(ref, dx, 0.15)
        c0 = ref.shape[0] // 2
        w = ref.shape[0] if args.crop is None else int(args.crop / dx)
        sl = np.s_[c0 - w // 2:c0 + w // 2, c0 - w // 2:c0 + w // 2]
        vmax = 3 * ref[sl].std()
        for j, r in enumerate(show_r):
            ax = axs[i, j]
            f = root / "images" / f"r{r}_t{int(t)}.npy"
            if f.exists():
                img = lowpass(centred(np.load(f), dx), dx, 0.15)
                ax.imshow(img[sl].T, cmap="gray", vmin=-vmax, vmax=vmax, origin="lower")
            ax.set_xticks([])
            ax.set_yticks([])
            ax.grid(False)
            for sp in ax.spines.values():
                sp.set_visible(False)
            if i == 0:
                ax.set_title(style.RUNG_SHORT[r], fontsize=18)
            if j == 0:
                ax.set_ylabel(f"{t / 10:g} nm", fontsize=18)
    fig.subplots_adjust(wspace=0.03, hspace=0.03)
    style.save(fig, out / "images.png")

    # ---------------------------------------------------------------- noisy
    rng = np.random.default_rng(0)
    f_bin = max(1, int(round(1.0 / dx)))   # ~1 A detector pixels
    fig, axs = plt.subplots(1, len(show_t), figsize=(4.5 * len(show_t), 4.8))
    for ax, t in zip(np.atleast_1d(axs), show_t):
        c = centred(np.load(root / "images" / f"r5_t{int(t)}.npy"), dx)
        I = (c + 1) * float(A[f"mean_I5_{int(t)}"])
        Ib = bin_image(I, f_bin)
        counts = rng.poisson(np.clip(Ib, 0, None) * dose * (dx * f_bin) ** 2)
        img = lowpass(counts.astype(float), dx * f_bin, 0.1)
        ax.imshow(img.T, cmap="gray", origin="lower")
        ax.set_title(f"{t / 10:g} nm, {dose:g} e/Å²", fontsize=16)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.grid(False)
        for sp in ax.spines.values():
            sp.set_visible(False)
    style.save(fig, out / "noisy.png")

    # ---------------------------------------------------------------- transmission
    I4 = np.array([A[f"mean_I4_{int(t)}"] for t in th])
    I5 = np.array([A[f"mean_I5_{int(t)}"] for t in th])
    fig, ax = plt.subplots(figsize=(8, 6))
    ax.plot(tnm, I4, "-o", color=style.INK, label="Elastic, inside aperture")
    ax.plot(tnm, I5, "-o", color=style.RUNG_COLOR[5], label="Zero-loss, inside aperture")
    for y, lab in ((I4, "out"), (I5, "zlp")):
        lam_fit = -1.0 / np.polyfit(th, np.log(y), 1)[0] / 10
        ax.annotate(f"Λ = {lam_fit:.0f} nm", (tnm[-1], y[-1]), xytext=(8, 0), textcoords="offset points",
                    va="center", fontsize=15, color=style.INK2)
    tick_t(ax)
    ax.set_yscale("log")
    ax.set_ylabel("Mean intensity (incident = 1)")
    ax.legend(loc="lower left")
    style.save(fig, out / "transmission.png")

    # ---------------------------------------------------------------- cost
    cf = root / "cost_table.json"
    if cf.exists():
        C = json.loads(cf.read_text())
        rows = C["rows"]
        tt = np.array([r["thickness_nm"] for r in rows])
        fig, ax = plt.subplots(figsize=(8, 6))
        for r in (1, 2, 3, 4, 5):
            ax.plot(tt, [row[f"rung{r}_s"] for row in rows], "-o", color=style.RUNG_COLOR[r], label=style.RUNG_SHORT[r])
        ax.set_xscale("log")
        ax.set_xticks(tt)
        ax.set_xticklabels([f"{t:g}" for t in tt])
        ax.minorticks_off()
        ax.set_yscale("log")
        ax.set_xlabel("Lamella thickness (nm)")
        ax.set_ylabel("Wall time (s)")
        ax.set_title(f"{C['footprint']:g} Å, {C['n']}² pixels, {C['device']}", fontsize=15, color=style.INK2)
        ax.legend(loc="upper left", fontsize=13)
        style.save(fig, out / "cost.png")
    print("figures in", out)


if __name__ == "__main__":
    main()
