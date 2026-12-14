"""Error of each approximate rung against multislice, over the shot noise of one tilt, vs thickness.

    ~/data/icecore/env/scene/bin/python fig_ladder_error.py [TAG] [COST_TAG]

Reads $ICECORE_DATA/forward/runs/TAG/analysis.npz (forward/scripts/analyze_ladder.py). The error
power of a rung is the power of its contrast image minus the multislice contrast image, averaged
over a resolution band (20 Å: 16-25 Å, 7 Å: 5.6-8.75 Å, 3 Å: 2.4-3.75 Å; talk/deck/CONVENTIONS.md),
computed here from the stored radial spectra. It is divided by the shot noise power of one tilt,
1/(D <I_zlp>) at D = 3 e/Å². The dashed line is the proposed pass line, 10% of the shot noise power
(an error there costs as much as 10% less dose); for an average of N particles it moves to 10%/N.
The full-field error is an upper bound on the error of the target alone.

The purple dotted curve is a different comparison: a 20 eV energy slit against our inelastic
model (inelastic_leak.py, an estimate). Run inelastic_leak.py first.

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
SHORT = {1: "weak phase", 2: "strong phase", 3: "single scattering"}
ratio = {b: {r: S.band_ratio(A, b, r) for r in (1, 2, 3, 5)} for b in S.BAND_KEYS}

fig, axs = plt.subplots(1, 3, figsize=(7.55, 3.0), sharey=True)
for ax, band in zip(axs, S.BAND_KEYS):
    S.error_axis(ax, 1e-7, 10, label=(band == "20A"))
    for r in (1, 2, 3):
        ax.plot(t, ratio[band][r], "-o", color=S.RUNG_COLOR[r], ms=4, lw=2.0, label=SHORT[r])
    ax.plot(LEAK["thickness_nm"], LEAK[f"ratio_{band}"], ":o", color=S.RUNG_COLOR[5], ms=4, lw=2.0, mfc="white",
            label="20 eV slit (estimate)")
    S.thickness_axis(ax)
    ax.set_xticks([25, 100, 400])
    ax.set_xticklabels(["25", "100", "400"])
    ax.set_title(f"{S.BAND_SHORT[band]} band ({S.BANDS_TXT[band]})", fontsize=13, pad=4)
axs[1].set_xlabel("Lamella thickness (nm)")
axs[0].text(22, S.PASS * 1.25, "10%", fontsize=11, color=S.INK, va="bottom")
h, lab = axs[0].get_legend_handles_labels()
axs[0].legend(h[:3], lab[:3], loc="lower right", fontsize=10.5, handlelength=1.6, borderaxespad=0.15,
              labelspacing=0.25)
axs[1].text(900, 2.5e-5, "20 eV slit,\nestimate", fontsize=10.5, color=S.RUNG_COLOR[5], ha="right", va="top",
            linespacing=1.0)
fig.subplots_adjust(wspace=0.07, left=0.115, right=0.995, bottom=0.16, top=0.91)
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
    summary[f"ratio_{band}"] = {r: ratio[band][r].tolist() for r in (1, 2, 3, 5)}
(S.OUT / "ladder_summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary["wall_s"]), summary["n"], summary["device"], cost["tag"])
