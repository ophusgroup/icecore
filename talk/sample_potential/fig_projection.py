"""Chart for the slide "Sample: 2D and 3D Atomic Potentials" (fig_projection.png): error of the three 2D methods
against 3D integration (projection_error.json, 200 nm) and GPU time per slice as L40S estimates
(projection_cost_mps.json: smallest and largest estimate over the runs).

Drawn at slide size, 1 inch = 1 inch: its rows line up with the sketches at their left, so build_slides.py places
it at (X0, Y0) with height H, untrimmed.
"""
from __future__ import annotations

import json

import common as C

X0, Y0, W, H = 7.15, 1.40, 6.0, 4.68         # inches on the slide
ROWS = (2.24, 3.30, 4.36, 5.42)              # slide y of the four rows' centres
METHODS = (("stamp", C.BLUE), ("fft", C.GREEN), ("int2d", C.PURPLE), ("int3d", C.ORANGE))
BANDS = (("20A", "20 Å shapes"), ("7A", "7 Å helices"), ("3A", "3 Å side chains"))
DY = 0.175


def cost():
    """{method: {n: (low, high)}} in ms per slice, one L40S."""
    runs = json.loads((C.SLIDES / "projection_cost_mps.json").read_text())["runs"]
    out = {}
    for m, _ in METHODS:
        out[m] = {}
        for n in (4096, 1024):
            v = [x for r in runs for c in r["cases"] if c["n"] == n for x in c["l40s_ms"].get(m, [])]
            out[m][n] = (min(v), max(v))
    return out


def two(v):
    return f"{v:.0f}" if v < 100 else f"{round(v, -1):.0f}"


def main():
    C.apply()
    d = json.loads((C.SLIDES / "projection_error.json").read_text())
    err = {r["n"]: r["error_over_shot"] for r in d["rows"] if round(r["thickness_nm"]) == 200}
    fig = C.plt.figure(figsize=(W, H))
    top, bot = 1.89, 5.82

    def axes(x, w):
        ax = fig.add_axes([x / W, 1 - (bot - Y0) / H, w / W, (bot - top) / H])
        ax.set_ylim(bot, top)
        ax.set_xscale("log")
        ax.set_yticks([])
        ax.spines["left"].set_visible(False)
        ax.grid(axis="y", visible=False)
        ax.xaxis.set_minor_locator(C.plt.NullLocator())
        ax.tick_params(axis="x", labelsize=12, length=0, pad=3)
        for a, b in zip(ROWS[:-1], ROWS[1:]):
            ax.axhline((a + b) / 2 + 0.1, color=C.AXIS, lw=0.8, zorder=1)
        return ax
    ax, bx = axes(1.28, 2.55), axes(4.1, 1.85)
    fig.text(0.02 / W, 1 - 0.10 / H, "Error against 3D integration, 200 nm,\n% of the shot noise of one tilt",
             fontsize=13, va="top", linespacing=1.1)
    fig.text(4.1 / W, 1 - 0.10 / H, "GPU time per slice,\none L40S, estimate", fontsize=13, va="top", linespacing=1.1)
    ax.set_xlim(1e-5, 100)
    ax.set_xticks([1e-4, 1e-2, 1])
    ax.set_xticklabels(["0.0001%", "0.01%", "1%"])
    ax.axvspan(10, 100, color="#f3f3f3", lw=0, zorder=0)
    ax.axvline(10, color=C.INK, lw=1.6, zorder=2)
    for (m, col), yc in zip(METHODS[:3], ROWS):
        k = 0
        for n in (1024, 256):
            for b, name in BANDS:
                if n == 256 and b == "3A":              # past the band limit of 1 A pixels
                    continue
                v = 100 * err[n][m][b]
                y = yc + 0.08 + (k - 2) * DY
                ax.plot(v, y, "o", ms=8, mec=col, mew=1.8, mfc=col if n == 1024 else "white", zorder=4)
                right = v < 0.2
                ax.annotate(f"{float(f'{v:.1g}'):.5f}".rstrip("0").rstrip(".") + "%", (v, y),
                            (9 if right else -9, 0), textcoords="offset points",
                            va="center", ha="left" if right else "right", fontsize=12, color=C.INK)
                ax.annotate(name, (0, y), (-6, 0), xycoords=("axes fraction", "data"), textcoords="offset points",
                            va="center", ha="right", fontsize=12, color=C.INK)
                k += 1
    yc = ROWS[3] + 0.08
    fig.text(0.1 / W, 1 - (yc - 0.3 - Y0) / H, "reference", fontsize=13, va="center", color=C.ORANGE)
    for k, (txt, f) in enumerate((("0.25 Å pixels", True), ("1 Å pixels", False))):
        y = yc + 0.0 + 0.24 * k
        fig.add_artist(C.plt.Line2D([0.2 / W], [1 - (y - Y0) / H], marker="o", ms=8, mec=C.INK2, mew=1.8,
                                    mfc=C.INK2 if f else "white", lw=0))
        fig.text(0.34 / W, 1 - (y - Y0) / H, txt, fontsize=12, va="center")
    ax.text(7, yc - 0.3, "pass line: 10%", fontsize=12, va="center", ha="right")
    t = cost()
    bx.set_xlim(1, 1000)
    bx.set_xticks([1, 10, 100])
    bx.set_xticklabels(["1 ms", "10 ms", "100 ms"])
    for (m, col), yc in zip(METHODS, ROWS):
        for n, dy in ((4096, -0.1), (1024, 0.26)):
            lo, hi = t[m][n]
            y = yc + dy
            bx.plot([lo, hi], [y, y], color=col, lw=5, solid_capstyle="butt", zorder=3)
            bx.plot((lo * hi) ** 0.5, y, "o", ms=8, mec=col, mew=1.8, mfc=col if n == 4096 else "white", zorder=4)
            lab = f"{two(lo)} to {two(hi)} ms"
            right = m in ("stamp", "fft")
            bx.annotate(lab, (hi if right else lo, y), (9 if right else -9, 0), textcoords="offset points",
                        va="center", ha="left" if right else "right", fontsize=12)
    fig.savefig(C.SLIDES / "fig_projection.png", dpi=300)
    print("wrote fig_projection.png", {m: {n: tuple(round(x, 1) for x in v) for n, v in c.items()} for m, c in t.items()})


if __name__ == "__main__":
    main()
