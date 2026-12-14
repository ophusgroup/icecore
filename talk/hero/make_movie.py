"""Movie of the thickness sweep, thin to thick, plus a still frame for the slide.

    python make_movie.py [TAG] [--hold 1.5] [--end 2.5] [--fade 0] [--fps 30] [--bin 4] [--lowpass 20]

Each frame shows, for one lamella thickness: a side view of the lamella to scale (beam vertical, mid-plane
dashed), the noise-free zero-loss image of the full field, and the same image at 3 e/A^2 (one tilt).
Only the simulated thicknesses are shown (hard cuts by default). --fade > 0 crossfades between them; the
blended frames are a display transition, not simulations.
Needs ffmpeg with libx264. Writes $HERO_FIGS/hero_sweep.mp4 and hero_sweep_still.png (the first frame,
for the slide; insert the mp4 over it in PowerPoint).
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import common as C  # noqa: E402
import panels as P  # noqa: E402

DEFAULT_TAG = "cell1000s_rowc"
W, H, DPI = 1920, 940, 100           # about the free area of a slide under its title
BEAM = "#257de0"


def frame(plt, k, thick, rows, lims, px, extent_A, dose, focus):
    fig = plt.figure(figsize=(W / DPI, H / DPI), dpi=DPI)
    S = 760                                  # panel size, px
    top = 120
    x_side, x1, x2 = 70, 330, 1110
    t = thick[k]

    def axes(x, y, w, h):
        return fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H])

    # side view of the lamella, to scale: S px for the thickest lamella
    s = S / max(thick)
    ax = axes(x_side, top, 200, S)
    ax.set_xlim(0, 200)
    ax.set_ylim(S, 0)
    ax.axis("off")
    wl = extent_A * s
    h = t * s
    ax.add_patch(plt.Rectangle((100 - wl / 2, S / 2 - h / 2), wl, h, facecolor="#e3e8ee", edgecolor="#9aa5b1",
                               lw=1.5))
    ax.plot([100 - wl / 2 - 30, 100 + wl / 2 + 30], [S / 2, S / 2], color="#9aa5b1", lw=1.2, ls=(0, (4, 3)))
    ax.text(100, S / 2 + 18, "mid-plane", ha="center", va="top", fontsize=15, color=C.INK2) if h < 40 else None
    fig.text((x_side + 100) / W, 1 - (top - 75) / H, f"{t / 10:g} nm", ha="center", va="center", fontsize=40,
             color=C.INK)
    # beam arrow, ending on the top face of the lamella
    y_face = top + S / 2 - h / 2 - 4
    fig.add_artist(plt.Line2D([(x_side + 100) / W] * 2, [1 - (y_face - 48) / H, 1 - (y_face - 12) / H],
                              color=BEAM, lw=2.5))
    fig.add_artist(plt.Polygon([[(x_side + 100 - 8) / W, 1 - (y_face - 16) / H], [(x_side + 100 + 8) / W,
                                1 - (y_face - 16) / H], [(x_side + 100) / W, 1 - y_face / H]],
                               closed=True, color=BEAM, transform=fig.transFigure))
    for x, d, lab in ((x1, None, "no noise"), (x2, dose, f"shot noise of one tilt, {dose:g} e/Å²")):
        ax = axes(x, top, S, S)
        img = rows[d][k]
        ax.imshow(img.T, cmap="gray", vmin=-lims[d], vmax=lims[d], origin="lower", interpolation="lanczos")
        C.clean_axis(ax)
        fig.text((x + S / 2) / W, 1 - (top - 64) / H, lab, ha="center", va="center", fontsize=28, color=C.INK)
        fig.text((x + S / 2) / W, 1 - (top - 22) / H, focus, ha="center", va="center", fontsize=17, color=C.INK2)
        if d is None:       # scale bar under the panel, right-aligned, label to its left
            L = 20 * 10.0 / (px * img.shape[0]) * S
            yb = top + S + 26
            fig.add_artist(plt.Line2D([(x + S - L) / W, (x + S) / W], [1 - yb / H] * 2, color=C.INK, lw=5,
                                      solid_capstyle="butt"))
            fig.text((x + S - L - 14) / W, 1 - yb / H, "20 nm", ha="right", va="center", fontsize=22,
                     color=C.INK)
    return fig


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tag", nargs="?", default=DEFAULT_TAG)
    ap.add_argument("--hold", type=float, default=1.5, help="seconds per thickness (0.3 suits a 31-step run)")
    ap.add_argument("--end", type=float, default=2.5, help="extra seconds on the last frame")
    ap.add_argument("--fade", type=float, default=0.0, help="crossfade seconds between thicknesses")
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--bin", type=int, default=4)
    ap.add_argument("--lowpass", type=float, default=20.0)
    ap.add_argument("--dose", type=float, default=C.TILT_DOSE)
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    if shutil.which("ffmpeg") is None:
        sys.exit("ffmpeg not found")
    plt = C.style(20)
    rows, thick, px = P.full_field(a.tag, (None, a.dose), a.bin, a.lowpass, all_thick=True)
    lims = {d: C.symmetric_limit(rows[d]) for d in rows}
    meta = C.load_meta(a.tag)
    extent, focus = meta["extent"], C.defocus_label(meta)
    out = Path(a.out) if a.out else C.FIGS / ("hero_sweep.mp4" if a.tag == DEFAULT_TAG else f"hero_sweep_{a.tag}.mp4")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        stills = []
        for k in range(len(thick)):
            fig = frame(plt, k, thick, rows, lims, px, extent, a.dose, focus)
            p = td / f"key_{k}.png"
            fig.savefig(p, dpi=DPI)
            plt.close(fig)
            stills.append(p)
        shutil.copy(stills[0], out.with_name(out.stem + "_still.png"))
        shutil.copy(stills[-1], out.with_name(out.stem + "_still_last.png"))
        # frame sequence: hold each key frame, optional linear crossfade to the next; raw RGB piped to ffmpeg
        from PIL import Image
        keys = [np.asarray(Image.open(p).convert("RGB"), dtype=np.float32) for p in stills]
        hh, ww = keys[0].shape[:2]
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{ww}x{hh}",
               "-framerate", str(a.fps), "-i", "-", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
               "-preset", "slow", "-movflags", "+faststart", str(out)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        n_hold, n_fade = int(round(a.hold * a.fps)), int(round(a.fade * a.fps))
        i = 0
        for k, im in enumerate(keys):
            n = n_hold + (int(round(a.end * a.fps)) if k == len(keys) - 1 else 0)
            b = im.astype(np.uint8).tobytes()
            for _ in range(n):
                proc.stdin.write(b)
                i += 1
            if k < len(keys) - 1:
                for f in range(1, n_fade + 1):
                    w = f / (n_fade + 1)
                    proc.stdin.write(((1 - w) * im + w * keys[k + 1]).astype(np.uint8).tobytes())
                    i += 1
        proc.stdin.close()
        if proc.wait() != 0:
            sys.exit("ffmpeg failed")
    print("wrote", out, f"({i} frames, {i / a.fps:.1f} s)")


if __name__ == "__main__":
    main()
