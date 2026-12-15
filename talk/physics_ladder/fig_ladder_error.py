"""Error of each rung against absorptive multislice, over the shot noise of one tilt, vs thickness.

    ~/data/icecore/env/scene/bin/python fig_ladder_error.py [TAG] [COST_TAG]

Reads forward's grid, $ICECORE_DATA/forward/runs/TAG/grid.json (forward/scripts/grid.py), whose
reference is rung 5 (absorptive multislice), so the curves and t_max match the grid slides. The error
power of a rung is the power of its contrast image minus the absorptive multislice contrast image,
averaged over a resolution band (20 Å shapes: 16-25 Å, 7 Å helices: 5.6-8.75 Å, 3 Å side
chains: 2.4-3.75 Å; talk/deck/CONVENTIONS.md), over the shot noise power of one 3 e/Å² tilt: grid.json
keeps the two apart ("error" in Å² and "shot_psd"), so they are divided here. The curves fall again at
800 nm because the zero-loss beam is nearly gone and the shot noise grows faster than the error. The
dashed line is the pass line, 10% of the shot noise power; for an average of N particles it moves to
10% / N. The full-field error is an upper bound on the error of the target alone.

The purple dotted curve is a 20 eV slit against the absorptive model (15 eV slit by construction,
inelastic_leak.py, an estimate). Run inelastic_leak.py first.

Wall times per rung come from TAG/cost_table.json, or from COST_TAG (default cost_mac, the clean
4096² timings of the forward session) when TAG has none.
"""
import json
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

import slide_style as S

TAG = sys.argv[1] if len(sys.argv) > 1 else "standin_F256_px0.25_dz2.5"
COST_TAG = sys.argv[2] if len(sys.argv) > 2 else "cost_mac"
# the 800 nm Mac times are memory-bound and do not repeat (forward README), so the slides quote one
# 200 nm image, as the grid does
COST_NM = float(sys.argv[3]) if len(sys.argv) > 3 else 200.0
S.apply(13)
A = np.load(S.RUNS / TAG / "analysis.npz")
t = np.asarray(A["thicknesses"]) / 10
LEAK = json.loads((S.OUT / "inelastic_leak.json").read_text())
assert LEAK["tag"] == TAG, "run inelastic_leak.py with the same tag first"
SHORT = {1: "weak phase", 2: "strong phase", 3: "single scattering", 4: "multislice"}
G = json.loads((S.RUNS / TAG / "grid.json").read_text())
assert G["ref"] == TAG and G["pass_fraction"] == S.PASS and G["dose"] == 3.0, "grid.json is for another run"
assert np.allclose(G["thicknesses_nm"], t)
# grid.json's "error" is error power in Å²; the curves are that power over the shot noise power of one tilt
shot = np.asarray(G["shot_psd"])
assert np.allclose(shot, [float(A[f"shot_{int(x)}"]) for x in A["thicknesses"]]), "shot noise differs from analysis.npz"
ratio = {b: {r: np.asarray(G["cells"][f"c{r}"][b]["error"]) / shot for r in (1, 2, 3, 4)} for b in S.BAND_KEYS}
tmax = {b: {r: [G["cells"][f"c{r}"][b]["t_max_10pct_nm"], G["cells"][f"c{r}"][b]["flag_10pct"]] for r in (1, 2, 3, 4)}
        for b in S.BAND_KEYS}


def crossing(y):
    """First thickness where y crosses the pass line, log interpolation; None if it never does."""
    i = np.flatnonzero((y[:-1] <= S.PASS) & (y[1:] > S.PASS))
    if not len(i):
        return None
    i = i[0]
    return float(np.exp(np.interp(np.log(S.PASS), np.log(y[i:i + 2]), np.log(t[i:i + 2]))))


# The curves must agree with (1) the spectra in analysis.npz (seed 1 alone, so to 10%; multislice against the
# reference is r5 there), (2) the recommendations' err_over_shot, and (3) grid.json's own 10% crossing, after
# which a curve must stay over the line for "above x nm only multislice passes" to hold.
NUM = json.loads((Path(__file__).resolve().parent.parent / "recommendations/numbers.json").read_text())
for b in S.BAND_KEYS:
    for r in (1, 2, 3, 4):
        y = ratio[b][r]
        ana = S.band_ratio(A, b, 5 if r == 4 else r)
        assert np.abs(y / ana - 1).max() < 0.1, ("analysis.npz", r, b, y / ana)
        if NUM["provenance"]["grid_tag"] == TAG:
            assert np.allclose(y, NUM["err_over_shot"][f"r{r}"][b], rtol=1e-6), ("numbers.json", r, b)
        x, (tm, flag) = crossing(y), tmax[b][r]
        if flag == "":
            assert x is not None and np.isclose(x, tm, rtol=1e-6), ("crossing", r, b, x, tm)
            assert (y[t > tm] > S.PASS).all(), ("back under the pass line", r, b)
        elif flag == ">":
            assert y.max() <= S.PASS, ("should never fail", r, b)
