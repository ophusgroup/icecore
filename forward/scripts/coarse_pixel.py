"""Coarse pixels with the band-limit absorptive term and the blurred add-back of absorbed electrons.

    python scripts/coarse_pixel.py --scene-root <snapshot> --ref cell1000s_rowc

The same lamellae (cell scene, atomic water, one water seed) are run with multislice on coarse
grids, in three versions:
  no term     band-limited multislice; scattering beyond the band limit is simply missing
  term        the band-limit absorptive term removes those electrons
  add-back    as 'term', and the removed electrons that pass the objective aperture are added back
              as a blurred incoherent background (depth-resolved, icefwd.ladder.addback_kernels)
Each is compared with the 0.2441 A multislice reference (rung 4 of --ref) in the resolution bands of
icefwd.metrics.BANDS (a band is skipped where it lies beyond the coarse band limit), and in mean
transmitted intensity. Writes runs/coarse_pixel/metrics.json and figs/coarse_pixel.png.
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

from icefwd import metrics as M
from icefwd import style
from icefwd.ladder import LadderConfig, images, run_lamellae
from icefwd.optics import Optics
from icefwd.paths import RUNS
from icefwd.potential import default_device
from icefwd.realscene import RealScene

OUT = RUNS / "coarse_pixel"
FIG = Path(__file__).resolve().parents[1] / "figs"
VARIANTS = ("no term", "term", "add-back")


def fourier_crop(img, m):
    """Band-limit a periodic n x n image to m x m samples of the same field."""
    n = img.shape[0]
    F = np.fft.fftshift(np.fft.fft2(img))
    c = n // 2
    Fc = F[c - m // 2:c + m // 2, c - m // 2:c + m // 2]
    return np.real(np.fft.ifft2(np.fft.ifftshift(Fc))) * (m * m) / (n * n)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", default="cell1000")
    ap.add_argument("--scene-root", default=None)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--ref", required=True, help="tag of the fine reference run (analysis.npz and images/)")
    ap.add_argument("--n", type=int, nargs="+", default=[2048, 1024, 512])
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--bin", type=float, default=500.0, help="depth bin of the loss bookkeeping (A)")
    ap.add_argument("--plot-only", action="store_true")
    ap.add_argument("--out", default=None, help="run folder under runs/ (default coarse_pixel); also names the figure")
    ap.add_argument("--force", action="store_true", help="recompute grids already in metrics.json")
    ap.add_argument("--save-images", action="store_true",
                    help="save the rung-4 contrast images I/<I> - 1 to images_<n>/<variant>_t<A>.npy")
    args = ap.parse_args()
    global OUT
    if args.out:
        OUT = RUNS / args.out
    OUT.mkdir(parents=True, exist_ok=True)
    optics = Optics()
    ref_root = RUNS / args.ref
    A = dict(np.load(ref_root / "analysis.npz"))
    th = [float(t) for t in A["thicknesses"]]
    mfile = OUT / "metrics.json"
    metrics = json.loads(mfile.read_text()) if mfile.exists() else {}
    if not args.plot_only:
        for n in args.n:
            if str(n) in metrics and not args.force:
                continue
            sc = RealScene(args.scene, args.seed, root=args.scene_root)
            F = sc.footprint
            ims, timing = {}, {}
            for absorb in (False, True):
                cfg = LadderConfig(n=n, extent=F, bandlimit_absorption=absorb, inelastic=None, waves=("ms",),
                                   projections=False, loss_bin_A=args.bin if absorb else None)
                t0 = time.time()
                res = run_lamellae(sc, cfg, progress=False)
                tm = res["timings"]
                timing["term" if absorb else "no term"] = dict(
                    forward_s=sum(v for k, v in tm.items() if k != "scene_bin"), wall_s=time.time() - t0)
                if absorb:
                    for name, ab in (("term", False), ("add-back", True)):
                        im = images(res, optics, device=default_device(), rungs=(4,), addback=ab)
                        ims[name] = {t: im[(4, t)].cpu().numpy() for t in th}
                    q_cut = res["q_cut"]
                else:
                    im = images(res, optics, device=default_device(), rungs=(4,))
                    ims["no term"] = {t: im[(4, t)].cpu().numpy() for t in th}
                del res
            dx = F / n
            if args.save_images:                    # rung-4 contrast images, for banding elsewhere
                d = OUT / f"images_{n}"
                d.mkdir(exist_ok=True)
                for name in VARIANTS:
                    for t in th:
                        np.save(d / f"{name.replace(' ', '').replace('-', '')}_t{int(t)}.npy",
                                (ims[name][t] / ims[name][t].mean() - 1).astype(np.float32))
            idx, qc, _ = M.ring_bins(n, dx, nbins=250, q_max=min(0.5 / dx, max(hi for _, hi in M.ALL_BANDS.values()) * 1.05))
            nb = len(qc)
            m = dict(dx=dx, q_cut=q_cut, timing=timing, variants={})
            for name in VARIANTS:
                rows = dict(mean_ratio=[], band={b: [] for b in M.ALL_BANDS})
                for t in th:
                    I = ims[name][t]
                    c = I / I.mean() - 1
                    ref = fourier_crop(np.load(ref_root / "images" / f"r4_t{int(t)}.npy"), n)
                    rows["mean_ratio"].append(float(I.mean() / float(A[f"mean_I4_{int(t)}"])))
                    psd = M.radial_psd(c - ref, dx, idx, nb)
                    for b, (lo, hi) in M.ALL_BANDS.items():
                        rows["band"][b].append(float(M.band_mean(psd, qc, lo, hi)) if hi < q_cut else None)
                m["variants"][name] = rows
            metrics[str(n)] = m
            mfile.write_text(json.dumps(metrics, indent=1))
            print(f"n = {n} ({dx:.3f} A): {json.dumps(timing)}", flush=True)
    plot(metrics, A, th, args)


def plot(metrics, A, th, args):
    style.apply()
    tnm = np.array(th) / 10
    # shot noise of one tilt on the zero-loss image, 1 / (D <I_zlp>), as in the grid (metrics.PASS_FRACTION line)
    shot = [1.0 / (args.dose * float(A[f"mean_I5_{int(t)}"] if f"mean_I5_{int(t)}" in A else A[f"mean_I4_{int(t)}"]))
            for t in th]
    pas = [M.PASS_FRACTION * x for x in shot]
    ls = {"no term": ":", "term": "--", "add-back": "-"}
    ns = sorted(metrics, key=lambda s: -int(s))
    col = {n: style.CAT[i] for i, n in enumerate(ns)}
    bands = list(M.BANDS)
    fig, axs = plt.subplots(1, len(bands) + 1, figsize=(7 * (len(bands) + 1), 6.2))
    for ax, b in zip(axs, bands):
        for n in ns:
            for v in VARIANTS:
                y = metrics[n]["variants"][v]["band"][b]
                if any(e is None for e in y):
                    continue
                ax.plot(tnm, y, ls[v], color=col[n], lw=2.5, marker="o" if v == "add-back" else None)
        ax.plot(tnm, shot, "-", color=style.INK, lw=3, label=f"Shot noise, {args.dose:g} e/Å²")
        ax.plot(tnm, pas, "--", color=M.PASS_COLOR, lw=1.8, label=M.PASS_LABEL)
        ax.set_yscale("log")
        ax.set_title(M.BAND_LABEL[b], fontsize=17)
        ax.set_ylabel("Error power (Å²)")
    ax = axs[-1]
    for n in ns:
        for v in VARIANTS:
            ax.plot(tnm, 100 * (np.array(metrics[n]["variants"][v]["mean_ratio"]) - 1), ls[v], color=col[n], lw=2.5,
                    marker="o" if v == "add-back" else None)
    ax.axhline(0, color=style.INK, lw=1.5)
    ax.set_ylabel("Mean intensity error (%)")
    ax.set_title("Transmitted intensity", fontsize=17)
    for ax in axs:
        ax.set_xscale("log")
        ax.set_xticks(tnm)
        ax.set_xticklabels([f"{t:g}" for t in tnm])
        ax.minorticks_off()
        ax.set_xlabel("Lamella thickness (nm)")
    handles = [plt.Line2D([], [], color=col[n], lw=3, label=f"{metrics[n]['dx']:.2f} Å pixels") for n in ns]
    handles += [plt.Line2D([], [], color=style.INK2, lw=2.5, ls=ls[v], label=v.capitalize()) for v in VARIANTS]
    handles += [plt.Line2D([], [], color=style.INK, lw=3, label=f"Shot noise, {args.dose:g} e/Å², zero-loss")]
    handles += [plt.Line2D([], [], color=M.PASS_COLOR, lw=1.8, ls="--", label=M.PASS_LABEL)]
    axs[-1].legend(handles=handles, loc="center left", bbox_to_anchor=(1.02, 0.5), fontsize=14, frameon=False)
    fig.subplots_adjust(bottom=0.2, wspace=0.3)
    fig.text(0.01, 0.0, "Error relative to multislice at 0.2441 Å pixels (our best elastic model), not to experiment",
             fontsize=12, color=style.INK2)
    style.save(fig, FIG / f"{OUT.name}.png")


if __name__ == "__main__":
    main()
