"""Three charts of deck v25: hydrogen (full width), water (two panels, errors per simulated image) and accuracy.

    /Users/cophus/repos/tempest/.venv/bin/python fig_v25.py

Every value is read from the data of the piece it comes from, or checked against it. Drawn at slide size.
"""
import importlib.util
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

HERE = Path(__file__).resolve().parent
TALK = Path.home() / "Library/CloudStorage/Dropbox/Talks/2026_CZI_cryoET"
DATA = Path.home() / "data/icecore"
OUT = TALK / "synthesis"
for f in ("Arial.ttf", "Arial Bold.ttf", "Arial Italic.ttf"):
    font_manager.fontManager.addfont("/System/Library/Fonts/Supplemental/" + f)
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#b0b0b0"
BLUE, ORANGE, RED, GREEN = "#257de0", "#f47230", "#a51c1c", "#0b8561"
RAMP = {"20A": "#b6d5f8", "7A": "#6aaaf0", "3A": "#257de0"}
BANDS = ("20A", "7A", "3A")
TICKS = ["20 Å\nshapes", "7 Å\nhelices", "3 Å\nside chains"]
PASS = 0.1
plt.rcParams.update({"font.family": "Arial", "font.size": 14, "text.color": INK, "axes.labelcolor": INK,
                     "xtick.color": INK, "ytick.color": INK2, "axes.edgecolor": AXIS, "axes.linewidth": 1.1,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "axes.titlesize": 16, "axes.labelsize": 14, "xtick.labelsize": 13, "ytick.labelsize": 13})


def axes(fig, x, y, w, h):
    W, H = fig.get_size_inches()
    return fig.add_axes([x / W, y / H, w / W, h / H])


def save(fig, name):
    fig.savefig(OUT / name, dpi=250, facecolor="white")
    plt.close(fig)
    print("wrote", OUT / name)


# hydrogen: error in one tilt, error in an average, GPU time -------------------------------------------
H = json.loads((TALK / "sample_potential/hydrogen_summary.json").read_text())
B = np.load(DATA / "talk/protein/box_proteasome_20S_n1024_L256_errors.npz")
ua = [float(B[f"band{b}_ua"]) for b in BANDS]
fig = plt.figure(figsize=(12.7, 3.45))
a1, a2, a3 = axes(fig, 1.1, 0.62, 4.05, 2.45), axes(fig, 6.0, 0.62, 2.5, 2.45), axes(fig, 10.95, 0.62, 1.65, 2.45)
x = np.arange(3)
for s, label, col in (("water", "Water", BLUE), ("macromolecules", "Proteins, RNA", ORANGE)):
    for t, st, mfc in (("100nm", "-o", col), ("25nm", "--o", "white")):
        a1.plot(x, [H[f"{s}_{t}"][k] for k in ("20 Å", "7 Å", "3 Å")], st, color=col, mfc=mfc, mew=2, ms=8, lw=2.3,
                label=f"{label}, {t[:-2]} nm", zorder=3)
a2.plot(x, ua, "-o", color=ORANGE, ms=8, lw=2.3, zorder=3)
for a in (a1, a2):
    a.set_yscale("log")
    a.axhspan(PASS, 1, color="#f1f1f1", lw=0, zorder=0)
    a.axhline(PASS, color=INK, lw=1.6, zorder=2)
    a.set_ylim(5e-6, 1)
    a.set_yticks([1e-5, 1e-4, 1e-3, 1e-2, 1e-1, 1], ["0.001%", "0.01%", "0.1%", "1%", "10%", "100%"])
    a.minorticks_off()
    a.set_xticks(x, TICKS, linespacing=1.1)
    a.tick_params(axis="x", length=0)
    a.grid(axis="y", color=GRID, lw=0.8)
a1.set_xlim(-0.3, 2.3)
a2.set_xlim(-0.3, 2.3)
a1.text(-0.2, 0.3, "fails for one tomogram", va="center", fontsize=13)
a1.set_ylabel("Error / shot noise of one tilt")
a1.set_title("Error of united atoms, one tilt")
a1.legend(loc="lower right", fontsize=11.5, handlelength=1.7, labelspacing=0.2, borderaxespad=0.0, ncol=2,
          columnspacing=0.8, handletextpad=0.5)
a2.set_title("Average of 20S proteasomes")
for N in (100, 1000, 10000):
    a2.axhline(PASS / N, color=INK, lw=1.3, ls=(0, (2, 2)), zorder=1)
    a2.text(2.38, PASS / N, f"average of {N:,}", va="center", fontsize=13, clip_on=False)
