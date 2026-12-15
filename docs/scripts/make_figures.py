"""Draw the figures that exist only as PowerPoint shapes in the talk, and the
trade-off tables, from the JSON files in this repository.

    .venv/bin/python scripts/make_figures.py

Sources: talk/recommendations/numbers.json (error over shot noise, spectra,
times), talk/synthesis/grid_numbers.json (thickness at each pass line),
talk/synthesis/error_table.json (solvent noise) and
talk/tilt_geometry/numbers.json.
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import Arc, Polygon, Rectangle
from PIL import Image

REPO = Path(__file__).resolve().parents[2]
OUT = REPO / "docs" / "assets" / "figures"
PARTS = REPO / "docs" / "tradeoffs" / "tables"
NUM = json.loads((REPO / "talk/recommendations/numbers.json").read_text())
GRID = json.loads((REPO / "talk/synthesis/grid_numbers.json").read_text())
ERR = json.loads((REPO / "talk/synthesis/error_table.json").read_text())

INK, GREY, LIGHT = "#191919", "#666666", "#e4e4e4"
METHOD = {1: ("weak phase", "#257de0"), 2: ("strong phase", "#f47230"),
          3: ("single scattering", "#00a383"), 4: ("multislice", "#191919")}
BANDS = {"20A": ("20 Å shapes", "#257de0"), "7A": ("7 Å helices, sheets", "#00a383"),
         "3A": ("3 Å side chains", "#f47230")}
T = np.array(NUM["thickness_nm"])
SHOT = np.array(NUM["shot_rel_vacuum"])
L = NUM["attenuation_length_nm"]

plt.rcParams.update({
    "font.family": "sans-serif", "font.sans-serif": ["Arial", "Helvetica", "DejaVu Sans"],
    "font.size": 12, "axes.spines.top": False, "axes.spines.right": False,
    "axes.edgecolor": "#b0b0b0", "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": GREY, "ytick.color": GREY, "axes.titlesize": 12.5, "legend.frameon": False,
    "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
})


def save(fig, name):
    p = OUT / name
    fig.savefig(p, dpi=200, facecolor="white")
    plt.close(fig)
    Image.open(p).convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT,
                                          dither=Image.Dither.NONE).save(p, optimize=True)
    print(f"{p.stat().st_size / 1000:7.0f} kB  {name}")


def thickness(ax):
    ax.set_xscale("log")
    ax.set_xticks(T)
    ax.set_xticklabels([f"{t:.0f}" for t in T])
    ax.minorticks_off()
    ax.set_xlabel("lamella thickness (nm)")
    ax.grid(axis="x", color=LIGHT, lw=0.8)


def shot_noise():
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.1), gridspec_kw=dict(wspace=0.3))
    a = ax[0]
    t = np.linspace(0, 820, 200)
    a.plot(t, np.exp(t / L), color="#a31f1f", lw=2, label=f"exp($t$ / $L$),  $L$ = {L:.0f} nm")
    a.plot(T, SHOT, "o", color=INK, ms=7, label="benchmark lamellae")
    a.axhline(1, color="#999999", lw=1, ls="--")
    a.text(800, 0.85, "no sample", ha="right", va="top", color=GREY, fontsize=11)
    a.text(205, 2.9, f"{SHOT[3]:.1f}×", ha="center")
    a.text(770, SHOT[5], f"{SHOT[5]:.1f}×", ha="right", va="center")
    a.set(xlabel="lamella thickness $t$ (nm)", ylabel="shot noise power, no sample = 1",
          ylim=(0, 20), xlim=(0, 830), yticks=(0, 5, 10, 15, 20), title="Shot noise of one tilt, 3 e/Å², zero-loss image")
    a.legend(loc="upper left")
    b = ax[1]
    n = np.logspace(0, 4, 50)
    eps = NUM["protein_20S"]["map3"]["3A"]
    b.loglog(n, 1 / n, color=INK, lw=2)
    b.loglog(n, 0.1 / n, color=INK, lw=2, ls="--")
    b.axhline(eps, color="#a31f1f", lw=2)
    b.plot([0.1 / eps] * 2, [1e-6, eps], color="#a31f1f", lw=1.2, ls=":")
    b.text(40, 0.045, "noise power of the average, 1 / $N$", fontsize=11)
    b.text(1.2, 3.3e-5, "pass line, 10% / $N$", fontsize=11)
    b.annotate("", xy=(260, 3.8e-4), xytext=(60, 5e-5), arrowprops=dict(arrowstyle="-", color=GREY, lw=0.8))
    b.text(11000, eps * 1.35, "model error, same\nin every particle", color="#a31f1f", fontsize=11, ha="right", va="bottom")
    b.text(0.1 / eps * 0.82, 2.2e-6, f"passes to\n$N$ ≈ {0.1 / eps:.0f}", color="#a31f1f", fontsize=11, ha="right")
    b.set(xlabel="particles averaged, $N$", ylabel="power / shot noise power of one tilt",
          xlim=(1, 1.4e4), ylim=(1e-6, 1.5), title="Example: 20S proteasome as a 3 Å map")
    b.set_xticks([1, 10, 100, 1000, 10000])
    b.set_xticklabels(["1", "10", "100", "1,000", "10,000"])
    b.minorticks_off()
    fig.subplots_adjust(left=0.07, right=0.985, top=0.92, bottom=0.14)
    save(fig, "shot-noise.png")


def scoring():
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.3), gridspec_kw=dict(wspace=0.42))
    a = ax[0]
    s = NUM["spectrum_200"]
    q = np.array(s["q"])
    m = (q > 1 / 45) & (q < 1 / 2.45)
    for r in (1, 2, 3, 4):
        y = np.array(s[f"r{r}"])
        k = np.ones(3) / 3
        a.plot(q[m], np.convolve(y, k, "same")[m], color=METHOD[r][1], lw=1.8, label=METHOD[r][0])
    for b, (name, col) in BANDS.items():
        lo, hi = NUM["bands"][b]
        a.axvspan(lo, hi, color=col, alpha=0.12, lw=0)
        a.text(np.sqrt(lo * hi), 22, name.replace(" ", "\n", 2).replace("\n", " ", 1), color=col, ha="center",
               va="top", fontsize=10.5)
    a.axhline(1, color=INK, lw=1.2)
    a.axhline(0.1, color=INK, lw=1.2, ls="--")
    a.text(1 / 2.35, 1, "shot noise\nof one tilt", va="center", fontsize=10)
    a.text(1 / 2.35, 0.1, "10%", va="center", fontsize=10.5)
    a.set(xscale="log", yscale="log", ylim=(8e-6, 30), xlim=(1 / 45, 1 / 2.42), xlabel="resolution (Å)",
          ylabel="error / shot noise of one tilt", title="Error spectra, 200 nm lamella")
    d = [40, 20, 10, 7, 5, 3]
    a.set_xticks([1 / x for x in d])
    a.set_xticklabels([str(x) for x in d])
    a.minorticks_off()
    a.legend(loc="center right", fontsize=10.5, bbox_to_anchor=(1.0, 0.36), labelspacing=0.3)
    b = ax[1]
    b.plot(T, SHOT, "-o", color=INK, lw=2)
    b.plot(T, 0.1 * SHOT, "--", color=INK, lw=1.6)
    b.plot(T, 0.001 * SHOT, ":", color=INK, lw=1.6)
    for r in (1, 4):
        b.plot(T, np.array(NUM["err_over_shot"][f"r{r}"]["20A"]) * SHOT, "-o", color=METHOD[r][1] if r == 1 else "#6a4ce2", lw=2)
    b.text(24, 2.4, "shot noise of one tilt, exp($t$ / $L$)", fontsize=10.5)
    b.text(24, 0.2, "10% pass line, one tilt", fontsize=10.5)
    b.text(24, 2.1e-3, "10% / 100, average of 100", fontsize=10.5)
    b.text(62, 0.022, "weak phase", color=METHOD[1][1], fontsize=10.5)
    b.text(215, 4e-5, "multislice", color="#6a4ce2", fontsize=10.5)
    b.set(yscale="log", ylim=(8e-7, 60), ylabel="power, shot noise with no sample = 1",
          title="Errors for 20 Å shapes against thickness")
    thickness(b)
    fig.subplots_adjust(left=0.075, right=0.985, top=0.92, bottom=0.13)
    save(fig, "scoring.png")


def method_errors():
    """Error over shot noise of each method, from numbers.json (band error
    power divided by the shot noise power of one tilt at that thickness)."""
    fig, ax = plt.subplots(1, 3, figsize=(10, 4.0), sharey=True, gridspec_kw=dict(wspace=0.08))
    for a, (b, (name, _)) in zip(ax, BANDS.items()):
        for r in (1, 2, 3, 4):
            a.plot(T, NUM["err_over_shot"][f"r{r}"][b], "-o", ms=5, lw=2, color=METHOD[r][1], label=METHOD[r][0])
        a.axhline(0.1, color=INK, lw=1.3, ls="--")
        a.set(yscale="log", ylim=(1e-7, 5), title=name)
        thickness(a)
        a.tick_params(axis="x", labelsize=10.5)
    ax[0].text(26, 0.14, "10% pass line", fontsize=10.5)
    ax[0].set_ylabel("error / shot noise of one tilt")
    h, lab = ax[0].get_legend_handles_labels()
    fig.legend(h, lab, loc="lower center", ncol=4, bbox_to_anchor=(0.53, 0.0))
    fig.subplots_adjust(left=0.08, right=0.99, top=0.92, bottom=0.235)
    save(fig, "method-errors.png")


# talk/water: continuum water (row b) against atomic water (row c), bonding
# correction, and united-atom water against explicit water at 25 and 100 nm
# (talk/water/README.md)
CONTRAST = {"20A": [4.3e-5, 1.7e-4, 7.6e-4, 7.9e-3, 2.6e-2, 4.0e-2],
            "7A": [3.2e-5, 8.2e-5, 3.2e-4, 2.0e-3, 7.1e-3, 1.2e-2],
            "3A": [2.1e-5, 6.5e-5, 2.2e-4, 1.2e-3, 4.0e-3, 6.1e-3]}
UNITED = {"20A": [4.6e-4, 2.2e-3], "7A": [2.3e-3, 7.5e-3], "3A": [4.2e-3, 1.3e-2]}


def water_errors():
    fig, ax = plt.subplots(1, 2, figsize=(10, 4.4), sharey=True, gridspec_kw=dict(wspace=0.08))
    shot = np.array(ERR["shot"])
    for b, (name, col) in BANDS.items():
        solv = np.array([s[b] for s in ERR["solvent"]]) / shot
        ax[0].plot(T, solv, "-o", color=col, lw=2, label=name)
        ax[0].plot([25, 100], UNITED[b], "s", color=col, mfc="white", mew=1.8, ms=7)
        ax[1].plot(T, CONTRAST[b], "-o", color=col, lw=2)
    for a in ax:
        a.axhline(0.1, color=INK, lw=1.3, ls="--")
        a.set(yscale="log", ylim=(1e-5, 3))
        a.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1])
        a.set_yticklabels(["0.01%", "0.1%", "1%", "10%", "100%"])
        thickness(a)
    for n, y in ((100, 1e-3), (1000, 1e-4)):
        ax[1].axhline(y, color=GREY, lw=1, ls=":")
        ax[1].text(800, y * 0.86, f"pass line, average of {n:,}", fontsize=10.5, color=GREY, ha="right", va="top")
    ax[1].text(26, 0.125, "pass line, one tilt", fontsize=10.5)
    ax[0].text(26, 0.75, "circles: solvent noise, which\ncontinuum water misses", fontsize=10.5)
    ax[0].text(125, 4e-3, "squares: united-atom water\nagainst explicit water", fontsize=10.5, va="center")
    ax[0].set_title("Differs in every particle, averages out")
    ax[1].set_title("The same in every particle, stays in the average")
    ax[0].set_ylabel("error, % of the shot noise of one tilt")
    ax[0].legend(loc="lower right", fontsize=10.5)
    fig.subplots_adjust(left=0.085, right=0.99, top=0.92, bottom=0.13)
    save(fig, "water-errors.png")


def recommendation():
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.9), gridspec_kw=dict(wspace=0.78))
    i = int(np.argmin(abs(T - 200)))
    hpc, pro = NUM["hpc"]["200"], NUM["protein_20S"]
    rows = [(METHOD[r][0], {b: NUM["err_over_shot"][f"r{r}"][b][i] for b in BANDS}, f"{hpc[f'rung{r}_s']:.1f} s" if r < 3 else f"{hpc[f'rung{r}_s']:.0f} s")
            for r in (1, 2, 3, 4)]
    ms = pro["build_l40s_ms"]
    prot = [("united atom", pro["ua"], f"{ms['ua']:.0f} ms"), ("3 Å density map", pro["map3"], f"{ms['map3']:.1f} ms"),
            ("1 bead per residue", pro["beads"], f"{ms['beads']:.0f} ms")]
    for a, rr, title, head in ((ax[0], rows, "Forward model, 200 nm lamella", "image"),
                               (ax[1], prot, "Protein model, one 20S proteasome", "build")):
        for k, (name, e, cost) in enumerate(rr):
            for j, (b, (_, col)) in enumerate(BANDS.items()):
                a.plot(e[b], k + (j - 1) * 0.16, "o", color=col, ms=8)
            a.axhline(k, color=LIGHT, lw=1, zorder=0)
            a.text(1.04, k, cost, transform=a.get_yaxis_transform(), va="center")
        a.text(1.04, -0.62, f"{head}, one\nL40S (est.)", transform=a.get_yaxis_transform(), va="bottom", fontsize=10, color=GREY)
        a.axvline(0.1, color=INK, lw=1.3, ls="--")
        a.axvline(0.001, color=INK, lw=1.1, ls=":")
        a.text(0.1, -0.62, "10%", ha="center", va="bottom", fontsize=10.5)
        a.text(0.001, -0.62, "10% / 100", ha="center", va="bottom", fontsize=10.5)
        a.set(xscale="log", xlim=(1e-5, 3), ylim=(len(rr) - 0.5, -0.6), xlabel="error / shot noise of one tilt")
        a.set_title(title, pad=30)
        a.set_yticks(range(len(rr)))
        a.set_yticklabels([r[0] for r in rr], color=INK)
        a.tick_params(axis="y", length=0)
        a.spines["left"].set_visible(False)
    h = [plt.Line2D([], [], marker="o", ls="", color=c, ms=8, label=n) for n, c in BANDS.values()]
    fig.legend(handles=h, loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.01))
    fig.subplots_adjust(left=0.135, right=0.9, top=0.82, bottom=0.25)
    save(fig, "recommendations.png")


def tilt_geometry():
    """200 nm lamella at 60 degrees, to scale (nm), from talk/tilt_geometry."""
    d = json.loads((REPO / "talk/tilt_geometry/numbers.json").read_text())["headline"]
    X, Y = (1000 * v for v in d["lamella_um"])
    th, t = np.radians(60), 200.0
    W = Y                                       # field plus margins of the contrast transfer function
    D = W * np.tan(th) + t / np.cos(th)
    fig, ax = plt.subplots(figsize=(6.4, 5.6))
    ax.add_patch(Rectangle((-W / 2, -D / 2), W, D, fc="#dcebfb", ec="#7fa6d0", lw=1.2))
    c, s = np.cos(th), np.sin(th)
    R = np.array([[c, -s], [s, c]])
    box = np.array([[-X / 2, -t / 2], [X / 2, -t / 2], [X / 2, t / 2], [-X / 2, t / 2]]) @ R.T
    ax.add_patch(Polygon(box * [-1, 1], fc="#8c8c8c", ec="#4d4d4d", alpha=0.55, lw=1.2))
    ax.plot(0, 0, "o", color=INK, ms=5)
    ax.annotate("tilt axis", (0, 0), (-W / 2 - 60, -60), ha="right", va="center", arrowprops=dict(arrowstyle="-", color=GREY))
    h = t / np.cos(th)
    x0 = -150
    yc = -x0 * np.tan(th)
    ax.annotate("", (x0, yc - h / 2), (x0, yc + h / 2), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.4))
    ax.annotate(f"{h:.0f} nm along\nthe beam", (x0, yc), (-W / 2 - 60, yc), ha="right", va="center", arrowprops=dict(arrowstyle="-", color=GREY))
    for x in (-150, 0, 150):
        ax.annotate("", (x, D / 2 + 30), (x, D / 2 + 210), arrowprops=dict(arrowstyle="-|>", color="#257de0", lw=1.8))
    ax.text(230, D / 2 + 120, "300 kV beam", color="#257de0", va="center")
    ax.annotate("", (-W / 2, -D / 2 - 70), (W / 2, -D / 2 - 70), arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text(0, -D / 2 - 170, f"800 nm field plus margins, {W / 1000:.2f} µm", ha="center")
    ax.annotate("", (-W / 2 - 560, -D / 2), (-W / 2 - 560, D / 2), arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text(-W / 2 - 590, 0, f"{D / 1000:.2f} µm", ha="right", va="center")
    e = np.array([np.cos(th), np.sin(th)])
    nrm = np.array([np.sin(th), np.cos(th)])
    p = (np.array([-e[0], e[1]]) * X / 2 + nrm * (t / 2 + 80), np.array([e[0], -e[1]]) * X / 2 + nrm * (t / 2 + 80))
    ax.annotate("", p[0], p[1], arrowprops=dict(arrowstyle="<->", color=INK))
    ax.text(*(nrm * (t / 2 + 130) + [180, 60]), f"lamella, {X / 1000:.2f} µm", rotation=-60, ha="center", va="center", rotation_mode="anchor")
    ax.text(X / 2 * e[0] - 270, -X / 2 * e[1] + 40, "60°", va="bottom", ha="right")
    ax.add_patch(Arc((X / 2 * e[0], -X / 2 * e[1]), 420, 420, theta1=120, theta2=180, color=GREY))
    ax.set_aspect("equal")
    ax.set_xlim(-W / 2 - 950, W / 2 + 520)
    ax.set_ylim(-D / 2 - 260, D / 2 + 260)
    ax.axis("off")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    save(fig, "tilt-geometry.png")


def nested():
    """Lamellae nested about the mid-plane of one 800 nm model, to scale."""
    fig, ax = plt.subplots(figsize=(4.2, 4.6))
    shades = plt.cm.Blues(np.linspace(0.08, 0.62, 6))
    w = 320
    for t, c in zip(T[::-1], shades):
        ax.add_patch(Rectangle((-w / 2, -t / 2), w, t, fc=c, ec="#5f7f9f", lw=0.9))
    for t, y in zip(T[::-1], (395, 200, 120, 60, 5, -55)):
        ax.annotate(f"{t:.0f} nm", (w / 2, t / 2 if t > 25 else 0), (w / 2 + 70, y), va="center",
                    arrowprops=dict(arrowstyle="-", color="#999999", lw=0.8))
    ax.plot([-w / 2 - 30, w / 2 + 30], [0, 0], color=INK, lw=1.2, ls="--")
    ax.text(-w / 2 - 40, 0, "mid-plane", ha="right", va="center")
    ax.annotate("", (0, 405), (0, 510), arrowprops=dict(arrowstyle="-|>", color=INK, lw=1.6))
    ax.text(20, 470, "300 kV")
    ax.set_xlim(-400, 400)
    ax.set_ylim(-420, 530)
    ax.set_aspect("equal")
    ax.axis("off")
    fig.subplots_adjust(left=0, right=1, top=1, bottom=0)
    save(fig, "nested-lamellae.png")


def band_limits():
    """Band limits of three conventions at 0.25 A pixels, 300 kV, to scale with the aperture (mrad)."""
    lam, dx = 0.019687, 0.25
    ny = 1000 * lam / (2 * dx)
    fig, ax = plt.subplots(figsize=(5.6, 5.0))
    a = np.linspace(0, 2 * np.pi, 200)
    ax.add_patch(Rectangle((-ny, -ny), 2 * ny, 2 * ny, fc="#f4f4f4", ec=INK, lw=1.6))
    ax.plot(2 / 3 * ny * np.cos(a), 2 / 3 * ny * np.sin(a), color=METHOD[1][1], lw=2.2)
    ax.add_patch(Rectangle((-ny / 2, -ny / 2), ny, ny, fc="none", ec=METHOD[3][1], lw=2.2))
    ax.fill(10 * np.cos(a), 10 * np.sin(a), color=METHOD[2][1], alpha=0.35, lw=0)
    ax.text(0, 0, "objective\naperture\n10 mrad", ha="center", va="center", fontsize=9.5)
    for y, t, c in ((ny - 4.5, f"$k$ = 1, no limit, {ny:.0f} mrad", INK), (2 / 3 * ny + 1.8, f"$k$ = 2/3, round, {2 / 3 * ny:.0f} mrad", METHOD[1][1]),
                    (ny / 2 - 4, f"$k$ = 1/2, square, {ny / 2:.0f} mrad", METHOD[3][1])):
        ax.text(0, y, t, color=c, ha="center", va="bottom" if c != METHOD[3][1] else "center", fontsize=11)
    ax.set(aspect="equal", xlim=(-ny - 2, ny + 2), ylim=(-ny - 2, ny + 2), xlabel="scattering angle, x (mrad)", ylabel="scattering angle, y (mrad)",
           xticks=(-30, -20, -10, 0, 10, 20, 30), yticks=(-30, -20, -10, 0, 10, 20, 30))
    for sp in ("left", "bottom"):
        ax.spines[sp].set_visible(False)
    fig.subplots_adjust(left=0.13, right=0.98, top=0.98, bottom=0.11)
    save(fig, "band-limit-conventions.png")


def slice_split():
    """Sketch: the potential of one atom along the beam, put in one slice (2D methods) or split at the slice faces (3D)."""
    fig, axes = plt.subplots(1, 2, figsize=(6.4, 3.1))
    z = np.linspace(0, 3, 400)                          # in slices, beam down
    v = 1 / (1 + ((z - 1.35) / 0.33) ** 2)
    for ax, title, share in ((axes[0], "2D lookup table and 2D FFT", (0, 0.5, 0)), (axes[1], "3D integration", (0.28, 0.5, 0.1))):
        for k, a in enumerate(share):
            ax.add_patch(Rectangle((-0.15, k), 1.3, 1, fc="white", ec=GREY, lw=1.2))
            ax.add_patch(Rectangle((-0.15, k), 1.3, 1, fc=METHOD[1][1], alpha=a, lw=0))
            ax.text(1.22, k + 0.5, f"slice {k + 1}", va="center", fontsize=10.5, color=INK)
        ax.plot(v, z, color=INK, lw=2.2)
        ax.set(xlim=(-0.2, 1.75), ylim=(3.1, -0.1), title=title)
        ax.title.set_fontsize(11.5)
        ax.axis("off")
    fig.subplots_adjust(left=0.11, right=0.99, top=0.88, bottom=0.02, wspace=0.12)
    axes[0].annotate("", xy=(-0.1, 0.62), xytext=(-0.1, 0.92), xycoords="axes fraction", arrowprops=dict(arrowstyle="->", color=INK, lw=1.4))
    axes[0].text(-0.1, 0.56, "beam", transform=axes[0].transAxes, ha="center", va="top", fontsize=10, color=INK)
    save(fig, "potential-slices.png")


HEAD = "% Made by scripts/make_figures.py from the JSON files in talk/synthesis. Do not edit.\n\n"
ROWS = [("c", "Atomic proteins, atomic water"), ("b", "Atomic proteins, continuum water"),
        ("a", "Coarse-grained proteins, continuum water")]
COLS = ["Weak phase", "Strong phase", "Single scattering", "Multislice", "Absorptive multislice"]


def cell(v):
    t, flag = v["t"], v["flag"]
    if flag == ">":
        return f'<td class="t3">≥{t:.0f} nm</td>'
    if flag == "<":
        return f'<td class="t0">&lt;{t:.0f} nm</td>'
    return f'<td class="{"t2" if round(t) >= 200 else "t1"}">{t:.0f} nm</td>'


def grids():
    """Thickness up to which the error stays under the pass line, one HTML table per pass line."""
    PARTS.mkdir(parents=True, exist_ok=True)
    for pct in ("10", "30", "100"):
        g = GRID["tmax_at"][pct]
        out = ["<table>", "<tr><th>Sample model and detail</th>" + "".join(f"<th>{c}</th>" for c in COLS) + "</tr>"]
        for row, name in ROWS:
            run = GRID["row_cost"][row]["wall_s"]
            out.append(f'<tr><th colspan="6" class="row">{name} (whole run, 25 to 800 nm: {run:.0f} s)</th></tr>')
            for b, (band, _) in BANDS.items():
                cells = "".join('<td class="ref">reference</td>' if (row, k) == ("c", 5) else cell(g[f"{row}{k}"][b]) for k in range(1, 6))
                out.append(f"<tr><td>{band}s</td>{cells}</tr>".replace("sheetss", "sheets").replace("chainss", "chains"))
        times = [GRID["columns"][str(k)] for k in range(1, 6)]
        out.append("<tr><td>One 200 nm image</td>" + "".join(
            f"<td>{'≈' if t['est'] else ''}{t['s']:.{1 if t['s'] < 5 else 0}f} s</td>" for t in times) + "</tr>")
        out.append("</table>")
        (PARTS / f"grid-{pct}.md").write_text(HEAD + ":::{div}\n:class: ice-grid\n" + "\n".join(out) + "\n:::\n")
        print(f"         table grid-{pct}")


def shortcuts():
    """The table of shortcuts from talk/synthesis/take_home.json."""
    c = json.loads((REPO / "talk/synthesis/take_home.json").read_text())["cost"]
    tone = lambda v: "t3" if v == "Yes" else "t1" if v.startswith("Not") else "t0"     # noqa: E731
    out = ["<table>", '<tr><th>Shortcut</th><th>Compute, one L40S</th><th>Error, 20 Å shapes</th><th>7 Å helices, sheets</th>'
           "<th>3 Å side chains</th><th>One tomogram, under 10%</th><th>Average of N, under 10% / N</th></tr>"]
    for r in c["rows"]:
        err = "".join(f"<td>{'<strong>' + e + '</strong>' if o else e}</td>".replace("<td><0", "<td>&lt;0") for e, o in zip(r["err"], r["over"]))
        out.append(f"<tr><td>{r['name']}</td><td>{r['compute']}</td>{err}"
                   f'<td class="{tone(r["one"])}">{r["one"]}</td><td class="{tone(r["avg"])}">{r["avg"]}</td></tr>')
    out.append("</table>")
    (PARTS / "shortcuts.md").write_text(HEAD + ":::{div}\n:class: ice-grid\n" + "\n".join(out) + "\n:::\n")
    print("         table shortcuts")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for f in (shot_noise, scoring, method_errors, water_errors, recommendation, tilt_geometry, nested, band_limits, slice_split, grids, shortcuts):
        f()
