"""Thickness sweep: the same 100 nm field imaged through nested lamellae of 25 to 800 nm.

    python fig_sweep.py TAG [--bin 8] [--lowpass 20] [--panel 1.62] [--scale pooled|<thickness A>]

TAG is a folder written by render_images.py. Rows: noise free and one tilt (3 e/A^2); each column is labelled
with its thickness; one grey header line gives the defocus (at the mid-plane) and the display filter. One grey scale per row, shared by all thicknesses: +-the 99.5th percentile of
|c| pooled over the row (default), or +-3 standard deviations of the panel at the given thickness.
Writes $HERO_FIGS/fig_sweep.png (and fig_sweep_<tag>.png when TAG is not the default run).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402
import panels as P  # noqa: E402

DEFAULT_TAG = "cell1000s_rowc"


def row_limit(row, thick, scale):
    if scale == "pooled":
        return C.symmetric_limit(row)
    k = thick.index(float(scale))
    return 3.0 * float(row[k].std())


def draw(tag, b=8, lowpass=20.0, panel=1.62, scale="pooled", doses=(None, C.TILT_DOSE),
         out=None, bar_nm=20):
    plt = C.style(14)
    rows, thick, px = P.full_field(tag, doses, b, lowpass)
    focus = C.defocus_label(C.load_meta(tag))
    gap, left, top = 0.06, 1.25, 0.60
    W = left + len(thick) * panel + (len(thick) - 1) * gap + 0.02
    H = top + len(doses) * panel + (len(doses) - 1) * gap + 0.02
    fig = plt.figure(figsize=(W, H))
    for i, d in enumerate(doses):
        v = row_limit(rows[d], thick, scale)
        y = H - top - (i + 1) * panel - i * gap
        for j, t in enumerate(thick):
            x = left + j * (panel + gap)
            ax = fig.add_axes([x / W, y / H, panel / W, panel / H])
            img = rows[d][j]
            ax.imshow(img.T, cmap="gray", vmin=-v, vmax=v, origin="lower", interpolation="lanczos")
            C.clean_axis(ax)
            if i == 0:
                ax.text(0.5, 1.0 + 0.06 / panel, f"{t / 10:g} nm", transform=ax.transAxes, ha="center",
                        va="bottom", fontsize=16)
        if i == 0:      # one header for all columns: what the columns are, the defocus, the display filter
            x_end = left + len(thick) * panel + (len(thick) - 1) * gap
            fig.text((left + x_end) / 2 / W, (H - 0.04) / H,
                     f"lamella thickness, {focus} at the mid-plane; {lowpass:g} Å Gaussian filter, for display only",
                     ha="center", va="top", fontsize=12, color=C.INK2)
        lab = "no noise" if d is None else f"shot noise\nof one tilt\n{d:g} e/Å²"
        fig.text((left - 0.12) / W, (y + panel / 2 + (0.1 if i == len(doses) - 1 else 0)) / H, lab, ha="right",
                 va="center", fontsize=14, linespacing=1.3)
    # scale bar in the label column, under the last row, right-aligned with the panels
    L_in = bar_nm * 10.0 / (px * rows[doses[0]][0].shape[0]) * panel
    x1, yb = left - 0.12, 0.10
    fig.add_artist(plt.Line2D([(x1 - L_in) / W, x1 / W], [yb / H, yb / H], color=C.INK, lw=3,
                              solid_capstyle="butt"))
    fig.text((x1 - L_in / 2) / W, (yb + 0.06) / H, f"{bar_nm:g} nm", ha="center", va="bottom", fontsize=12)
    out = out or C.FIGS / ("fig_sweep.png" if tag == DEFAULT_TAG else f"fig_sweep_{tag}.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=300)
    print("wrote", out, f"({W:.2f} x {H:.2f} in)")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", nargs="?", default=DEFAULT_TAG)
    ap.add_argument("--bin", type=int, default=8)
    ap.add_argument("--lowpass", type=float, default=20.0)
    ap.add_argument("--panel", type=float, default=1.62)
    ap.add_argument("--scale", default="pooled")
    ap.add_argument("--bar", type=float, default=20, help="scale bar, nm")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    draw(a.tag, a.bin, a.lowpass, a.panel, a.scale, out=Path(a.out) if a.out else None, bar_nm=a.bar)


if __name__ == "__main__":
    main()
