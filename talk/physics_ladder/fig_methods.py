"""The five method drawings of the ladder slide as transparent PNGs, for reuse on other slides.

    ~/data/icecore/env/scene/bin/python fig_methods.py

Same geometry and colors as rung_sketch() in build_physics_ladder.py (lamella 1.5 x 0.88 in at slide
scale), drawn with matplotlib so they can sit on any background. Writes to
Talks/2026_CZI_cryoET/physics_ladder/methods/:

    method_<k>_<slug>.png        drawing and the sample's phase shift (1 + iσV and so on)
    method_<k>_<slug>_named.png  the same with the method name above, in its color
    method_symbols.png           σ, V and the other symbols, defined once for all five

and to talk/physics_ladder/figs/method_icons/<slug>.png: the drawing alone (no name, equation or ΔE label) at the
geometry of deck slide 3 (lamella 2.05 x 1.95 in), 600 px wide, for the column heads of the opening grid.

At 300 dpi, 2.7 in wide, so 0.6 in of transparent margin each side keeps every lamella centred
(the ΔE label of the absorptive drawing needs it).
"""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from pathlib import Path  # noqa: E402

import slide_style as S  # noqa: E402

OUT = S.OUT / "methods"
OUT.mkdir(exist_ok=True)
RUNG = {1: "#257DE0", 2: "#F47230", 3: "#00B894", 4: "#191919", 5: "#6A4CE2"}
GRAY, GRAY2, ICE, ICE_LINE = "#595959", "#8C8C8C", "#D6E6F5", "#2E2D29"
NAME = {1: "Weak phase", 2: "Strong phase", 3: "Single scattering", 4: "Multislice",
        5: "Absorptive multislice"}
SLUG = {1: "weak_phase", 2: "strong_phase", 3: "single_scattering", 4: "multislice", 5: "absorptive_multislice"}
PHASE = {1: r"$1+i\sigma V$", 2: r"$\exp(i\sigma V)$", 3: r"$1+i\sigma{\sum}_n p_n\otimes V_n$",
         4: r"$\exp(i\sigma V_n)$", 5: r"$\exp(i\sigma V_n-\mu_n\Delta z/2)$"}
DASH = {"dash": (0, (4, 3)), "sysDash": (0, (3, 1))}
plt.rcParams.update({"mathtext.fontset": "stix", "font.family": "Arial"})

W, BW, BH, DPI = 2.7, 1.5, 0.88, 300


def line(ax, x0, y0, x1, y1, color, lw, dash=None, arrow=False):
    if arrow:
        ax.annotate("", (x1, y1), (x0, y0), arrowprops=dict(arrowstyle="-|>", color=color, lw=lw,
                                                            mutation_scale=7, shrinkA=0, shrinkB=0))
    else:
        ax.plot([x0, x1], [y0, y1], color=color, lw=lw, ls=DASH.get(dash, "-"), solid_capstyle="butt")


