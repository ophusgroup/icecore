"""Noise sources at one reference target, for every lamella thickness (one figure per target).

    python fig_targets.py [--a cell1000mip_rowc_s1] [--b cell1000mip_rowc_s2] [--target ribosome_80S] [--out PNG]

Columns: the projected model of the target alone (target_models.py; no optics, no water), then the
thickness series. Top block, images on one grey scale:
    no noise                water arrangement A (render of seed 1)
    solvent noise           same proteins, new random water arrangement B (render of seed 2)
    solvent + shot noise    B with Poisson noise of one 3 e/A^2 tilt
Bottom block, residuals against the no-noise image on one diverging scale:
    solvent noise           B - A
    solvent + shot noise    (B + Poisson) - A
B - A holds the water of both arrangements, so its power is twice the solvent noise of one image, which
the noise slide defines as PSD((c_A - c_B) / sqrt 2). A and B must come from one run tag (one machine):
water made on two machines differs by about 1% of the wave's fluctuating part.
Every panel: contrast c = I/<I> - 1 of the zero-loss image, 0.49 A pixels, Gaussian filter with transfer 1/2
at 20 A (display only), crop about the target centre. Grey scale: +-the 99.5th percentile of |c| pooled over
all image panels; residual scale: the same over all residual panels.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402
import fig_zoom as Z  # noqa: E402
import panels as P  # noqa: E402

# diverging pair blue <-> red with a grey midpoint (dataviz reference palette)
DIVERGING = ["#0e3d7e", "#257de0", "#efefef", "#ec4647", "#8f1d1e"]
IMAGE_ROWS = ("no noise", "solvent noise", "solvent +\nshot noise\nof one tilt")
RESID_ROWS = ("solvent noise", "solvent +\nshot noise\nof one tilt")


def panels_for(a, b, name, dose, lowpass):
    mod = np.load(C.cache_dir(a) / f"model_{name}.npz")
    size = float(mod["size"])
    ra, th, px = P.zooms(a, name, size, (None,), 2, lowpass)
    rb, thb, _ = P.zooms(b, name, size, (None, dose), 2, lowpass)
    if th != thb:
        raise SystemExit(f"thicknesses differ: {a} {th}, {b} {thb}")
    clean, solv, noisy = ra[None], rb[None], rb[dose]
    images = [clean, solv, noisy]
    resid = [[s - c for s, c in zip(solv, clean)], [n - c for n, c in zip(noisy, clean)]]
    return mod, size, th, images, resid


def draw(a, b, name, dose=C.TILT_DOSE, lowpass=20.0, panel=0.84, out=None):
    plt = C.style(13)
    from matplotlib.colors import LinearSegmentedColormap
    cmap_r = LinearSegmentedColormap.from_list("blue_grey_red", DIVERGING)
    mod, size, th, images, resid = panels_for(a, b, name, dose, lowpass)
    focus = C.defocus_label(C.load_meta(a))
    v_img = float(np.percentile(np.abs(np.concatenate([p.ravel() for row in images for p in row])), 99.5))
    v_res = float(np.percentile(np.abs(np.concatenate([p.ravel() for row in resid for p in row])), 99.5))
    fp, lev = Z.footprint(mod)
    xs = (np.arange(fp.shape[0]) + 0.5) * float(mod["pixel"])

    gap, sep, left, mgap, head = 0.04, 0.26, 1.62, 0.10, 0.50
    ncol = len(th)
    cb_w, cb_gap, cb_lab = 0.11, 0.12, 0.95
    W = left + panel + mgap + ncol * panel + (ncol - 1) * gap + cb_gap + cb_w + cb_lab
    H = head + 5 * panel + 3 * gap + sep + 0.03
    fig = plt.figure(figsize=(W, H))
    x_img = [left + panel + mgap + j * (panel + gap) for j in range(ncol)]
    x_end = x_img[-1] + panel

    def add(x, y, w=panel, h=panel):
        ax = fig.add_axes([x / W, y / H, w / W, h / H])
        C.clean_axis(ax)
        return ax

    def outline(ax, color):
        ax.contour(xs, xs, fp.T, levels=[lev], colors=color, linewidths=0.9, linestyles=[(0, (3, 2))], alpha=0.9)
        ax.set_xlim(0, size)
        ax.set_ylim(0, size)

    # column headers
    yh = H - head
    fig.text((x_img[0] + x_end) / 2 / W, (H - 0.02) / H, f"lamella thickness, {focus} at the mid-plane; {lowpass:g} Å Gaussian filter, for display only",
             ha="center", va="top", fontsize=12.5, color=C.INK2)
    for j, t in enumerate(th):
        fig.text((x_img[j] + panel / 2) / W, (yh + 0.05) / H, f"{t / 10:g} nm", ha="center", va="bottom",
                 fontsize=14)
    fig.text((left + panel / 2) / W, (yh + 0.05) / H, "model", ha="center", va="bottom", fontsize=14)

    def row_label(y, text):
        fig.text((left - 0.08) / W, (y + panel / 2) / H, text, ha="right", va="center", fontsize=13,
                 linespacing=1.15)

    def block_label(y0, y1, text):
        fig.text(0.12 / W, (y0 + y1) / 2 / H, text, ha="center", va="center", rotation=90, fontsize=13,
                 color=C.INK2, linespacing=1.15)

    # image block
    y = yh
    y_top_img = y
    for i, row in enumerate(images):
        y -= panel
        if i == 0:
            ax = add(left, y)
            pm = mod["proj"]
            ax.imshow(pm.T, cmap="gray_r", vmin=0, vmax=np.percentile(pm, 99.7), origin="lower",
                      interpolation="lanczos", extent=[0, size, 0, size])
            bar = Z.BAR.get(name, 10)
            C.scale_bar(ax, size, 1.0, bar, label=False, color=C.INK)
            ax.text(0.95 * size, -0.01 * size, f"{bar:g} nm", ha="right", va="top", fontsize=12.5, color=C.INK)
        for j, img in enumerate(row):
            ax = add(x_img[j], y)
            ax.imshow(img.T, cmap="gray", vmin=-v_img, vmax=v_img, origin="lower", interpolation="lanczos",
                      extent=[0, size, 0, size])
            outline(ax, Z.OUTLINE)
        row_label(y, IMAGE_ROWS[i])
        if i < len(images) - 1:
            y -= gap
    y_bot_img = y
    block_label(y_bot_img, y_top_img, "image")
    cax = add(x_end + cb_gap, y_bot_img + 0.15 * (y_top_img - y_bot_img), cb_w, 0.7 * (y_top_img - y_bot_img))
    cb = fig.colorbar(plt.cm.ScalarMappable(cmap="gray", norm=plt.Normalize(-v_img, v_img)), cax=cax,
                      ticks=[-v_img, 0, v_img])
    cb.ax.set_yticklabels([f"{-v_img:.2f}", "0", f"{v_img:.2f}"], fontsize=12.5)
    cb.set_label("contrast", fontsize=12.5, labelpad=2)
    cb.outline.set_visible(False)

    # residual block
    y -= sep
    y_top_res = y
    for i, row in enumerate(resid):
        y -= panel
        for j, img in enumerate(row):
            ax = add(x_img[j], y)
            ax.imshow(img.T, cmap=cmap_r, vmin=-v_res, vmax=v_res, origin="lower", interpolation="lanczos",
                      extent=[0, size, 0, size])
            outline(ax, C.INK)
        row_label(y, RESID_ROWS[i])
        if i < len(resid) - 1:
            y -= gap
    y_bot_res = y
    block_label(y_bot_res, y_top_res, "residual")
    cax = add(x_end + cb_gap, y_bot_res + 0.05 * (y_top_res - y_bot_res), cb_w, 0.9 * (y_top_res - y_bot_res))
    cb = fig.colorbar(plt.cm.ScalarMappable(cmap=cmap_r, norm=plt.Normalize(-v_res, v_res)), cax=cax,
                      ticks=[-v_res, 0, v_res])
    cb.ax.set_yticklabels([f"{-v_res:.2f}", "0", f"{v_res:.2f}"], fontsize=12.5)
    cb.set_label("contrast\ndifference", fontsize=12.5, labelpad=2, linespacing=1.1)
    cb.outline.set_visible(False)

    out = out or C.FIGS / f"fig_targets_{Z.NAMES.get(name, name)}.png"
    fig.savefig(out, dpi=300)
    print("wrote", out, f"({W:.2f} x {H:.2f} in), grey +-{v_img:.3f}, residual +-{v_res:.3f}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--a", default="cell1000mip_rowc_s1", help="rendered tag, water arrangement A (no noise)")
    ap.add_argument("--b", default="cell1000mip_rowc_s2", help="rendered tag, water arrangement B, same run")
    ap.add_argument("--target", nargs="+", default=["ribosome_80S", "proteasome_20S"])
    ap.add_argument("--lowpass", type=float, default=20.0)
    ap.add_argument("--panel", type=float, default=0.84)
    ap.add_argument("--out", default=None, help="output png (one target only)")
    a = ap.parse_args()
    for name in a.target:
        draw(a.a, a.b, name, lowpass=a.lowpass, panel=a.panel, out=Path(a.out) if a.out else None)


if __name__ == "__main__":
    main()
