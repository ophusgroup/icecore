"""How many images each approximate rung can be averaged over before its error shows, vs thickness.

    ~/data/icecore/env/scene/bin/python fig_ladder_error.py [TAG]

Reads $ICECORE_DATA/forward/runs/TAG/analysis.npz (forward/scripts/analyze_ladder.py) and
cost_table.json (forward/scripts/cost_benchmark.py). The error power of a rung is the power of
its contrast image minus the multislice contrast image, averaged over a resolution band. We plot
N_max = P_noise / P_err, with P_noise the counting noise of one tilt, 1/(D <I_zlp>) at D = 3 e/Å²
(the noise slide's definition, approved by Colin 2026-12-13). N_max is the number of independent
images or particles that can be averaged before the model error shows: a tomogram near 20 Å needs
N_max >= 1, a subtomogram average near 4 Å needs N_max >= the number of particles. Counting noise
only is the conservative choice; solvent and crowding raise N_max. The full-field error is an
upper bound on the error of the target alone.

The purple dashed curve is a different comparison: a 20 eV energy slit against our inelastic
model (inelastic_leak.py, an estimate). Run inelastic_leak.py first.
"""
import json
import sys

import matplotlib.pyplot as plt
import numpy as np

import slide_style as S

TAG = sys.argv[1] if len(sys.argv) > 1 else "standin_F256_px0.25_dz2.5"
S.apply(14)
A = np.load(S.RUNS / TAG / "analysis.npz")
t = np.asarray(A["thicknesses"]) / 10
LEAK = json.loads((S.OUT / "inelastic_leak.json").read_text())
assert LEAK["tag"] == TAG, "run inelastic_leak.py with the same tag first"
fig, axs = plt.subplots(1, 2, figsize=(6.7, 3.25), sharey=True)
for ax, band in zip(axs, ("20A", "4A")):
    shot = A[f"band_{band}_shot"]
    ax.axhline(1.0, color=S.INK, lw=1.4, ls="--")
    for r in (1, 2, 3):
        ax.plot(t, shot / A[f"band_{band}_err_r{r}"], "-o", color=S.RUNG_COLOR[r], ms=4.5)
    ax.plot(LEAK["thickness_nm"], 1 / np.asarray(LEAK[f"ratio_{band}"]), "--o", color=S.RUNG_COLOR[5], ms=4,
            lw=1.8, mfc="white")
    S.thickness_axis(ax)
    ax.set_yscale("log")
    ax.set_ylim(0.3, 3e5)
    ax.minorticks_off()
    ax.set_title(S.BAND_NAME[band], pad=4)
    ax.set_xlabel("Lamella thickness (nm)")
axs[0].set_ylabel(r"$N_{\mathrm{max}}$ = noise / error")
axs[0].set_yticks([1, 10, 1e2, 1e3, 1e4, 1e5])
axs[0].set_yticklabels(["1", "10", r"$10^2$", r"$10^3$", r"$10^4$", r"$10^5$"])
axs[0].text(22, 0.8, "one tilt, 3 e/Å²", fontsize=11, color=S.INK, va="top")
axs[0].text(980, 2.2e3, "20 eV slit leak,\nestimate", fontsize=11, color=S.RUNG_COLOR[5], ha="right", va="bottom",
            linespacing=1.0)
fig.subplots_adjust(wspace=0.08, left=0.12, right=0.99, bottom=0.17, top=0.9)
fig.savefig(S.OUT / "ladder_error.png")

# compute cost per rung for the sketch labels
cost = json.loads((S.RUNS / TAG / "cost_table.json").read_text())
row = max(cost["rows"], key=lambda r: r["thickness_nm"])
summary = {"tag": TAG, "n": cost["n"], "pixel": cost["pixel"], "footprint": cost["footprint"],
           "device": cost["device"], "thickness_nm": row["thickness_nm"],
           "wall_s": {r: row[f"rung{r}_s"] for r in range(1, 6)}}
for band in ("20A", "4A"):
    shot = A[f"band_{band}_shot"]
    summary[f"ratio_{band}"] = {r: (A[f"band_{band}_err_r{r}"] / shot).tolist() for r in (1, 2, 3, 5)}
(S.OUT / "ladder_summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary["wall_s"]), summary["n"], summary["device"])
for band in ("20A", "4A"):
    for r in (1, 2, 3, 5):
        print(band, r, np.round(summary[f"ratio_{band}"][r], 4))