def sketch(ax, i, bx, by, bw=BW, bh=BH, label=True):
    """rung_sketch() of build_physics_ladder.py, in inches with y down."""
    k = bw / 1.5
    for f in (0.2, 0.5, 0.8):
        line(ax, bx + f * bw, by - 0.3, bx + f * bw, by - 0.03, GRAY, 1.25, arrow=True)
    ax.add_patch(Rectangle((bx, by), bw, bh, facecolor=ICE, edgecolor=ICE_LINE, lw=0.75, zorder=0))
    mid = by + bh / 2
    if i in (1, 2):
        for xf in (0.12, 0.88):
            line(ax, bx + xf * bw, by + 0.1, bx + xf * bw, mid - 0.12, GRAY2, 1.0, arrow=True)
            line(ax, bx + xf * bw, by + bh - 0.1, bx + xf * bw, mid + 0.12, GRAY2, 1.0, arrow=True)
        line(ax, bx + 0.02, mid, bx + bw - 0.02, mid, RUNG[i], 3.0)
        return
    if i == 3:
        ys = [by + bh * (j + 1) / 5 for j in range(4)]
        for j, y in enumerate(ys):
            line(ax, bx, y, bx + bw, y, RUNG[3], 0.75, dash="dash")
            xs = bx + (0.25 + 0.3 * j) * k
            line(ax, xs, y, xs + (0.1 + 0.07 * (3 - j)) * k, by + bh, RUNG[3], 1.5)
        return
    ys = [by + bh * (j + 1) / 7 for j in range(6)]
    for y in ys:
        line(ax, bx, y, bx + bw, y, GRAY2, 0.75, dash="dash")
    if i == 5:
        for j, a in enumerate((0.5, 0.36, 0.24, 0.14, 0.07)):
            ax.add_patch(Rectangle((bx + 0.1, by + j * bh / 5), bw - 0.2, bh / 5, facecolor=RUNG[5], alpha=a, lw=0))
        line(ax, bx + 0.95 * k, ys[1], bx + bw + 0.22, by + bh - 0.05, RUNG[5], 1.5, dash="sysDash")
        if label:
            ax.text(bx + bw + 0.1, by + bh - 0.3, r"$\Delta E$", fontsize=14, color=RUNG[5], va="center")
    xa, xb, xc = bx + 0.42 * k, bx + 0.72 * k, bx + 0.5 * k
    ax.plot([xa, xa, xb, xc], [by, ys[1], ys[3], by + bh], color=RUNG[4], lw=1.6, solid_joinstyle="miter")


def canvas(h):
    fig = plt.figure(figsize=(W, h), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(h, 0)
    ax.axis("off")
    return fig, ax


for i in range(1, 6):
    for named in (False, True):
        top = 0.36 if named else 0.0
        h = top + 0.3 + BH + 0.42
        fig, ax = canvas(h)
        if named:
            ax.text(W / 2, 0.2, NAME[i], fontsize=15, fontweight="bold", color=RUNG[i], ha="center", va="center")
        by = top + 0.3
        sketch(ax, i, (W - BW) / 2, by)
        ax.text(W / 2, by + BH + 0.22, PHASE[i], fontsize=15, ha="center", va="center", color="black")
        name = f"method_{i}_{SLUG[i]}" + ("_named" if named else "")
        fig.savefig(OUT / f"{name}.png", transparent=True, dpi=DPI)
        plt.close(fig)
        print(OUT / f"{name}.png")

# the symbols, defined once for all five
fig = plt.figure(figsize=(9.0, 0.62), dpi=DPI)
fig.text(0.5, 0.72, r"$\sigma$: interaction constant ($\sigma V$ in radians),   $V$: projected potential,   "
         r"$n$: slice,   $p_n$: propagation to the exit", fontsize=13, ha="center", va="center")
fig.text(0.5, 0.25, r"$\mu_n$: absorption,   $\Delta z$: slice thickness,   $\Delta E$: energy loss",
         fontsize=13, ha="center", va="center")
fig.savefig(OUT / "method_symbols.png", transparent=True, dpi=DPI)
print(OUT / "method_symbols.png")

# icons for the opening grid: drawing only, as on deck slide 3 (rung_sketch with SBW, SBH = 2.05, 1.95)
ICONS = Path(__file__).resolve().parent / "figs/method_icons"
ICONS.mkdir(parents=True, exist_ok=True)
IBW, IBH, MX, MTOP, MBOT = 2.05, 1.95, 0.3, 0.32, 0.06
for i in range(1, 6):
    w, h = IBW + 2 * MX, MTOP + IBH + MBOT
    fig = plt.figure(figsize=(w, h), dpi=DPI)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, w)
    ax.set_ylim(h, 0)
    ax.axis("off")
    sketch(ax, i, MX, MTOP, IBW, IBH, label=False)
    fig.savefig(ICONS / f"{SLUG[i]}.png", transparent=True, dpi=600 / w)
    plt.close(fig)
    print(ICONS / f"{SLUG[i]}.png")
