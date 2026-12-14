"""Error of each rung against absorptive multislice, over the shot noise of one tilt, vs thickness.

    ~/data/icecore/env/scene/bin/python fig_ladder_error.py [TAG] [COST_TAG]

Reads forward's grid, $ICECORE_DATA/forward/runs/TAG/grid.json (forward/scripts/grid.py), whose
reference is rung 5 (absorptive multislice), so the curves and t_max match the grid slides. The error
power of a rung is the power of its contrast image minus the absorptive multislice contrast image,
averaged over a resolution band (20 Å shape: 16-25 Å, 7 Å helices, sheets: 5.6-8.75 Å, 3 Å side
chains: 2.4-3.75 Å; talk/deck/CONVENTIONS.md), over the shot noise power of one 3 e/Å² tilt. The
dashed line is the pass line, 10% of the shot noise power; for an average of N particles it moves to
10%/N. The full-field error is an upper bound on the error of the target alone.

The purple dotted curve is a 20 eV slit against the absorptive model (15 eV slit by construction,
inelastic_leak.py, an estimate). Run inelastic_leak.py first.

Wall times per rung come from TAG/cost_table.json, or from COST_TAG (default cost_mac, the clean
4096² timings of the forward session) when TAG has none.
"""
import json
import sys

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
ratio = {b: {r: np.asarray(G["cells"][f"c{r}"][b]["error"]) for r in (1, 2, 3, 4)} for b in S.BAND_KEYS}
tmax = {b: {r: [G["cells"][f"c{r}"][b]["t_max_10pct_nm"], G["cells"][f"c{r}"][b]["flag_10pct"]] for r in (1, 2, 3, 4)}
        for b in S.BAND_KEYS}

fig, axs = plt.subplots(1, 3, figsize=(7.55, 3.1), sharey=True)
for ax, band in zip(axs, S.BAND_KEYS):
    S.error_axis(ax, 1e-10, 10, label=(band == "20A"))
    for r in (1, 2, 3, 4):
        ax.plot(t, ratio[band][r], "-o", color=S.RUNG_COLOR[r], ms=4 if r < 4 else 3.5, lw=2.0 if r < 4 else 1.6,
                label=SHORT[r])
    ax.plot(LEAK["thickness_nm"], LEAK[f"ratio_{band}"], ":o", color=S.RUNG_COLOR[5], ms=4, lw=2.0, mfc="white",
            label="20 eV slit against\nthe absorptive\nmodel (estimate)")
    S.thickness_axis(ax)
    ax.set_xticks([25, 100, 400])
    ax.set_xticklabels(["25", "100", "400"])
    ax.set_title(f"{S.BAND_LABEL[band]}\n{S.BANDS_TXT[band]}", fontsize=12.5, pad=4, linespacing=1.05)
axs[1].set_xlabel("Lamella thickness (nm)")
axs[0].text(22, S.PASS * 1.25, "10%", fontsize=11, color=S.INK, va="bottom")
h, lab = axs[0].get_legend_handles_labels()
# legends where the lines leave room: the approximations under the 3 Å lines, multislice and the slit under 20 Å
axs[2].legend(h[:3], lab[:3], loc="lower right", fontsize=10.5, handlelength=1.6, borderaxespad=0.15,
              labelspacing=0.25)
axs[0].legend(h[3:5], lab[3:5], loc="lower right", fontsize=10.5, handlelength=1.6, borderaxespad=0.15,
              labelspacing=0.25)
fig.subplots_adjust(wspace=0.07, left=0.115, right=0.995, bottom=0.155, top=0.855)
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
           "thicknesses_nm": t.tolist(), "pass": S.PASS,
           "wall_s": {r: row[f"rung{r}_s"] for r in range(1, 6)},
           "mean_I4": [float(A[f"mean_I4_{int(x)}"]) for x in A["thicknesses"]],
           "mean_I5": [float(A[f"mean_I5_{int(x)}"]) for x in A["thicknesses"]]}
for band in S.BAND_KEYS:
    summary[f"ratio_{band}"] = {r: ratio[band][r].tolist() for r in (1, 2, 3, 4)}
    summary[f"t_max_{band}"] = tmax[band]
summary["reference"] = "rung 5, absorptive multislice (forward grid.json)"
(S.OUT / "ladder_summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary["wall_s"]), summary["n"], summary["device"], cost["tag"])
