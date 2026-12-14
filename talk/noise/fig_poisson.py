"""Backup slide: the same noiseless image and the image at the dose of one tilt.

    python fig_poisson.py [--tag cell1000m_rowc] [--seed seed1] [--thick 1000 4000]

Energy-filtered image (rung 5, absorptive multislice) from a saved run, cropped to a field with the outer nuclear
membrane, the 20S proteasome and the edge of the mid-plane vesicle, binned to the detector pixel, then Poisson sampled:
counts per pixel ~ Poisson(D <I> a^2), with a the pixel size. The variance equals the mean,
so the noise power of the contrast image is 1/(D <I>), known without repeated runs.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / "forward"))
from noise_terms import RUNS, TALK_DIR, image  # noqa: E402
from icefwd import style as S                  # noqa: E402
from icefwd.optics import Optics               # noqa: E402

import matplotlib.pyplot as plt                # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="cell1000m_rowc")
    ap.add_argument("--seed", default="seed1")
    ap.add_argument("--thick", type=float, nargs="+", default=[1000.0, 4000.0], help="lamella thickness (A)")
    ap.add_argument("--dose", type=float, default=3.0)
    ap.add_argument("--bin", type=int, default=16, help="detector pixel in simulation pixels")
    ap.add_argument("--crop", type=float, default=560.0, help="field shown (A)")
    ap.add_argument("--center", type=float, nargs=2, default=[580.0, 430.0],
                    help="centre of the field shown (A): nuclear membrane, 20S proteasome, vesicle edge")
    ap.add_argument("--out", default=str(TALK_DIR / "poisson_dose.png"))
    args = ap.parse_args()
    run = RUNS / args.tag / args.seed
    s = json.loads((run / "summary.json").read_text())
    n, dx, th = s["n"], s["dx"], s["thicknesses"]
    man = s["manifest"]
    cx, cy = args.center
    optics = Optics()
    rng = np.random.default_rng(0)
    b = args.bin
    a = b * dx                                   # detector pixel (A)
    m = int(round(args.crop / a))
    S.apply()
    fig, axs = plt.subplots(len(args.thick), 2, figsize=(7.2, 3.6 * len(args.thick)))
    axs = np.atleast_2d(axs)
    for row, t in enumerate(args.thick):
        k = th.index(t)
        I = image(run, k, t, optics, 5, n, dx)
        Ib = I.reshape(n // b, b, n // b, b).mean(axis=(1, 3))
        # crop (periodic) around the two reference complexes
        i0 = int(round(cx / a)) - m // 2
        j0 = int(round(cy / a)) - m // 2
        Ic = np.roll(np.roll(Ib, -i0, 0), -j0, 1)[:m, :m]
        cols = [("Noiseless", Ic)]
        D = args.dose
        cols.append((f"{D:g} e/Å² per tilt", rng.poisson(D * a * a * Ic) / (D * a * a)))
        lo, hi = np.percentile(Ic, [0.5, 99.5])
        for col, (lab, im) in enumerate(cols):
            ax = axs[row, col]
            mu = im.mean()
            if col == 0:
                vmin, vmax = lo, hi
            else:
                sd = im.std()
                vmin, vmax = mu - 2.5 * sd, mu + 2.5 * sd
            ax.imshow(im.T, cmap="gray", vmin=vmin, vmax=vmax, origin="lower", interpolation="nearest")
            ax.set_xticks([])
            ax.set_yticks([])
            for sp in ax.spines.values():
                sp.set_visible(False)
            if row == 0:
                ax.set_title(lab, fontsize=17)
            if col == 0:
                ax.set_ylabel(f"{t / 10:g} nm", fontsize=18)
        print(f"t = {t / 10:g} nm: <I_zlp> = {I.mean():.3f}, counts per {a:.2f} A pixel at "
              f"{args.dose:g} e/A^2 = {args.dose * a * a * I.mean():.1f}")
    # scale bar, 200 A, on the first noiseless panel
    ax = axs[0, 0]
    L = 200.0 / a
    ax.plot([m * 0.06, m * 0.06 + L], [m * 0.06] * 2, color="white", lw=5, solid_capstyle="butt")
    ax.text(m * 0.06 + L / 2, m * 0.09, "20 nm", color="white", ha="center", va="bottom", fontsize=14)
    fig.subplots_adjust(wspace=0.04, hspace=0.06, bottom=0.03)
    fig.text(0.5, 0.022, "300 kV, energy filtered, 3 µm underfocus at the mid-plane", fontsize=14,
             color=S.INK2, ha="center", va="top")
    fig.savefig(args.out)
    print("wrote", args.out, f"(pixel {a:.2f} A, {m} px shown)")


if __name__ == "__main__":
    main()