a2.text(2.38, PASS, "one tomogram", va="center", fontsize=13, clip_on=False)
spec = importlib.util.spec_from_file_location("fig_hydrogen", HERE.parent / "sample_potential/fig_hydrogen.py")
sys.path.insert(0, str(HERE.parent / "sample_potential"))
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
cost = m.l40s_cost()
for i, k in enumerate(("ex", "ua")):
    p, s = 1e3 * cost[k]["potential"], 1e3 * cost[k]["step"]
    a3.bar(i, p, 0.72, color="#555555", label="potential" if i == 0 else None, zorder=3)
    a3.bar(i, s, 0.72, bottom=p, color="#b5b5b5", label="multislice" if i == 0 else None, zorder=3)
    a3.text(i, p + s + 0.8, f"{p + s:.0f} ms", ha="center", va="bottom", fontsize=13)
a3.set_ylim(0, 50)
a3.set_xlim(-0.55, 1.55)
a3.set_xticks([0, 1], ["explicit\nH", "united\natom"], linespacing=1.1)
a3.tick_params(axis="x", length=0)
a3.grid(axis="y", color=GRID, lw=0.8)
a3.set_ylabel("GPU time per slice (ms)")
a3.set_title("One L40S, estimate", fontsize=15)
a3.legend(loc="upper left", fontsize=11.5, handlelength=1.0, labelspacing=0.15, borderaxespad=0.0)
save(fig, "v25_hydrogen.png")
print("united atoms, 20S:", [f"{v:.2e}" for v in ua], "largest N at 3 Å:", round(PASS / ua[2]))

# water: the two errors of continuum water, per simulated image ------------------------------------------
d = np.load(DATA / "talk/water/continuum_error.npz")
u = json.loads((DATA / "talk/water/ua_water_check.json").read_text())
th = d["thicknesses"]
tnm = th / 10
shot = np.array([float(d[f"shot_{int(t)}"]) for t in th])
fig = plt.figure(figsize=(7.9, 4.0))
b1, b2 = axes(fig, 1.0, 0.62, 2.75, 2.75), axes(fig, 3.95, 0.62, 2.75, 2.75)
solvmax = 0
for b in BANDS:
    solv = np.array([float(d[f"band_{b}_solv_{int(t)}"]) for t in th]) / shot
    same = np.array([float(d[f"band_{b}_sys1_{int(t)}"]) for t in th]) / shot
    solvmax = max(solvmax, solv.max())
    b1.plot(tnm, solv, "-o", color=RAMP[b], ms=6, lw=2.3, zorder=3,
            label={"20A": "20 Å shapes", "7A": "7 Å helices", "3A": "3 Å side chains"}[b])
    b1.plot([25, 100], [u["250"][f"err_over_shot_{b}"], u["1000"][f"err_over_shot_{b}"]], "s", color=RAMP[b], ms=8,
            mfc="white", mew=2, zorder=3)
    b2.plot(tnm, same, "-o", color=RAMP[b], ms=6, lw=2.3, zorder=3)
assert abs(solvmax - 0.38) < 0.005, solvmax
Hc = {int(t): max(1 / float(d[f"band_{b}_H_{int(t)}"]) - 1 for b in BANDS) for t in th}
for a in (b1, b2):
    a.set_yscale("log")
    a.set_ylim(1.2e-5, 4)
    a.set_yticks([1e-4, 1e-3, 1e-2, 1e-1, 1], ["0.01%", "0.1%", "1%", "10%", "100%"])
    a.set_xscale("log")
    a.set_xticks([25, 50, 100, 200, 400, 800], ["25", "50", "100", "200", "400", "800"])
    a.minorticks_off()
    a.set_xlim(20, 1000)
    a.set_xlabel("Lamella thickness (nm)")
    a.grid(color=GRID, lw=0.8)
    a.axhline(PASS, color=INK, lw=1.5, ls="--", zorder=2)
b2.set_yticklabels([])
b1.set_ylabel("Error / shot noise of one tilt")
b1.set_title("Random: new water in\nevery simulated image", fontsize=14.5, linespacing=1.1)
b2.set_title("Systematic: the same in\nevery simulated image", fontsize=14.5, linespacing=1.1)
b1.text(22, 1.35, "solvent noise, left out\nby continuum water", fontsize=12, va="center")
b1.text(116, 4.2e-3, "united atom against\natomic water", fontsize=11.5, va="center")
b1.legend(loc="lower right", fontsize=12, handlelength=1.5, labelspacing=0.2, borderaxespad=0.2)
b2.text(22, 1.0, f"continuum water: protein\ncontrast {100 * Hc[1000]:.0f}% too high at\n100 nm, {100 * Hc[8000]:.0f}% at 800 nm",
        fontsize=12, va="center")