print("curves match analysis.npz, numbers.json" if NUM["provenance"]["grid_tag"] == TAG else "curves match analysis.npz",
      "and the 10% crossings of grid.json")

# Three square panels and the legend in a 2 x 2 block; the top is level with the images beside it, whose
# grid (fig_ladder_images.grid_figure) starts 0.27 inch below the figure top (Colin, v22: square and aligned).
FW, FH, SIDE, LEFT, TOP, DX, DY = 5.45, 4.75, 1.72, 0.95, 0.27, 0.42, 0.54
fig = plt.figure(figsize=(FW, FH))


def cell(i, j):
    return fig.add_axes([(LEFT + j * (SIDE + DX)) / FW, 1 - (TOP + SIDE + i * (SIDE + DY)) / FH, SIDE / FW, SIDE / FH])


for (i, j), band in zip(((0, 0), (0, 1), (1, 0)), S.BAND_KEYS):
    ax = cell(i, j)
    S.error_axis(ax, 1e-7, 10, label=False, step=2)
    for r in (1, 2, 3, 4):
        ax.plot(t, ratio[band][r], "-o", color=S.RUNG_COLOR[r], ms=4 if r < 4 else 3.5, lw=2.0 if r < 4 else 1.6,
                label=SHORT[r])
    ax.plot(LEAK["thickness_nm"], LEAK[f"ratio_{band}"], ":o", color=S.RUNG_COLOR[5], ms=4, lw=2.0, mfc="white",
            label="20 eV slit (estimate)")
    S.thickness_axis(ax)
    ax.set_xticks([25, 100, 400])
    ax.set_xticklabels(["25", "100", "400"])
    ax.tick_params(labelsize=12)
    if j == 1:
        ax.set_yticklabels([])
    ax.set_title(S.BAND_LABEL[band], fontsize=13, pad=4)
    if band == "3A":
        ax.set_xlabel("Lamella thickness (nm)", fontsize=12.5, labelpad=2)
fig.text(0.13 / FW, 1 - (TOP + SIDE + DY / 2) / FH, S.ERR_LABEL, rotation=90, va="center", ha="center", fontsize=13)
h, lab = ax.get_legend_handles_labels()
h.append(plt.Line2D([], [], color=S.INK, lw=1.4, ls=(0, (5, 3))))
lab.append("10% of the shot\nnoise of one tilt")
fig.legend(h, lab, loc="upper left", bbox_to_anchor=((LEFT + SIDE + DX - 0.12) / FW, 1 - (TOP + SIDE + DY) / FH),
           fontsize=12.5, handlelength=1.7, labelspacing=0.42, borderaxespad=0, borderpad=0, frameon=False)
fig.savefig(S.OUT / "ladder_error.png")

# compute cost per rung for the sketch labels
cpath = S.RUNS / TAG / "cost_table.json"
if not cpath.exists():
    cpath = S.RUNS / COST_TAG / "cost_table.json"
cost = json.loads(cpath.read_text())
n_img = np.load(S.RUNS / TAG / "images" / "r4_t250.npy", mmap_mode="r").shape[0]
assert cost["n"] == n_img, f"cost table {cpath} is for {cost['n']}² pixels, the run has {n_img}²"
row = next(r for r in cost["rows"] if r["thickness_nm"] == COST_NM)
summary = {"tag": TAG, "cost_tag": cost["tag"], "n": cost["n"], "pixel": cost["pixel"],
           "footprint": cost["footprint"], "device": cost["device"], "thickness_nm": row["thickness_nm"],
           "thicknesses_nm": t.tolist(), "pass": S.PASS, "shot_psd_A2": shot.tolist(),
           "ratio_unit": "band error power / shot noise power of one 3 e/Å² tilt (divided)",
           "wall_s": {r: row[f"rung{r}_s"] for r in range(1, 6)},
           "mean_I4": [float(A[f"mean_I4_{int(x)}"]) for x in A["thicknesses"]],
           "mean_I5": [float(A[f"mean_I5_{int(x)}"]) for x in A["thicknesses"]]}
for band in S.BAND_KEYS:
    summary[f"ratio_{band}"] = {r: ratio[band][r].tolist() for r in (1, 2, 3, 4)}
    summary[f"t_max_{band}"] = tmax[band]
summary["reference"] = "rung 5, absorptive multislice (forward grid.json)"
(S.OUT / "ladder_summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary["wall_s"]), summary["n"], summary["device"], cost["tag"])
