"""Zoom on the reference targets at the mid-plane, for every lamella thickness.

    python fig_zoom.py [TAG] [--bin 2] [--lowpass 20] [--alone TARGET_TAG] [--no-outline] [--doses none 3 ...] [--targets ribosome_80S proteasome_20S]

For each target: the first column is the projected model of the target alone (target_models.py, a guide to
where it sits, no optics), then the zero-loss image at each thickness. One grey scale per row, shared by all
thicknesses (99.5th percentile of |c| pooled over the row). Writes $HERO_FIGS/fig_zoom.png.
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
NAMES = {"ribosome_80S": "ribosome", "proteasome_20S": "proteasome", "nucleosome": "nucleosome"}
OUTLINE = "#f47230"


def footprint(mod, blur_A=8.0, level=0.15):
    """Smoothed projection of the target alone, for an outline at `level` of its maximum."""
    pm = mod["proj"].astype(float)
    n, px = pm.shape[0], float(mod["pixel"])
    q = np.fft.fftfreq(n, d=px)
    g = np.exp(-2 * np.pi ** 2 * blur_A ** 2 * (q[:, None] ** 2 + q[None, :] ** 2))
    sm = np.fft.ifft2(np.fft.fft2(pm) * g).real
    return sm / sm.max(), level
BAR = {"ribosome_80S": 10, "proteasome_20S": 10, "nucleosome": 5}


def draw(tag, targets, doses, b=2, lowpass=20.0, panel=1.5, out=None, outline=True, alone=None):
    """alone: tag of a rendered target-only run (target in water only); adds a noise-free row
    'alone in ice' for every target that run contains."""
    plt = C.style(14)
    thick = P.pick(C.load_meta(tag), None)
    focus = C.defocus_label(C.load_meta(tag))
    ncol = len(thick) + 1
    gap, sep, left, top = 0.05, 0.22, 1.25, 0.60
    alone_targets = set()
    if alone:
        alone_targets = {t["name"] for t in C.load_meta(alone)["targets"]} & set(targets)
        alone_targets &= {n for n in targets if (C.cache_dir(alone) / "meta.json").exists()}
    rows_per = {name: [(tag, d) for d in doses] + ([(alone, None)] if name in alone_targets else [])
                for name in targets}
    nrow = sum(len(r) for r in rows_per.values())
    W = left + ncol * panel + (ncol - 1) * gap + 0.12 + 0.02
    H = top + nrow * panel + (nrow - len(targets)) * gap + (len(targets) - 1) * sep + 0.02
    fig = plt.figure(figsize=(W, H))
    y = H - top
    for k, name in enumerate(targets):
        mod = np.load(C.cache_dir(tag) / f"model_{name}.npz")
        size = float(mod["size"])
        rows, _, px = P.zooms(tag, name, size, doses, b, lowpass)
        fp, lev = footprint(mod)
        spec = rows_per[name]
        for i, (tg_, d) in enumerate(spec):
            if tg_ != tag:
                rows_alone, _, _ = P.zooms(tg_, name, size, (None,), b, lowpass)
                row = rows_alone[None]
            else:
                row = rows[d]
            y -= panel
            v = C.symmetric_limit(row)
            for j in range(ncol):
                x = left + j * (panel + gap) + (0.12 if j > 0 else 0.0)
                ax = fig.add_axes([x / W, y / H, panel / W, panel / H])
                C.clean_axis(ax)
                if j == 0:
                    if i == 0:
                        pm = mod["proj"]
                        ax.imshow(pm.T, cmap="gray_r", vmin=0, vmax=np.percentile(pm, 99.7), origin="lower",
                                  interpolation="lanczos", extent=[0, size, 0, size])
                        C.scale_bar(ax, size, 1.0, BAR.get(name, 10), size=11, color=C.INK)
                        if k == 0:
                            ax.text(0.5, 1.0 + 0.27 / panel, "model", transform=ax.transAxes, ha="center",
                                    va="bottom", fontsize=16)
                    else:
                        ax.axis("off")
                    continue
                img = row[j - 1]
                ax.imshow(img.T, cmap="gray", vmin=-v, vmax=v, origin="lower", interpolation="lanczos",
                          extent=[0, size, 0, size])
                if outline:
                    xs = (np.arange(fp.shape[0]) + 0.5) * float(mod["pixel"])
                    ax.contour(xs, xs, fp.T, levels=[lev], colors=OUTLINE, linewidths=1.0,
                               linestyles=[(0, (3, 2))], alpha=0.9)
                    ax.set_xlim(0, size)
                    ax.set_ylim(0, size)
                if k == 0 and i == 0:
                    ax.text(0.5, 1.0 + 0.27 / panel, f"{thick[j - 1] / 10:g} nm", transform=ax.transAxes,
                            ha="center", va="bottom", fontsize=16)
                    ax.text(0.5, 1.0 + 0.06 / panel, focus, transform=ax.transAxes, ha="center", va="bottom",
                            fontsize=10, color=C.INK2)
            if tg_ != tag:
                dl = "alone in ice"
            elif len(spec) > 1 and len(doses) == 1:
                dl = "in the cell"
            elif len(doses) > 1:
                dl = P.dose_label(d)
            else:
                dl = ""
            lab = NAMES.get(name, name) + ("\n" + dl if dl else "") if i == 0 else dl
            fig.text((left - 0.12) / W, (y + panel / 2) / H, lab, ha="right", va="center", fontsize=14,
                     linespacing=1.3)
            y -= gap if i < len(spec) - 1 else 0.0
        y -= sep
    out = out or C.FIGS / ("fig_zoom.png" if tag == DEFAULT_TAG else f"fig_zoom_{tag}.png")
    fig.savefig(out, dpi=300)
    print("wrote", out, f"({W:.2f} x {H:.2f} in)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", nargs="?", default=DEFAULT_TAG)
    ap.add_argument("--bin", type=int, default=2)
    ap.add_argument("--lowpass", type=float, default=20.0)
    ap.add_argument("--no-outline", action="store_true")
    ap.add_argument("--alone", default=None, help="rendered target-only tag, adds a row 'alone in ice'")
    ap.add_argument("--panel", type=float, default=1.5)
    ap.add_argument("--doses", nargs="+", default=["none"])
    ap.add_argument("--targets", nargs="+", default=["ribosome_80S", "proteasome_20S"])
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    doses = [None if d == "none" else float(d) for d in a.doses]
    draw(a.tag, a.targets, doses, a.bin, a.lowpass, a.panel, Path(a.out) if a.out else None,
         not a.no_outline, a.alone)


if __name__ == "__main__":
    main()