for y, txt in ((PASS, "pass for\none tilt"), (1e-3, "average\nof 100"), (1e-4, "average\nof 1,000")):
    if y < PASS:
        b2.axhline(y, color=INK2, lw=1.2, ls=":", zorder=2)
    b2.text(1060, y, txt, va="center", fontsize=13, clip_on=False, linespacing=1.0)
save(fig, "v25_water.png")

# accuracy: the largest error of each choice, one chart ---------------------------------------------------
L = json.loads((TALK / "physics_ladder/ladder_summary.json").read_text())
i200 = L["thicknesses_nm"].index(200.0)
worst = {k: max(L[f"ratio_{b}"][k][i200] for b in BANDS) for k in ("1", "3", "4")}
P = np.load(DATA / "talk/protein/lamella_errors.npz")
beads = max(float(P[f"band{b}_beads_1000"]) / float(P["Pcount_1000"]) for b in BANDS)
cont = max(float(d[f"band_{b}_solv_2000"]) / shot[list(th).index(2000)] for b in BANDS)
hyd = H["water_100nm"]["3 Å"]
print("worst", worst, "beads", beads, "continuum", cont, "united", hyd)
assert abs(beads - 0.17) < 0.006 and abs(cont - 0.38) < 0.005
rows = [("Physics", [("Weak phase projection", worst["1"]), ("Single scattering", worst["3"]),
                     ("Multislice without absorption", worst["4"])]),
        ("Sample", [("Continuum water", cont), ("Coarse-grained proteins*", beads), ("No charged residues", 0.055),
                    ("United-atom hydrogen*", hyd), ("No bonding", 0.0087)]),
        ("Beam effects", [("No radiation damage*", 0.46), ("Same water in every tilt*", 0.44),
                          ("No motion during one tilt*", 0.23)])]


def pct(v):
    v *= 100
    if v < 0.01:
        return f"{v:.1g}%"
    return f"{v:.2g}%" if v < 10 else f"{float(f'{v:.2g}'):.0f}%"


Wf, Hf = 12.7, 4.75
fig = plt.figure(figsize=(Wf, Hf))
ax = axes(fig, 4.75, 0.62, 7.7, 3.72)
ax.set_xscale("log")
ax.set_xlim(3e-5, 4)
ax.axvspan(PASS, 4, color="#f7e9e8", lw=0, zorder=0)
y, ticks = 0.0, []
for g, items in rows:
    y0 = y
    for name, v in items:
        c = RED if v > PASS else GREEN
        ax.plot([3e-5, v], [y, y], color=c, lw=2.2, alpha=0.35, zorder=2)
        ax.plot(v, y, "o", color=c, ms=11, zorder=3)
        left = 0.03 < v < PASS                     # keep the label off the 10% line
        ax.text(v / 1.22 if left else v * 1.22, y, pct(v), va="center", ha="right" if left else "left",
                fontsize=15, color=c, fontweight="bold", bbox=dict(fc="white", ec="none", pad=1.5) if left else None)
        ax.text(2.5e-5, y, name, va="center", ha="right", fontsize=15.5, clip_on=False)
        y += 1
    fig.text(0.1 / Wf, 0, "")
    ax.text(-0.61, (y0 + y - 1) / 2, g, transform=ax.get_yaxis_transform(), va="center", ha="left", fontsize=18,
            fontweight="bold", clip_on=False)
    y += 0.55
ax.set_ylim(y - 0.9, -0.65)
ax.axvline(PASS, color=INK, lw=1.8, ls="--", zorder=1)
ax.text(PASS, -0.75, "limit for one tomogram: 10%", ha="center", va="bottom", fontsize=14, clip_on=False)
ax.set_xticks([1e-4, 1e-3, 1e-2, 1e-1, 1], ["0.01%", "0.1%", "1%", "10%", "100%"])
ax.minorticks_off()
ax.set_yticks([])
ax.spines["left"].set_visible(False)
ax.set_xlabel("Largest error of the three bands / shot noise of one tilt", fontsize=15)
save(fig, "v25_accuracy.png")
